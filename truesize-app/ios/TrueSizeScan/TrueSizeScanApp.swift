import SwiftUI

/// TrueSize Scan: scans a product with Apple Object Capture (LiDAR iPhones, iOS 17) and sends the 3D model to the
/// seller's TrueSize listing. The website opens it with truesize-scan://scan?product=<id>&site=<address>.
@main
struct TrueSizeScanApp: App {
    @StateObject private var model = AppModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
                .onOpenURL { model.open($0) }
                .preferredColorScheme(.light)
        }
    }
}

struct ContentView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        Group {
            switch model.phase {
            case .start:
                if model.canScan { StartView() } else { UnsupportedView() }
            case .unsupported:
                UnsupportedView()
            case .capture:
                if let session = model.session { CaptureView(session: session) } else { Color.black }
            case .building:
                BuildView()
            case .done:
                ResultView()
            case .failed(let message):
                FailedView(message: message)
            }
        }
        .animation(.easeInOut(duration: 0.2), value: model.phase)
    }
}
