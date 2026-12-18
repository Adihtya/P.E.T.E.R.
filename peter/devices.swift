// Read-only Core Audio snapshot. Never start an audio unit or change a property.
import CoreAudio
import Foundation

let system = AudioObjectID(kAudioObjectSystemObject)
let global = kAudioObjectPropertyScopeGlobal

func values<T>(_ id: AudioObjectID, _ selector: AudioObjectPropertySelector,
               _ initial: T, scope: AudioObjectPropertyScope = global) throws -> [T] {
    var address = AudioObjectPropertyAddress(mSelector: selector, mScope: scope, mElement: 0)
    var size: UInt32 = 0
    func check(_ status: OSStatus) throws {
        if status != noErr { throw NSError(domain: NSOSStatusErrorDomain, code: Int(status)) }
    }
    try check(AudioObjectGetPropertyDataSize(id, &address, 0, nil, &size))
    let stride = MemoryLayout<T>.stride
    guard size > 0 else { return [] }
    guard Int(size) % stride == 0 else { throw CocoaError(.fileReadCorruptFile) }
    var result = Array(repeating: initial, count: Int(size) / stride)
    try result.withUnsafeMutableBytes {
        try check(AudioObjectGetPropertyData(id, &address, 0, nil, &size, $0.baseAddress!))
    }
    return Array(result.prefix(Int(size) / stride))
}

func name(_ id: AudioObjectID) throws -> String {
    var address = AudioObjectPropertyAddress(mSelector: kAudioObjectPropertyName,
                                             mScope: global, mElement: 0)
    var value: Unmanaged<CFString>?
    var size = UInt32(MemoryLayout.size(ofValue: value))
    let status = AudioObjectGetPropertyData(id, &address, 0, nil, &size, &value)
    guard status == noErr, let value else { throw CocoaError(.fileReadUnknown) }
    return value.takeRetainedValue() as String
}

func snapshot() throws -> [[String: Any]] {
    var rows = [[String: Any]]()
    let devices = try values(system, kAudioHardwarePropertyDevices, UInt32(0))
    for (direction, scope, selector) in [
        ("input", kAudioDevicePropertyScopeInput, kAudioHardwarePropertyDefaultInputDevice),
        ("output", kAudioDevicePropertyScopeOutput, kAudioHardwarePropertyDefaultOutputDevice)
    ] {
        let primary = try? values(system, selector, UInt32(0)).first
        for id in devices {
            let streams = try values(id, kAudioDevicePropertyStreams, UInt32(0), scope: scope)
            guard !streams.isEmpty else { continue }
            let formats = try streams.flatMap {
                try values($0, kAudioStreamPropertyVirtualFormat, AudioStreamBasicDescription())
            }
            let rates = try? values(id, kAudioDevicePropertyAvailableNominalSampleRates,
                                    AudioValueRange())
            rows.append(["direction": direction, "name": try name(id), "default": id == primary,
                         "channels": formats.reduce(0) { $0 + Int($1.mChannelsPerFrame) },
                         "current": formats.map { $0.mSampleRate },
                         "ranges": rates?.map { [$0.mMinimum, $0.mMaximum] } ?? []])
        }
    }
    return rows
}

do {
    let data = try JSONSerialization.data(withJSONObject: snapshot())
    FileHandle.standardOutput.write(data)
} catch {
    FileHandle.standardError.write(Data("Core Audio query failed\n".utf8))
    exit(1)
}
