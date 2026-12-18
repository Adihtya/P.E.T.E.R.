import AVFoundation
import Foundation

// The tap has a single writer. Only publish completed bytes, never partial audio.
final class Clip {
    let rate: Int
    let limit: Int
    let done = DispatchSemaphore(value: 0)
    private(set) var samples = [Int16]()
    private var finished = false

    init(rate: Int, seconds: Int) {
        self.rate = rate
        limit = rate * seconds
        samples.reserveCapacity(limit)
    }

    func append(_ buffer: AVAudioPCMBuffer) {
        guard !finished else { return }
        guard buffer.format.sampleRate == Double(rate),
              !buffer.format.isInterleaved, let channel = buffer.floatChannelData?[0] else {
            finished = true
            done.signal()
            return
        }
        let count = min(Int(buffer.frameLength), limit - samples.count)
        for i in 0..<count {
            let x = channel[i].isFinite ? max(-1, min(1, channel[i])) : 0
            samples.append(Int16(clamping: Int((x * 32768).rounded())))
        }
        if samples.count == limit {
            finished = true
            done.signal()
        }
    }
}

func record(_ seconds: Int) -> Clip? {
    let engine = AVAudioEngine()
    let input = engine.inputNode
    let format = input.outputFormat(forBus: 0)
    guard format.channelCount > 0, (1...192000).contains(format.sampleRate),
          format.sampleRate.rounded() == format.sampleRate else { return nil }
    let clip = Clip(rate: Int(format.sampleRate), seconds: seconds)
    let tap: AVAudioNodeTapBlock = { buffer, _ in clip.append(buffer) }
    if #available(macOS 27, *) {
        do { try input.__installTap(onBus: 0, bufferSize: 1024, format: format, error: (), block: tap) }
        catch { return nil }
    } else {
        input.installTap(onBus: 0, bufferSize: 1024, format: format, block: tap)
    }
    defer {
        engine.stop()
        input.removeTap(onBus: 0)
    }
    do { try engine.start() } catch { return nil }
    guard clip.done.wait(timeout: .now() + .seconds(seconds + 1)) == .success,
          clip.samples.count == clip.limit else { return nil }
    return clip
}

func synthetic() -> Clip {
    let clip = Clip(rate: 8000, seconds: 1)
    let format = AVAudioFormat(standardFormatWithSampleRate: 8000, channels: 1)!
    let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)!
    buffer.frameLength = 4096
    let samples = buffer.floatChannelData![0]
    samples.initialize(repeating: 0, count: 4096)
    samples[0] = -1
    samples[1] = 1
    samples[2] = 0.5
    clip.append(buffer)
    clip.append(buffer)
    return clip
}

let args = CommandLine.arguments
guard isatty(STDOUT_FILENO) == 0 else { exit(2) }
let result: Clip
if args.count == 2 && args[1] == "--synthetic" {
    result = synthetic()
} else {
    guard args.count == 3, args[1] == "--record", let seconds = Int(args[2]),
          (1...30).contains(seconds) else { exit(2) }
    if AVCaptureDevice.authorizationStatus(for: .audio) == .notDetermined {
        let ready = DispatchSemaphore(value: 0)
        AVCaptureDevice.requestAccess(for: .audio) { _ in ready.signal() }
        guard ready.wait(timeout: .now() + 30) == .success else { exit(3) }
    }
    guard AVCaptureDevice.authorizationStatus(for: .audio) == .authorized else { exit(3) }
    guard let clip = record(seconds) else { exit(4) }
    result = clip
}
var rate = UInt32(result.rate).littleEndian
var output = Data(bytes: &rate, count: 4)
result.samples.withUnsafeBytes { output.append(contentsOf: $0) }
FileHandle.standardOutput.write(output)
