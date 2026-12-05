#if DEBUG
import SceneKit
import SwiftUI
import UIKit

/// The simulator has no LiDAR, so the screenshots and the GLB check on GitHub's Mac run from a launch argument
/// (Debug builds only; the app people install is a Release build):
///   -demo start     the start screen, as on a LiDAR iPhone opened from the home screen
///   -demo link      opened from a listing's link (on the simulator: "This iPhone can't scan" + Use photos instead)
///   -demo build     the building screen part way through
///   -demo result    a test box (SceneKit USDZ, turned 25°) through ModelFiles.prepare and GLBWriter, then the
///                   "3D model created" screen; Documents/selftest.json says what was measured
enum Demo {
    static var screen: String? { UserDefaults.standard.string(forKey: "demo") }

    @MainActor
    static func run(_ model: AppModel) async {
        guard let screen else { return }
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        switch screen {
        case "link":
            // as if the website's 3D scan tile opened the app (simctl openurl stops at iOS's "Open in …?" prompt)
            model.open(URL(string: "truesize-scan://scan?product=7&site=https%3A%2F%2Fshop.example")!)
        case "build":
            model.listing = Listing(url: URL(string: "truesize-scan://scan?product=7&site=https%3A%2F%2Fshop.example")!)
            model.build = BuildProgress(stage: 2, fraction: 0.62, secondsLeft: 150)
            model.phase = .building
        case "result":
            model.listing = Listing(url: URL(string: "truesize-scan://scan?product=7&site=https%3A%2F%2Fshop.example")!)
            model.info = ListingInfo(title: "Oak side table", length_mm: 400, width_mm: 200, height_mm: 100)
            do {
                let usdz = try testBox(in: docs)
                let result = try await ModelFiles.prepare(usdz: usdz, in: docs)
                model.result = result
                model.phase = .done
                save(["ok": true, "size_mm": result.sizeMM], in: docs)
            } catch {
                save(["ok": false, "error": "\(error)"], in: docs)
                model.phase = .failed("Self-test: \(error)")
            }
        default:
            break  // "start" is answered by AppModel.canScan
        }
    }

    /// A 40 × 20 × 10 cm wood-coloured box, turned 25° and off-centre, saved as USDZ by SceneKit
    static func testBox(in dir: URL) throws -> URL {
        let scene = SCNScene()
        let box = SCNBox(width: 0.4, height: 0.1, length: 0.2, chamferRadius: 0.004)
        let material = SCNMaterial()
        material.diffuse.contents = UIGraphicsImageRenderer(size: CGSize(width: 256, height: 256)).image { context in
            // light wood on the top half of the picture, dark on the bottom half: the GLB check on GitHub's Mac
            // looks at which half ends up at the top of the box's sides
            UIColor(red: 0.80, green: 0.62, blue: 0.42, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 256, height: 128))
            UIColor(red: 0.36, green: 0.22, blue: 0.12, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 128, width: 256, height: 128))
            UIColor(white: 0, alpha: 0.12).setFill()
            for y in stride(from: 0, to: 256, by: 16) { context.fill(CGRect(x: 0, y: y, width: 256, height: 4)) }
        }
        box.materials = [material]
        let node = SCNNode(geometry: box)
        node.eulerAngles.y = Float.pi * 25 / 180
        node.position = SCNVector3(0.3, 0.05, -0.2)
        scene.rootNode.addChildNode(node)
        let url = dir.appendingPathComponent("testbox.usdz")
        try? FileManager.default.removeItem(at: url)
        guard scene.write(to: url, options: nil, delegate: nil, progressHandler: nil) else {
            throw ScanError("SceneKit could not write the test USDZ.")
        }
        return url
    }

    static func save(_ json: [String: Any], in dir: URL) {
        if let data = try? JSONSerialization.data(withJSONObject: json) {
            try? data.write(to: dir.appendingPathComponent("selftest.json"))
        }
    }
}
#endif
