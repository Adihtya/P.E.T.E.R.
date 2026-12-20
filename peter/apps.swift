// Receive only the confirmed absolute application bundle path.
import AppKit
import Foundation

guard CommandLine.arguments.count == 2 else { exit(2) }
let path = CommandLine.arguments[1]
guard path.hasPrefix("/"), path.lowercased().hasSuffix(".app") else { exit(2) }
let url = URL(fileURLWithPath: path)
let options = NSWorkspace.OpenConfiguration()
options.activates = true
NSWorkspace.shared.openApplication(at: url, configuration: options) { app, error in
    guard error == nil, let running = app, !running.isTerminated,
          running.bundleURL?.resolvingSymlinksInPath().path == url.resolvingSymlinksInPath().path
    else { exit(3) }
    print("verified")
    exit(0)
}
RunLoop.main.run()
