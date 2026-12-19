// Mono PCM16 arrives through stdin. Offline mode renders to memory only.
import AVFoundation
import Foundation

func run() throws {
    let args = CommandLine.arguments
    guard args.count == 3, ["--offline", "--play"].contains(args[1]),
          let rate = Int(args[2]), (8000...192000).contains(rate) else { exit(2) }
    let offline = args[1] == "--offline"
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard !data.isEmpty, data.count % 2 == 0, data.count <= rate * 60,
          let format = AVAudioFormat(standardFormatWithSampleRate: Double(rate), channels: 1),
          let clip = AVAudioPCMBuffer(pcmFormat: format,
                                      frameCapacity: AVAudioFrameCount(data.count / 2)),
          let channel = clip.floatChannelData?[0] else { exit(2) }
    clip.frameLength = clip.frameCapacity
    data.withUnsafeBytes { bytes in
        for i in 0..<Int(clip.frameLength) {
            let sample = bytes.loadUnaligned(fromByteOffset: 2 * i, as: Int16.self)
            channel[i] = Float(Int16(littleEndian: sample)) / 32768
        }
    }
    let engine = AVAudioEngine()
    let player = AVAudioPlayerNode()
    engine.attach(player)
    if #available(macOS 27, *) {
        try engine.connectNode(player, to: engine.mainMixerNode, format: format)
    } else {
        engine.connect(player, to: engine.mainMixerNode, format: format)
    }
    if offline {
        try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 1024)
    } else if engine.outputNode.outputFormat(forBus: 0).channelCount == 0 {
        exit(4)
    }
    try engine.start()
    defer { player.stop(); engine.stop() }
    let done = DispatchSemaphore(value: 0)
    player.scheduleBuffer(clip, completionCallbackType: .dataPlayedBack) { _ in done.signal() }
    if #available(macOS 27, *) { try player.playAudio() } else { player.play() }
    if offline {
        let block = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 1024)!
        var remaining = clip.frameLength
        var peak: Float = 0
        while remaining > 0 {
            let count = min(remaining, block.frameCapacity)
            guard try engine.renderOffline(count, to: block) == .success,
                  block.frameLength == count else { exit(4) }
            let offset = Int(clip.frameLength - remaining)
            let rendered = block.floatChannelData![0]
            for i in 0..<Int(count) {
                // Reject any change large enough to alter a rounded PCM16 sample.
                guard abs(rendered[i] - channel[offset + i]) < 0.5 / 32768 else { exit(6) }
                peak = max(peak, abs(rendered[i]))
            }
            remaining -= count
        }
        print(clip.frameLength, peak)
    } else {
        let duration = Double(clip.frameLength) / Double(rate)
        guard done.wait(timeout: .now() + duration + 3) == .success else { exit(4) }
    }
}

do { try run() } catch { exit(4) }
