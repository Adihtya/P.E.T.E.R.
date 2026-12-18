import AVFoundation
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let file = try AVAudioFile(forReading: url, commonFormat: .pcmFormatInt16, interleaved: false)
let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length))!
try file.read(into: buffer)
precondition(buffer.format.sampleRate == 16000 && buffer.format.channelCount == 1)
FileHandle.standardOutput.write(Data(bytes: buffer.int16ChannelData![0], count: Int(buffer.frameLength) * 2))
