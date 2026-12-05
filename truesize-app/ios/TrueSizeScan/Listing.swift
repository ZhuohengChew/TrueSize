import Foundation

/// The listing the website handed over: truesize-scan://scan?product=<id>&site=<the website's address>.
/// The app reaches the API through the website (it passes /api on), wherever the website is hosted.
struct Listing: Equatable {
    let productID: Int
    let site: URL

    init?(url: URL) {
        guard url.scheme == "truesize-scan",
              let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems,
              let id = items.first(where: { $0.name == "product" })?.value.flatMap({ Int($0) }),
              let raw = items.first(where: { $0.name == "site" })?.value,
              let site = URL(string: raw), let scheme = site.scheme?.lowercased(), scheme == "http" || scheme == "https"
        else { return nil }
        productID = id
        self.site = site
    }

    var apiURL: URL { site.appendingPathComponent("api/seller/products/\(productID)") }
    var reviewURL: URL { site.appendingPathComponent("seller/\(productID)/review") }
    var cameraURL: URL { site.appendingPathComponent("seller/\(productID)/capture") }
}

/// What the website says about the listing (GET /api/seller/products/<id>). Sizes in mm.
struct ListingInfo: Decodable {
    let title: String
    let length_mm: Double?
    let width_mm: Double?
    let height_mm: Double?

    /// [L, W, H], the longer floor side first, as the website compares them
    var typed: [Double]? {
        guard let l = length_mm, let w = width_mm, let h = height_mm else { return nil }
        return [max(l, w), min(l, w), h]
    }
}

struct ScanError: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }

    /// A short sentence for any error
    static func text(_ error: Error) -> String {
        if let e = error as? ScanError { return e.message }
        if (error as? URLError)?.code == .notConnectedToInternet { return "No internet. Connect, then try again." }
        if error is URLError { return "The TrueSize website did not answer. Check the link, then try again." }
        return error.localizedDescription
    }
}

enum API {
    static let version = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "0"

    static func info(_ listing: Listing) async throws -> ListingInfo {
        var request = URLRequest(url: listing.apiURL)
        request.timeoutInterval = 20
        let (data, response) = try await URLSession.shared.data(for: request)
        try check(response, data)
        return try JSONDecoder().decode(ListingInfo.self, from: data)
    }

    /// POST /api/seller/products/<id>/scan with the GLB. The website keeps it at its own size and compares it with
    /// the typed size (api/app/scan.py).
    static func upload(_ glb: URL, to listing: Listing) async throws {
        let boundary = "TrueSizeScan-\(UUID().uuidString)"
        var body = Data()
        body.appendText("--\(boundary)\r\nContent-Disposition: form-data; name=\"app\"\r\n\r\nTrueSize Scan \(version)\r\n")
        body.appendText("--\(boundary)\r\nContent-Disposition: form-data; name=\"file\"; filename=\"scan.glb\"\r\n")
        body.appendText("Content-Type: model/gltf-binary\r\n\r\n")
        body.append(try Data(contentsOf: glb))
        body.appendText("\r\n--\(boundary)--\r\n")
        var request = URLRequest(url: listing.apiURL.appendingPathComponent("scan"))
        request.httpMethod = "POST"
        request.timeoutInterval = 300
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        let (data, response) = try await URLSession.shared.upload(for: request, from: body)
        try check(response, data)
    }

    private static func check(_ response: URLResponse, _ data: Data) throws {
        guard let http = response as? HTTPURLResponse else { throw ScanError("The TrueSize website did not answer.") }
        guard (200..<300).contains(http.statusCode) else {
            let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any]
            throw ScanError(json?["detail"] as? String ?? "The TrueSize website answered \(http.statusCode).")
        }
    }
}

extension Data {
    mutating func appendText(_ text: String) { append(Data(text.utf8)) }
}
