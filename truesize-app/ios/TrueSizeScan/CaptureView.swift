import RealityKit
import SwiftUI

/// Scanning, as in Apple Object Capture: point at the product, fit the box round it, then walk round while the dial
/// fills and the point cloud grows. After each round: another round, flip it over, or finish.
/// The overlay reads the session four times a second, so it follows the session whatever iOS does to observe it.
struct CaptureView: View {
    @EnvironmentObject var model: AppModel
    let session: ObjectCaptureSession

    var body: some View {
        TimelineView(.periodic(from: .now, by: 0.25)) { _ in
            ZStack {
                if session.userCompletedScanPass {
                    RoundDoneView(session: session)
                } else {
                    ObjectCaptureView(session: session).ignoresSafeArea()
                    VStack(spacing: 0) {
                        top
                        Spacer()
                        bottom
                    }
                    .padding(.horizontal, 20)
                    .padding(.bottom, 12)
                }
            }
        }
        .background(Color.black.ignoresSafeArea())
    }

    private var top: some View {
        HStack(alignment: .center, spacing: 12) {
            Button { model.cancelScan() } label: {
                Image(systemName: "xmark").font(.system(size: 17, weight: .bold)).frame(width: 44, height: 44)
                    .background(.ultraThinMaterial, in: Circle())
            }
            .foregroundStyle(.white)
            .accessibilityLabel("Stop scanning")
            VStack(alignment: .leading, spacing: 2) {
                Text(model.info?.title ?? "3D scan").font(.system(size: 16, weight: .bold)).lineLimit(1)
                if case .capturing = session.state {
                    Text("Round \(model.rounds) · \(session.numberOfShotsTaken) shots").font(.system(size: 13, weight: .semibold))
                        .monospacedDigit().opacity(0.85)
                }
            }
            .foregroundStyle(.white)
            .shadow(color: .black.opacity(0.4), radius: 3)
            Spacer()
        }
        .padding(.top, 8)
    }

    /// What to do now, in two to four words, and the one button for it
    @ViewBuilder private var bottom: some View {
        switch session.state {
        case .initializing:
            ProgressView().tint(.white).padding(.bottom, 40)
        case .ready:
            hint("Centre the dot on it")
            Button("Continue") { _ = session.startDetecting() }.buttonStyle(PrimaryButton())
        case .detecting:
            hint("Fit the box round it")
            HStack(spacing: 10) {
                Button("Reset") { session.resetDetection() }.buttonStyle(SecondaryButton(dark: true)).frame(width: 110)
                Button("Start") { session.startCapturing() }.buttonStyle(PrimaryButton())
            }
        case .capturing:
            hint(feedback ?? "Walk slowly round it")
            if session.numberOfShotsTaken >= 20 {
                Button("Finish") { session.finish() }.buttonStyle(SecondaryButton(dark: true)).frame(width: 140)
            }
        case .finishing:
            hint("Saving…")
            ProgressView().tint(.white)
        default:
            EmptyView()
        }
    }

    private func hint(_ text: String) -> some View {
        Text(text)
            .font(.system(size: 17, weight: .semibold))
            .foregroundStyle(.white)
            .padding(.horizontal, 16).padding(.vertical, 10)
            .background(.ultraThinMaterial, in: Capsule())
            .padding(.bottom, 14)
    }

    /// Object Capture's feedback, read by name so a new kind in a later iOS cannot break the build
    private var feedback: String? {
        let names = session.feedback.map { String(describing: $0) }
        let words: [(String, String)] = [
            ("objectTooClose", "Move back"), ("objectTooFar", "Move closer"), ("movingTooFast", "Slow down"),
            ("environmentTooDark", "More light"), ("environmentLowLight", "More light"),
            ("outOfFieldOfView", "Keep it in view"), ("objectNotDetected", "Point at the product"),
            ("overCapturing", "Keep walking round"),
        ]
        return words.first { pair in names.contains { $0.contains(pair.0) } }?.1
    }
}

/// After a round: the points so far, the rounds done, and what next
struct RoundDoneView: View {
    @EnvironmentObject var model: AppModel
    let session: ObjectCaptureSession

    var body: some View {
        VStack(spacing: 16) {
            ObjectCapturePointCloudView(session: session)
                .frame(maxWidth: .infinity, maxHeight: 360)
            HStack(spacing: 10) {
                ForEach(1...3, id: \.self) { i in
                    ZStack {
                        Circle().fill(i <= model.rounds ? Color.tsOkOnDark : Color.white.opacity(0.18)).frame(width: 34, height: 34)
                        if i <= model.rounds {
                            Image(systemName: "checkmark").font(.system(size: 15, weight: .heavy)).foregroundStyle(Color.tsInk)
                        } else {
                            Text("\(i)").font(.system(size: 15, weight: .bold)).foregroundStyle(.white)
                        }
                    }
                }
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("\(model.rounds) of 3 rounds done")
            Text(model.rounds >= 3 ? "All rounds done" : "Round \(model.rounds) done")
                .font(.system(size: 22, weight: .heavy)).foregroundStyle(.white)
            Spacer(minLength: 0)
            VStack(spacing: 10) {
                if model.rounds >= 3 {
                    Button("Finish") { session.finish() }.buttonStyle(PrimaryButton())
                } else {
                    Button("Next round, from lower down") { model.rounds += 1; session.beginNewScanPass() }.buttonStyle(PrimaryButton())
                    Button("Flip it over for the bottom") { model.rounds += 1; session.beginNewScanPassAfterFlip() }
                        .buttonStyle(SecondaryButton(dark: true))
                    Button("Finish now") { session.finish() }
                        .font(.system(size: 15, weight: .semibold)).foregroundStyle(.white.opacity(0.85)).frame(minHeight: 44)
                }
            }
        }
        .padding(20)
        .background(Color.tsInk.ignoresSafeArea())
    }
}
