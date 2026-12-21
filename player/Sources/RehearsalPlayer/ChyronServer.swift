// Serves the chyron and the player's state (Chyron.swift) on this Mac; chyrontest/ tests it with ports taken.
import Foundation
import Network

/// a little HTTP server on the loopback address, answered on the main thread, where the player's state lives
final class ChyronServer {
    /// the ports to try, in order: if another program has the first, the OBS loader (chyron-obs.html) and
    /// needle/rehearsal_status.py look on the others too, so keep the three lists the same.
    /// With the "chyronPort" default set, only that one.
    static var ports: [UInt16] {
        if let p = UInt16(exactly: UserDefaults.standard.integer(forKey: "chyronPort")), p != 0 { return [p] }
        return [8766, 18766, 28766]
    }
    /// the port it's serving on; nil while it has none
    private(set) var port: UInt16?
    var address: String? { port.map { "http://localhost:\($0)/" } }
    private let ports: [UInt16]
    private var listener: NWListener?
    private let state: (Double?, Double) -> [String: Any]
    /// answers /lit/..., whenever it's ready and on any queue: route, query, and what to call with a type and the bytes (nil: not there)
    typealias Lit = (String, [String: String], @escaping (String, Data?) -> Void) -> Void
    private let lit: Lit?
    private let tell: (String) -> Void
    private var toldNone = false

    init(ports: [UInt16] = ChyronServer.ports, state: @escaping (Double?, Double) -> [String: Any], lit: Lit? = nil, tell: @escaping (String) -> Void) {
        self.ports = ports
        self.state = state
        self.lit = lit
        self.tell = tell
        listen(0)
    }

    /// A port another program has just left can't be had for up to 30 s, while macOS closes its last connections (OBS asks
    /// twice a second, so there are always some); nor can the player's own, reopened at once.
    /// takes the i-th port, or the next one that's free; with none free, starts over every second until one is
    private func listen(_ i: Int) {
        guard i < ports.count else {
            if !toldNone {
                toldNone = true
                tell("No chyron yet: port \(ports.map(String.init).joined(separator: ", ")) in use. Still trying.")
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [weak self] in self?.listen(0) }
            return
        }
        let params = NWParameters.tcp
        params.allowLocalEndpointReuse = true
        params.requiredLocalEndpoint = .hostPort(host: .ipv4(.loopback), port: NWEndpoint.Port(rawValue: ports[i])!)
        guard let l = try? NWListener(using: params) else { return listen(i + 1) }
        listener = l
        l.newConnectionHandler = { [weak self] c in
            c.start(queue: .main)
            self?.read(c, Data())
        }
        l.stateUpdateHandler = { [weak self, weak l] s in
            guard let self, let l, l === self.listener else { return }
            switch s {
            case .ready:
                self.port = self.ports[i]
                if i > 0 { self.tell("Chyron on port \(self.ports[i]), as \(self.ports[0]) is in use. OBS finds it by itself.") }
                else if self.toldNone { self.tell("The chyron is on") }
                self.toldNone = false
            case .failed, .waiting:
                // one that was serving starts over from the first port
                let served = self.port != nil
                self.port = nil
                self.listener = nil
                l.cancel()
                self.listen(served ? 0 : i + 1)
            default: break
            }
        }
        l.start(queue: .main)
    }

    private func read(_ c: NWConnection, _ got: Data) {
        c.receive(minimumIncompleteLength: 1, maximumLength: 16384) { [weak self] data, _, done, err in
            guard let self else { c.cancel(); return }
            let all = got + (data ?? Data())
            if let head = String(data: all, encoding: .utf8), head.contains("\r\n\r\n") {
                let path = head.split(separator: " ").dropFirst().first.map(String.init) ?? "/"
                self.answer(c, path)
            } else if done || err != nil || all.count > 65536 {
                c.cancel()
            } else {
                self.read(c, all)
            }
        }
    }

    private func answer(_ c: NWConnection, _ path: String) {
        let route = path.split(separator: "?").first.map(String.init) ?? "/"
        if route.hasPrefix("/lit/"), let lit {
            let q = Dictionary((URLComponents(string: path)?.queryItems ?? []).map { ($0.name, $0.value ?? "") }, uniquingKeysWith: { a, _ in a })
            return lit(route, q) { type, data in
                if let data { self.send(c, "200 OK", type, data) } else { self.send(c, "404 Not Found", "text/plain", Data("not here".utf8)) }
            }
        }
        let (status, type, body): (String, String, Data)
        switch route {
        case "/state":
            let items = URLComponents(string: path)?.queryItems ?? []
            let at = items.first { $0.name == "at" }?.value.flatMap(Double.init)
            // lead: milliseconds ahead of the playhead, for OBS's delay
            let lead = (items.first { $0.name == "lead" }?.value.flatMap(Double.init) ?? 0) / 1000
            let d = (try? JSONSerialization.data(withJSONObject: state(at, min(max(lead, 0), 2)), options: [.sortedKeys])) ?? Data("{}".utf8)
            (status, type, body) = ("200 OK", "application/json", d)
        case "/", "/index.html":
            // read on every request, so a changed chyron.html in the app shows at the next reload
            if let u = Bundle.main.url(forResource: "chyron", withExtension: "html"), let d = try? Data(contentsOf: u) {
                (status, type, body) = ("200 OK", "text/html; charset=utf-8", d)
            } else {
                (status, type, body) = ("404 Not Found", "text/plain", Data("chyron.html isn't in the app: build it with build.sh".utf8))
            }
        default:
            (status, type, body) = ("404 Not Found", "text/plain", Data("not here".utf8))
        }
        send(c, status, type, body)
    }

    private func send(_ c: NWConnection, _ status: String, _ type: String, _ body: Data) {
        let head = "HTTP/1.1 \(status)\r\nContent-Type: \(type)\r\nContent-Length: \(body.count)\r\n"
            + "Cache-Control: no-store\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n"
        c.send(content: Data(head.utf8) + body, completion: .contentProcessed { _ in c.cancel() })
    }
}
