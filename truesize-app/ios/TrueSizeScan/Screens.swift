import SceneKit
import SwiftUI

/// Opened from the home screen, not from a listing: the way in is the website's 3D scan tile.
struct StartView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        VStack(spacing: 22) {
            Spacer()
            Image("Logo").resizable().frame(width: 96, height: 96).clipShape(RoundedRectangle(cornerRadius: 22))
                .accessibilityHidden(true)
            Text(model.listing == nil ? "Start from a listing" : (model.info?.title ?? "Your listing"))
                .font(.system(size: 26, weight: .heavy)).foregroundStyle(Color.tsInk).multilineTextAlignment(.center)
            if model.listing == nil {
                // the tile on the website's Photos page
                VStack(spacing: 8) {
                    Image(systemName: "viewfinder").font(.system(size: 30, weight: .regular))
                    Text("3D scan").font(.system(size: 15, weight: .bold))
                }
                .foregroundStyle(Color.tsInk)
                .frame(width: 120, height: 92)
                .background(Color.white, in: RoundedRectangle(cornerRadius: 18))
                .overlay(RoundedRectangle(cornerRadius: 18).strokeBorder(Color.tsInk.opacity(0.12)))
                .overlay(alignment: .bottomTrailing) {
                    Image(systemName: "hand.tap.fill").font(.system(size: 30)).foregroundStyle(Color.tsBrand).offset(x: 14, y: 14)
                }
                .accessibilityLabel("Tap 3D scan on your listing's Photos page")
                Text("Tap 3D scan on your listing").font(.system(size: 15)).foregroundStyle(Color.tsMuted)
            }
            Spacer()
            Button(model.listing == nil ? "Scan without a listing" : "Scan") { model.startScan() }
                .buttonStyle(model.listing == nil ? AnyButtonStyle(SecondaryButton()) : AnyButtonStyle(PrimaryButton()))
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.tsPage.ignoresSafeArea())
    }
}

/// No LiDAR, an older chip or iOS before 17: Object Capture says no
struct UnsupportedView: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openURL) private var openURL

    var body: some View {
        VStack(spacing: 18) {
            Spacer()
            LidarPhone(crossed: true)
            Text("This iPhone can't scan").font(.system(size: 26, weight: .heavy)).foregroundStyle(Color.tsInk)
            Text("Needs an iPhone Pro with LiDAR").font(.system(size: 16)).foregroundStyle(Color.tsMuted)
            Spacer()
            if let listing = model.listing {
                Button("Use photos instead") { openURL(listing.cameraURL) }.buttonStyle(PrimaryButton())
            }
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.tsPage.ignoresSafeArea())
    }
}

/// Building the model on the phone, as Object Capture reports it
struct BuildView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        let b = model.build
        VStack(alignment: .leading, spacing: 22) {
            Spacer()
            Text("Building your 3D model").font(.system(size: 26, weight: .heavy))
            VStack(alignment: .leading, spacing: 14) {
                ForEach(Array(BuildProgress.names.enumerated()), id: \.offset) { i, name in
                    HStack(spacing: 12) {
                        ZStack {
                            if i < b.stage {
                                Circle().fill(Color.tsOkOnDark)
                                Image(systemName: "checkmark").font(.system(size: 13, weight: .heavy)).foregroundStyle(Color.tsInk)
                            } else if i == b.stage {
                                Circle().strokeBorder(Color.white, lineWidth: 2.5)
                                ProgressView().tint(.white).scaleEffect(0.7)
                            } else {
                                Circle().strokeBorder(Color.white.opacity(0.3), lineWidth: 2.5)
                            }
                        }
                        .frame(width: 28, height: 28)
                        Text(name).font(.system(size: 18, weight: i == b.stage ? .bold : .semibold))
                            .opacity(i <= b.stage ? 1 : 0.5)
                    }
                    .accessibilityElement(children: .combine)
                    .accessibilityValue(i < b.stage ? "done" : i == b.stage ? "now" : "next")
                }
            }
            ProgressView(value: b.fraction).tint(Color.tsTape)
            if let left = b.secondsLeft, left > 0 {
                Text(left >= 90 ? "About \(Int((left / 60).rounded())) min left" : "Under 2 min left")
                    .font(.system(size: 15, weight: .semibold)).opacity(0.8)
            }
            Spacer()
            Label("Keep the app open", systemImage: "iphone").font(.system(size: 14, weight: .semibold)).opacity(0.7)
        }
        .foregroundStyle(.white)
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        .background(Color.tsInk.ignoresSafeArea())
    }
}

/// The model, its measured size against the typed size, and Upload
struct ResultView: View {
    @EnvironmentObject var model: AppModel
    @Environment(\.openURL) private var openURL

    var body: some View {
        VStack(spacing: 16) {
            if let result = model.result {
                Text("3D model created").font(.system(size: 26, weight: .heavy)).foregroundStyle(Color.tsInk)
                    .frame(maxWidth: .infinity, alignment: .leading)
                ModelPreview(url: result.usdz)
                    .frame(maxWidth: .infinity, minHeight: 280)
                    .background(Color.white, in: RoundedRectangle(cornerRadius: 18))
                    .accessibilityLabel("The scanned 3D model")
                sizes(result)
                Spacer(minLength: 0)
                if let error = model.uploadError {
                    Text(error).font(.system(size: 14)).foregroundStyle(Color.tsBad).frame(maxWidth: .infinity, alignment: .leading)
                }
                if let listing = model.listing, model.sent {
                    Label("Sent to your listing", systemImage: "checkmark").font(.system(size: 16, weight: .bold))
                        .foregroundStyle(Color.tsOk).frame(maxWidth: .infinity, alignment: .leading)
                    Button("Open my listing") { openURL(listing.reviewURL) }.buttonStyle(PrimaryButton())
                } else if model.listing != nil {
                    Button { model.upload(open: openURL) } label: {
                        HStack(spacing: 8) {
                            if model.uploading { ProgressView().tint(.white) }
                            Text(model.uploading ? "Sending…" : "Upload to my listing")
                        }
                    }
                    .buttonStyle(PrimaryButton()).disabled(model.uploading)
                } else {
                    ShareLink(item: result.glb) { Text("Save the 3D file") }.buttonStyle(PrimaryButton())
                }
                Button("Scan again") { model.startScan() }.buttonStyle(SecondaryButton()).disabled(model.uploading)
            }
        }
        .padding(20)
        .background(Color.tsPage.ignoresSafeArea())
    }

    private func sizes(_ result: ScanResult) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            if let match = model.matches {
                Label(match ? "Matches your size" : "Sizes differ", systemImage: match ? "checkmark" : "exclamationmark")
                    .font(.system(size: 16, weight: .bold)).foregroundStyle(match ? Color.tsOk : Color.tsBad)
            }
            Grid(alignment: .leading, horizontalSpacing: 14, verticalSpacing: 4) {
                GridRow {
                    Text("Scan").foregroundStyle(Color.tsMuted)
                    Text(sizeLine(result.sizeMM)).fontWeight(.semibold).monospacedDigit()
                }
                if let typed = model.info?.typed {
                    GridRow {
                        Text("Typed").foregroundStyle(Color.tsMuted)
                        Text(sizeLine(typed)).fontWeight(.semibold).monospacedDigit()
                    }
                }
            }
            .font(.system(size: 15))
            .foregroundStyle(Color.tsInk)
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.white, in: RoundedRectangle(cornerRadius: 18))
    }
}

struct FailedView: View {
    @EnvironmentObject var model: AppModel
    let message: String

    var body: some View {
        VStack(spacing: 16) {
            Spacer()
            Image(systemName: "exclamationmark.triangle.fill").font(.system(size: 44)).foregroundStyle(Color.tsBrand)
            Text("Something went wrong").font(.system(size: 24, weight: .heavy)).foregroundStyle(Color.tsInk)
            Text(message).font(.system(size: 15)).foregroundStyle(Color.tsMuted).multilineTextAlignment(.center)
            Spacer()
            Button("Try again") { model.startScan() }.buttonStyle(PrimaryButton())
            Button("Close") { model.phase = .start }.buttonStyle(SecondaryButton())
        }
        .padding(24)
        .background(Color.tsPage.ignoresSafeArea())
    }
}

/// The USDZ in a turntable view: drag to turn, pinch to zoom
struct ModelPreview: UIViewRepresentable {
    let url: URL

    func makeUIView(context: Context) -> SCNView {
        let view = SCNView()
        view.backgroundColor = .clear
        view.allowsCameraControl = true
        view.autoenablesDefaultLighting = true
        view.antialiasingMode = .multisampling4X
        if let scene = try? SCNScene(url: url, options: nil) {
            // start from the front, a little to the side and above, like a product photo
            let (lo, hi) = scene.rootNode.boundingBox
            let centre = SCNVector3((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2)
            let size = Swift.max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 0.05)
            let camera = SCNNode()
            camera.camera = SCNCamera()
            camera.camera?.zNear = Double(size) / 100
            camera.position = SCNVector3(centre.x + size * 0.8, centre.y + size * 0.75, centre.z + size * 1.5)
            camera.look(at: centre)
            scene.rootNode.addChildNode(camera)
            view.scene = scene
            view.pointOfView = camera
        }
        return view
    }

    func updateUIView(_ view: SCNView, context: Context) {}
}

/// Lets one button pick its style at run time
struct AnyButtonStyle: ButtonStyle {
    private let make: (Configuration) -> AnyView
    init<S: ButtonStyle>(_ style: S) { make = { AnyView(style.makeBody(configuration: $0)) } }
    func makeBody(configuration: Configuration) -> some View { make(configuration) }
}
