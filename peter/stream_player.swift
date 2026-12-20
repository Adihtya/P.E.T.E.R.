// One 24 kHz mono PCM16 reply. Each packet has a little-endian byte count.
import AVFoundation
import Foundation

func receive(_ count: Int) -> Data {
    var data = Data()
    while data.count < count {
        let part = FileHandle.standardInput.readData(ofLength: count - data.count)
        guard !part.isEmpty else { exit(2) }
        data.append(part)
    }
    return data
}

func run() throws {
    let args = CommandLine.arguments
    guard args.count == 2, ["--offline", "--play"].contains(args[1]),
          let format = AVAudioFormat(standardFormatWithSampleRate: 24000, channels: 1),
          let block = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 1024)
    else { exit(2) }
    let offline = args[1] == "--offline"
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
    let capacity = 3
    let slots = DispatchSemaphore(value: capacity)
    // Keep a tail queued so the offline player never drains between packets.
    var pending: AVAudioPCMBuffer?
    var offset = 0
    func verify(_ clip: AVAudioPCMBuffer, through end: Int) throws {
        let source = clip.floatChannelData![0]
        while offset < end {
            let count = AVAudioFrameCount(min(1024, end - offset))
            guard try engine.renderOffline(count, to: block) == .success,
                  block.frameLength == count else { exit(4) }
            for i in 0..<Int(count) {
                guard abs(block.floatChannelData![0][i] - source[offset+i]) < 0.5 / 32768
                else { exit(6) }
            }
            offset += Int(count)
        }
    }
    var total = 0
    while true {
        let size = receive(4).withUnsafeBytes {
            Int(UInt32(littleEndian: $0.loadUnaligned(as: UInt32.self)))
        }
        if size == 0 { break }
        guard size <= 15360, size % 2 == 0, total + size <= 1440000 else { exit(2) }
        if slots.wait(timeout: .now() + 3) != .success { exit(4) }
        let data = receive(size)
        guard let clip = AVAudioPCMBuffer(pcmFormat: format,
                    frameCapacity: AVAudioFrameCount(size / 2)),
              let channel = clip.floatChannelData?[0] else { exit(4) }
        clip.frameLength = clip.frameCapacity
        data.withUnsafeBytes { bytes in
            for i in 0..<(size / 2) {
                let raw = bytes.loadUnaligned(fromByteOffset: i * 2, as: Int16.self)
                channel[i] = Float(Int16(littleEndian: raw)) / 32768
            }
        }
        if offline {
            player.scheduleBuffer(clip)
        } else {
            player.scheduleBuffer(clip, completionCallbackType: .dataPlayedBack) { _ in slots.signal() }
        }
        if total == 0 {
            if #available(macOS 27, *) { try player.playAudio() } else { player.play() }
        }
        total += size
        if offline {
            if let previous = pending {
                try verify(previous, through: Int(previous.frameLength))
                slots.signal()
            }
            pending = clip
            offset = 0
            try verify(clip, through: max(0, size / 2 - 1024))
        }
        FileHandle.standardOutput.write(Data([1]))
    }
    guard total > 0 else { exit(2) }
    if let last = pending {
        try verify(last, through: Int(last.frameLength))
        slots.signal()
    }
    // Wait until every buffer is complete, then return the permits acquired
    // by this barrier. Dispatch requires a balanced semaphore at destruction.
    for _ in 0..<capacity {
        guard slots.wait(timeout: .now() + 3) == .success else { exit(4) }
    }
    for _ in 0..<capacity { slots.signal() }
    FileHandle.standardOutput.write(Data([2]))
}

do { try run() } catch { exit(4) }
