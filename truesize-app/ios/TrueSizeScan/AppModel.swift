import Foundation
import RealityKit
import SwiftUI
import UIKit

/// How far the on-phone build has got. Stages as in Object Capture: point cloud, mesh, texture, optimise.
struct BuildProgress: Equatable {
    var stage = 0
    var fraction = 0.0
    var secondsLeft: TimeInterval?

    static let names = ["Point cloud", "Mesh", "Texture", "Optimise"]

    /// PhotogrammetrySession's processing stage, by name (so a new stage in a later iOS cannot break the build)
    static func index(of stage: String) -> Int? {
        switch stage {
        case let s where s.contains("preProcessing") || s.contains("imageAlignment") || s.contains("pointCloud"): return 0
        case let s where s.contains("mesh"): return 1
        case let s where s.contains("texture"): return 2
        case let s where s.contains("optimi"): return 3
        default: return nil
        }
    }
}

/// The finished scan: the USDZ from Object Capture, the GLB for the website and the size measured from it.
struct ScanResult: Equatable {
    let usdz: URL
    let glb: URL
    /// [L, W, H] in mm, the longer floor side first
    let sizeMM: [Double]
}

@MainActor
final class AppModel: ObservableObject {
    enum Phase: Equatable { case start, unsupported, capture, building, done, failed(String) }

    @Published var listing: Listing?
    @Published var info: ListingInfo?
    @Published var phase: Phase = .start
    @Published var session: ObjectCaptureSession?
    @Published var rounds = 1
    @Published var build = BuildProgress()
    @Published var result: ScanResult?
    @Published var uploading = false
    @Published var uploadError: String?
    /// the result went to the listing; a second tap would add the same scan again
    @Published var sent = false

    private var folder: URL?
    private var stateTask: Task<Void, Never>?
    private var stopping = false

    /// Launch with -forceUnsupported YES to see the "can't scan" screen on a LiDAR iPhone.
    var canScan: Bool {
        #if DEBUG
        if Demo.screen == "start" { return true }
        #endif
        return ObjectCaptureSession.isSupported && !UserDefaults.standard.bool(forKey: "forceUnsupported")
    }

    init() {
        #if DEBUG
        Task { @MainActor [weak self] in
            if let self { await Demo.run(self) }
        }
        #endif
    }

    /// The size check the website will do (each side within 5%), shown before sending
    var matches: Bool? {
        guard let typed = info?.typed, let scan = result?.sizeMM else { return nil }
        return zip(scan, typed).allSatisfy { abs($0 - $1) / $1 <= 0.05 }
    }

    /// A link from the website. While a scan is being taken, built or sent, it is ignored: the scan belongs to the
    /// listing it was started for.
    func open(_ url: URL) {
        guard let listing = Listing(url: url), phase != .capture, phase != .building, !uploading else { return }
        self.listing = listing
        info = nil
        Task { [weak self] in
            let info = try? await API.info(listing)
            if self?.listing == listing { self?.info = info }  // not a late answer for an earlier link
        }
        startScan()
    }

    func startScan() {
        guard canScan else { phase = .unsupported; return }
        stopCapture()
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("Scan", isDirectory: true)
        try? FileManager.default.removeItem(at: dir)
        let images = dir.appendingPathComponent("Images/", isDirectory: true)
        let checkpoint = dir.appendingPathComponent("Checkpoint/", isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: images, withIntermediateDirectories: true)
            try FileManager.default.createDirectory(at: checkpoint, withIntermediateDirectories: true)
        } catch {
            phase = .failed("There is no room on this iPhone to save the scan.")
            return
        }
        folder = dir
        result = nil
        uploadError = nil
        sent = false
        rounds = 1
        var configuration = ObjectCaptureSession.Configuration()
        configuration.checkpointDirectory = checkpoint
        let session = ObjectCaptureSession()
        session.start(imagesDirectory: images, configuration: configuration)
        self.session = session
        stopping = false
        phase = .capture
        UIApplication.shared.isIdleTimerDisabled = true
        stateTask = Task { [weak self] in
            for await state in session.stateUpdates {
                self?.onState(state)
            }
        }
    }

    /// The close button while scanning
    func cancelScan() {
        stopping = true
        session?.cancel()
        stopCapture()
        phase = .start
    }

    private func stopCapture() {
        stateTask?.cancel()
        stateTask = nil
        session = nil
        UIApplication.shared.isIdleTimerDisabled = false
    }

    private func onState(_ state: ObjectCaptureSession.CaptureState) {
        switch state {
        case .completed:
            // Apple: let the capture session go before building on the phone, it needs the memory
            stopCapture()
            phase = .building
            UIApplication.shared.isIdleTimerDisabled = true
            Task { [weak self] in await self?.reconstruct() }
        case .failed(let error):
            stopCapture()
            if stopping { return }
            phase = .failed("The scan stopped: \(error.localizedDescription)")
        default:
            break
        }
    }

    private func reconstruct() async {
        guard let dir = folder else { return }
        build = BuildProgress()
        let usdz = dir.appendingPathComponent("model.usdz")
        do {
            var configuration = PhotogrammetrySession.Configuration()
            configuration.checkpointDirectory = dir.appendingPathComponent("Checkpoint/", isDirectory: true)
            let photogrammetry = try PhotogrammetrySession(input: dir.appendingPathComponent("Images/", isDirectory: true),
                                                           configuration: configuration)
            try photogrammetry.process(requests: [.modelFile(url: usdz)])
            outputs: for try await output in photogrammetry.outputs {
                switch output {
                case .requestProgress(_, let fraction):
                    build.fraction = fraction
                case .requestProgressInfo(_, let info):
                    if let stage = info.processingStage, let i = BuildProgress.index(of: String(describing: stage)) {
                        build.stage = max(build.stage, i)
                    }
                    build.secondsLeft = info.estimatedRemainingTime
                case .requestError(_, let error):
                    throw error
                case .processingCancelled:
                    throw ScanError("Building the model was stopped.")
                case .processingComplete:
                    break outputs
                default:
                    break
                }
            }
            build.fraction = 1
            result = try await ModelFiles.prepare(usdz: usdz, in: dir)
            build.stage = BuildProgress.names.count
            phase = .done
        } catch {
            phase = .failed(ScanError.text(error))
        }
        UIApplication.shared.isIdleTimerDisabled = false
    }

    /// Send the GLB to the listing, then show the listing's Review page on the website
    func upload(open: OpenURLAction) {
        guard let listing, let result, !uploading else { return }
        uploading = true
        uploadError = nil
        Task { [weak self] in
            do {
                try await API.upload(result.glb, to: listing)
                self?.uploading = false
                self?.sent = true
                open(listing.reviewURL)
            } catch {
                self?.uploading = false
                self?.uploadError = ScanError.text(error)
            }
        }
    }
}

enum ModelFiles {
    /// Measure the USDZ with RealityKit (metres, on the main actor) and write the GLB the website reads (off it, so
    /// the screen keeps moving while the mesh and the texture are copied).
    @MainActor
    static func prepare(usdz: URL, in dir: URL) async throws -> ScanResult {
        let entity = try Entity.load(contentsOf: usdz)
        let extents = entity.visualBounds(relativeTo: nil).extents
        let glb = dir.appendingPathComponent("model.glb")
        let size = try await Task.detached(priority: .userInitiated) {
            try GLBWriter.write(usdz: usdz, to: glb, metres: extents)
        }.value
        return ScanResult(usdz: usdz, glb: glb, sizeMM: size)
    }
}
