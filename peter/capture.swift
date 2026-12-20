import AVFoundation
import Foundation
import Darwin

// The tap has a single writer. Only publish completed bytes, never partial audio.
final class Clip {
    let rate: Int
    let limit: Int
    let stop = DispatchSemaphore(value: 0)
    let done = DispatchSemaphore(value: 0)
    private(set) var samples = [Int16]()
    private(set) var invalid = false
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
            invalid = true
            finished = true
            done.signal()
            return
        }
        let count = min(Int(buffer.frameLength), limit - samples.count)
        for i in 0..<count {
            let x = channel[i].isFinite ? max(-1, min(1, channel[i])) : 0
            samples.append(Int16(clamping: Int((x * 32768).rounded())))
        }
        if samples.count == limit || stop.wait(timeout: .now()) == .success {
            finished = true
            done.signal()
        }
    }
}

enum StopKey { case waiting, finish, abort }

func stopKey(_ fd: Int32) -> StopKey {
    var key = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
    let status = poll(&key, 1, 20)
    if status == 0 { return .waiting }
    var byte: UInt8 = 0
    guard status > 0, key.revents == Int16(POLLIN), read(fd, &byte, 1) == 1,
          byte == 10 else { return .abort }
    return .finish
}

func record(_ seconds: Int, interactive: Bool) -> Clip? {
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
    if CommandLine.arguments[1] == "--panel" {
        let marker = URL(fileURLWithPath: CommandLine.arguments[0])
            .deletingLastPathComponent().appendingPathComponent("ready")
        do { try Data().write(to: marker, options: .withoutOverwriting) }
        catch { return nil }
    }
    let deadline = DispatchTime.now() + .seconds(seconds + 1)
    var stopped = false
    if interactive {
        FileHandle.standardError.write(Data("Recording. Press Enter to finish or Ctrl-C to discard.\n".utf8))
        while clip.done.wait(timeout: .now()) != .success {
            guard DispatchTime.now() < deadline else { return nil }
            let key = stopKey(STDIN_FILENO)
            if key == .abort { return nil }
            if key == .finish {
                clip.stop.signal()
                stopped = true
                guard clip.done.wait(timeout: min(deadline, .now() + .seconds(1))) == .success
                    else { return nil }
                break
            }
        }
    } else if clip.done.wait(timeout: deadline) != .success {
        return nil
    }
    guard !clip.invalid, !clip.samples.isEmpty, stopped || clip.samples.count == clip.limit else { return nil }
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
    let early = Clip(rate: 8000, seconds: 1)
    let keys = Pipe()
    let fd = keys.fileHandleForReading.fileDescriptor
    precondition(stopKey(fd) == .waiting)
    keys.fileHandleForWriting.write(Data([10, 120]))
    precondition(stopKey(fd) == .finish)
    early.stop.signal()
    precondition(stopKey(fd) == .abort)
    early.append(buffer)
    early.append(buffer)
    precondition(early.done.wait(timeout: .now()) == .success && early.samples.count == 4096)
    clip.append(buffer)
    clip.append(buffer)
    return clip
}

// Feed the actual tap buffer handler without requesting microphone access.
func pipelineFixture() -> Clip {
    let clip = Clip(rate: 48000, seconds: 2)
    let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!
    let block = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 1024)!
    block.frameLength = 1024
    let channel = block.floatChannelData![0]
    for start in stride(from: 0, to: clip.limit, by: 1024) {
        for i in 0..<1024 {
            channel[i] = 0.02 * Float(sin(2 * Double.pi * Double(start + i) / 48))
        }
        clip.append(block)
    }
    return clip
}

let args = CommandLine.arguments
guard isatty(STDOUT_FILENO) == 0 else { exit(2) }
let result: Clip
if args.count == 2 && args[1] == "--synthetic" {
    result = synthetic()
} else if args.count == 2 && args[1] == "--pipeline-fixture" {
    result = pipelineFixture()
} else {
    guard args.count == 3, ["--record", "--talk", "--panel"].contains(args[1]), let seconds = Int(args[2]),
          (1...30).contains(seconds) else { exit(2) }
    let interactive = args[1] == "--talk"
    if interactive && isatty(STDIN_FILENO) == 0 { exit(5) }
    if AVCaptureDevice.authorizationStatus(for: .audio) == .notDetermined {
        let ready = DispatchSemaphore(value: 0)
        AVCaptureDevice.requestAccess(for: .audio) { _ in ready.signal() }
        guard ready.wait(timeout: .now() + 30) == .success else { exit(3) }
    }
    guard AVCaptureDevice.authorizationStatus(for: .audio) == .authorized else { exit(3) }
    guard let clip = record(seconds, interactive: interactive) else { exit(4) }
    result = clip
}
var rate = UInt32(result.rate).littleEndian
var output = Data(bytes: &rate, count: 4)
result.samples.withUnsafeBytes { output.append(contentsOf: $0) }
FileHandle.standardOutput.write(output)
