// The chyron's server (Sources/RehearsalPlayer/ChyronServer.swift) alone, for chyrontest/test.py: serves a made-up state
// on the ports given and prints what the player would say.
import Foundation

let ports = CommandLine.arguments.dropFirst().compactMap { UInt16($0) }
let started = Date().timeIntervalSince1970
setlinebuf(stdout)
let server = ChyronServer(ports: ports, state: { _, _ in ["started": started, "song": "Test"] }, tell: { print("say:", $0) })
RunLoop.main.run()
