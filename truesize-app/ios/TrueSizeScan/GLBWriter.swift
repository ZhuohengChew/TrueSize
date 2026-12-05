import Foundation
import ModelIO
import UIKit
import simd

/// Object Capture makes a USDZ; the TrueSize website reads GLB (glTF 2.0 binary), like every other model it stores.
/// This writes the scan's meshes, normals, texture coordinates and colour textures as one GLB in metres, y up, so the
/// server needs nothing new. Only the colour texture is kept: the website shows the model with its own material.
enum GLBWriter {
    private struct Part {
        var positions: [SIMD3<Float>]
        var normals: [SIMD3<Float>]?
        var uvs: [SIMD2<Float>]?
        var indices: [[UInt32]]   // one list per submesh
        var images: [Data?]       // the submesh's colour texture as JPEG
        var colours: [SIMD4<Float>]
    }

    /// Write `out` and return the size [L, W, H] in mm, its footprint squared up the way the website measures it.
    /// metres: the model's extents as RealityKit reads them, to undo any unit the file was saved in.
    static func write(usdz: URL, to out: URL, metres: SIMD3<Float>) throws -> [Double] {
        let asset = MDLAsset(url: usdz)
        asset.loadTextures()
        var parts: [Part] = []
        func walk(_ object: MDLObject) {
            if let mesh = object as? MDLMesh, let part = part(of: mesh, MDLTransform.globalTransform(with: object, atTime: 0)) {
                parts.append(part)
            }
            for child in object.children.objects { walk(child) }
        }
        for i in 0..<asset.count { walk(asset.object(at: i)) }
        guard !parts.isEmpty else { throw ScanError("The scan has no 3D model in it. Scan again.") }

        // Model I/O may keep the file's own unit; RealityKit gives metres
        let have = extents(parts.flatMap { $0.positions })
        let ratio = have.max() > 0 && metres.max() > 0 ? metres.max() / have.max() : 1
        if abs(ratio - 1) > 0.02 {
            for i in parts.indices { parts[i].positions = parts[i].positions.map { $0 * ratio } }
        }
        try encode(parts).write(to: out, options: .atomic)
        return footprint(parts.flatMap { $0.positions })
    }

    private static func extents(_ points: [SIMD3<Float>]) -> SIMD3<Float> {
        guard var lo = points.first else { return .zero }
        var hi = lo
        for p in points { lo = simd_min(lo, p); hi = simd_max(hi, p) }
        return hi - lo
    }

    private static func part(of mesh: MDLMesh, _ transform: simd_float4x4) -> Part? {
        let count = mesh.vertexCount
        guard count > 0, let pos = mesh.vertexAttributeData(forAttributeNamed: MDLVertexAttributePosition, as: .float3) else { return nil }
        func floats(_ data: MDLVertexAttributeData, _ i: Int) -> UnsafePointer<Float> {
            UnsafePointer((data.dataStart + i * data.stride).assumingMemoryBound(to: Float.self))
        }
        let positions: [SIMD3<Float>] = (0..<count).map { i in
            let p = floats(pos, i)
            let v = transform * SIMD4<Float>(p[0], p[1], p[2], 1)
            return SIMD3(v.x, v.y, v.z)
        }
        var normals: [SIMD3<Float>]?
        if let data = mesh.vertexAttributeData(forAttributeNamed: MDLVertexAttributeNormal, as: .float3) {
            normals = (0..<count).map { i in
                let p = floats(data, i)
                let v = transform * SIMD4<Float>(p[0], p[1], p[2], 0)
                let n = SIMD3(v.x, v.y, v.z)
                let length = simd_length(n)
                return length > 0 ? n / length : SIMD3(0, 1, 0)
            }
        }
        var uvs: [SIMD2<Float>]?
        if let data = mesh.vertexAttributeData(forAttributeNamed: MDLVertexAttributeTextureCoordinate, as: .float2) {
            uvs = (0..<count).map { i in
                let p = floats(data, i)
                return SIMD2(p[0], 1 - p[1])  // USD's v runs up the image, glTF's runs down
            }
        }
        var indices: [[UInt32]] = [], images: [Data?] = [], colours: [SIMD4<Float>] = []
        for sub in (mesh.submeshes as? [MDLSubmesh]) ?? [] where sub.geometryType == .triangles && sub.indexCount > 0 {
            let buffer = sub.indexBuffer(asIndexType: .uInt32)
            let map = buffer.map()
            let start = map.bytes.assumingMemoryBound(to: UInt32.self)
            indices.append(Array(UnsafeBufferPointer(start: start, count: sub.indexCount)))
            let (image, colour) = colourOf(sub.material)
            images.append(image)
            colours.append(colour)
        }
        guard !indices.isEmpty else { return nil }
        return Part(positions: positions, normals: normals, uvs: uvs, indices: indices, images: images, colours: colours)
    }

    private static let grey = SIMD4<Float>(0.8, 0.8, 0.8, 1)

    /// The submesh's colour texture as JPEG, or its plain colour
    private static func colourOf(_ material: MDLMaterial?) -> (Data?, SIMD4<Float>) {
        guard let property = material?.property(with: .baseColor) else { return (nil, grey) }
        let white = SIMD4<Float>(1, 1, 1, 1)
        switch property.type {
        case .texture:
            if let texture = property.textureSamplerValue?.texture, let image = texture.imageFromTexture()?.takeUnretainedValue() {
                return (UIImage(cgImage: image).jpegData(compressionQuality: 0.9), white)
            }
        case .URL:
            if let url = property.urlValue, let image = UIImage(contentsOfFile: url.path) {
                return (image.jpegData(compressionQuality: 0.9), white)
            }
        case .string:
            if let path = property.stringValue, let image = UIImage(contentsOfFile: path) {
                return (image.jpegData(compressionQuality: 0.9), white)
            }
        case .float3:
            let c = property.float3Value
            return (nil, SIMD4(c.x, c.y, c.z, 1))
        case .float4:
            return (nil, property.float4Value)
        default:
            break
        }
        return (nil, grey)
    }

    private static func bytes<T>(_ values: [T]) -> Data { values.withUnsafeBufferPointer { Data(buffer: $0) } }

    private static func encode(_ parts: [Part]) throws -> Data {
        var bin = Data()
        var views: [[String: Any]] = [], accessors: [[String: Any]] = [], meshes: [[String: Any]] = []
        var nodes: [[String: Any]] = [], materials: [[String: Any]] = [], textures: [[String: Any]] = []
        var images: [[String: Any]] = []

        func view(_ data: Data, target: Int?) -> Int {
            while bin.count % 4 != 0 { bin.append(0) }
            var v: [String: Any] = ["buffer": 0, "byteOffset": bin.count, "byteLength": data.count]
            if let target { v["target"] = target }
            bin.append(data)
            views.append(v)
            return views.count - 1
        }
        func accessor(_ view: Int, _ type: String, _ component: Int, _ count: Int, min: [Float]? = nil, max: [Float]? = nil) -> Int {
            var a: [String: Any] = ["bufferView": view, "componentType": component, "count": count, "type": type]
            if let min, let max { a["min"] = min; a["max"] = max }
            accessors.append(a)
            return accessors.count - 1
        }

        let float = 5126, uint = 5125, vertices = 34962, elements = 34963
        for part in parts {
            var lo = part.positions[0], hi = part.positions[0]
            for p in part.positions { lo = simd_min(lo, p); hi = simd_max(hi, p) }
            var attributes: [String: Int] = [:]
            attributes["POSITION"] = accessor(view(bytes(part.positions.flatMap { [$0.x, $0.y, $0.z] }), target: vertices),
                                              "VEC3", float, part.positions.count, min: [lo.x, lo.y, lo.z], max: [hi.x, hi.y, hi.z])
            if let normals = part.normals {
                attributes["NORMAL"] = accessor(view(bytes(normals.flatMap { [$0.x, $0.y, $0.z] }), target: vertices), "VEC3", float, normals.count)
            }
            if let uvs = part.uvs {
                attributes["TEXCOORD_0"] = accessor(view(bytes(uvs.flatMap { [$0.x, $0.y] }), target: vertices), "VEC2", float, uvs.count)
            }
            var primitives: [[String: Any]] = []
            for (i, list) in part.indices.enumerated() {
                let indices = accessor(view(bytes(list), target: elements), "SCALAR", uint, list.count)
                var pbr: [String: Any] = ["metallicFactor": 0, "roughnessFactor": 0.8]
                if let image = part.images[i], part.uvs != nil {
                    images.append(["bufferView": view(image, target: nil), "mimeType": "image/jpeg"])
                    textures.append(["source": images.count - 1, "sampler": 0])
                    pbr["baseColorTexture"] = ["index": textures.count - 1]
                } else {
                    let c = part.colours[i]
                    pbr["baseColorFactor"] = [c.x, c.y, c.z, c.w]
                }
                materials.append(["pbrMetallicRoughness": pbr])
                primitives.append(["attributes": attributes, "indices": indices, "material": materials.count - 1])
            }
            meshes.append(["primitives": primitives])
            nodes.append(["mesh": meshes.count - 1])
        }
        while bin.count % 4 != 0 { bin.append(0) }

        var json: [String: Any] = [
            "asset": ["version": "2.0", "generator": "TrueSize Scan"],
            "scene": 0, "scenes": [["nodes": Array(0..<nodes.count)]],
            "nodes": nodes, "meshes": meshes, "materials": materials,
            "accessors": accessors, "bufferViews": views, "buffers": [["byteLength": bin.count]],
        ]
        if !textures.isEmpty {
            json["textures"] = textures
            json["images"] = images
            json["samplers"] = [["magFilter": 9729, "minFilter": 9987]]
        }
        var text = try JSONSerialization.data(withJSONObject: json)
        while text.count % 4 != 0 { text.append(0x20) }

        var out = Data()
        func word(_ value: Int) {
            var v = UInt32(value).littleEndian
            withUnsafeBytes(of: &v) { out.append(contentsOf: $0) }
        }
        word(0x4654_6C67)  // "glTF"
        word(2)
        word(12 + 8 + text.count + 8 + bin.count)
        word(text.count); word(0x4E4F_534A)  // "JSON"
        out.append(text)
        word(bin.count); word(0x004E_4942)  // "BIN"
        out.append(bin)
        return out
    }

    /// [L, W, H] in mm: the tightest rectangle round the footprint (turned in half-degree steps), and the height
    private static func footprint(_ points: [SIMD3<Float>]) -> [Double] {
        guard !points.isEmpty else { return [0, 0, 0] }
        let step = Swift.max(1, points.count / 20000)
        let xz = stride(from: 0, to: points.count, by: step).map { SIMD2(points[$0].x, points[$0].z) }
        var best = (area: Float.greatestFiniteMagnitude, a: Float(0), b: Float(0))
        for degrees in stride(from: Float(0), to: 90, by: 0.5) {
            let r = degrees * .pi / 180, c = cos(r), s = sin(r)
            var lo = SIMD2<Float>(repeating: .greatestFiniteMagnitude), hi = -lo
            for p in xz {
                let q = SIMD2(p.x * c + p.y * s, -p.x * s + p.y * c)
                lo = simd_min(lo, q); hi = simd_max(hi, q)
            }
            let e = hi - lo
            if e.x * e.y < best.area { best = (e.x * e.y, e.x, e.y) }
        }
        let height = extents(points).y
        return [Double(Swift.max(best.a, best.b)) * 1000, Double(Swift.min(best.a, best.b)) * 1000, Double(height) * 1000]
    }
}
