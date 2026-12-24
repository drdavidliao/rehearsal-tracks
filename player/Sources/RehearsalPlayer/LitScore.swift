// Notes that light on the score while they sound (LIT_SCORES.md): when each head lights, worked out once for a song, and what
// the chyron page needs to show the score in OBS (chyron.html, "the lit score").
import AppKit
import CEngine
import PDFKit

/// one notehead's light
struct Light { let voice: Int; let page: Int; let x, y: Double; let on, off: Double }

enum Lights {
    /// Parts with the same written beat light together: the map's starts follow each singer's own attack, tens of milliseconds
    /// apart, which would flicker. Parts on different beats keep their own times. A tied note lights a head at a time.
    static func make(_ m: SongMap, voices: [Voice]) -> [Light] {
        let notes = m.notes ?? []
        func passMark(_ n: Note) -> Int { n.id.filter { $0 == "'" }.count }
        struct Beat: Hashable { let bar: Int; let beat: Double }
        let together = Dictionary(grouping: notes) { Beat(bar: $0.bar, beat: $0.beat) }.mapValues { $0.map(\.start).sorted() }
        func on(_ n: Note) -> Double {
            let s = together[Beat(bar: n.bar, beat: n.beat)]!.filter { abs($0 - n.start) < 0.3 }       // this time through only
            let mid = s[s.count / 2]
            return abs(mid - n.start) < 0.22 && mid < n.end - 0.05 ? mid : n.start
        }
        var out: [Light] = []
        for (v, voice) in voices.enumerated() {
            let mine = notes.filter { $0.part == voice.key }.sorted { $0.start < $1.start }
            for (i, n) in mine.enumerated() {
                let a = on(n)
                // up to the part's next note, when the one runs into the other, so no gap or overlap comes of moving the starts
                // (a divided part can hold one note while its other moves on: that isn't running into it)
                let next = mine[(i + 1)...].prefix(12).first { abs($0.start - n.end) < 0.06 && $0.start > n.start + 0.03 }
                let z = max(next.map(on) ?? n.end, a + 0.04)
                for (k, h) in n.heads.enumerated() {
                    let t0 = n.splits && k > 0 ? min(h.t!, z) : a
                    let t1 = n.splits && k + 1 < n.heads.count ? min(n.heads[k + 1].t!, z) : z
                    if t1 > t0 { out.append(Light(voice: v, page: h.page, x: h.x, y: h.y, on: t0, off: t1)) }
                }
            }
        }
        // A map that times a repeated bar's notes on its first time through only: the later times get the same lights, beat for
        // beat. A map with notes of later passes (ids ending in ') has said what each pass sings.
        if !notes.contains(where: { passMark($0) > 0 }) {
            var first: [Int: Int] = [:], more: [Light] = []
            for (i, b) in m.bars.enumerated() {
                guard let j = first[b.num] else { first[b.num] = i; continue }
                let a = m.bars[j]
                let here = { (l: Light, b: Bar) in l.on >= b.beat_t[0] - 0.05 && l.on < b.end_t - 0.05 }
                if a.beat_t.count != b.beat_t.count || out.contains(where: { here($0, b) }) { continue }
                let ta = a.beat_t + [a.end_t], tb = b.beat_t + [b.end_t]
                func moved(_ t: Double) -> Double {
                    let k = min(max((ta.lastIndex { $0 <= t } ?? 0), 0), ta.count - 2)
                    return tb[k] + (t - ta[k]) / max(ta[k + 1] - ta[k], 1e-6) * (tb[k + 1] - tb[k])
                }
                for l in out where here(l, a) { more.append(Light(voice: l.voice, page: l.page, x: l.x, y: l.y, on: moved(l.on), off: moved(l.off))) }
            }
            out += more
        }
        return out.sorted { $0.on < $1.on }
    }

    /// the parts' colours top to bottom, told apart by a colour-blind eye too; the lesson marks on the scores use the same ones
    static func colours(_ n: Int) -> [String] {
        let red = "D55E00", gold = "E69F00", pink = "CC79A7", green = "009E73", blue = "0072B2", sky = "56B4E9", plum = "8A5CD0", brown = "8C6D46"
        switch n {
        case 1: return [red]
        case 2: return [red, blue]
        case 3: return [red, green, blue]
        case 4: return [red, gold, green, blue]
        case 5: return [red, gold, pink, green, blue]
        default: return Array([red, gold, pink, green, sky, blue, plum, brown].prefix(n))
        }
    }
    static func colour(_ hex: String) -> NSColor {
        let v = Int(hex, radix: 16) ?? 0
        return NSColor(srgbRed: CGFloat(v >> 16) / 255, green: CGFloat(v >> 8 & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1)
    }
}

extension Player {
    /// the voices that sound, as bits
    var heardMask: Int32 {
        switch mode {
        case .balanced: return allVoices
        case .only(let i): return Int32(1 << i)
        case .other: return otherVoices
        }
    }
    /// the copy of a score with its sung words taken out (no_words.py), if there is one made since the score last changed
    static func wordless(_ folder: URL, _ name: String) -> URL? {
        let src = folder.appendingPathComponent(name), dst = folder.appendingPathComponent("_build/no words").appendingPathComponent(src.lastPathComponent)
        func date(_ u: URL) -> Date? { (try? FileManager.default.attributesOfItem(atPath: u.path))?[.modificationDate] as? Date }
        guard let d = date(dst), let s = date(src), d >= s else { return nil }
        return dst
    }
}

extension Overlay {
    /// A light over each head sounding in the parts heard, seen through so the head shows. One head two parts share is lit in bands,
    /// the higher part's colour on top.
    func drawLights(_ c: ScoreCanvas) {
        guard let p = c.player, p.lightNotes, let doc = c.pdf.document else { return }
        let t = engine_position(), mask = p.heardMask
        let cols = Lights.colours(p.voices.count).map(Lights.colour)
        struct Place: Hashable { let page: Int; let x, y: Double }
        var lit: [Place: [Int]] = [:]
        for l in p.lights {
            if l.on > t + eps { break }
            if l.off > t + eps, mask & Int32(1 << l.voice) != 0 { lit[Place(page: l.page, x: l.x, y: l.y), default: []].append(l.voice) }
        }
        for (h, vs) in lit {
            guard let page = doc.page(at: h.page), c.pdf.visiblePages.contains(page) else { continue }
            let a = c.pdf.convert(NSPoint(x: h.x - 7, y: pageTop(page) - h.y - 5.2), from: page)
            let b = c.pdf.convert(NSPoint(x: h.x + 7, y: pageTop(page) - h.y + 5.2), from: page)
            let r = NSRect(x: min(a.x, b.x), y: min(a.y, b.y), width: abs(a.x - b.x), height: abs(a.y - b.y))
            NSGraphicsContext.saveGraphicsState()
            NSBezierPath(ovalIn: r).addClip()
            let each = r.height / CGFloat(vs.count)
            for (k, v) in vs.sorted().enumerated() {
                (p.darkScore ? cols[v].blended(withFraction: 0.25, of: .white)! : cols[v]).withAlphaComponent(p.darkScore ? 0.65 : 0.55).setFill()
                NSRect(x: r.minX, y: r.maxY - each * CGFloat(k + 1), width: r.width, height: each).fill()
            }
            NSGraphicsContext.restoreGraphicsState()
        }
    }
}

/// A song's score for the chyron page: its pages as pictures, where each system's staves are and who sings on them, the bars as
/// played, and the lights. Worked out off the main thread, so opening a song and the score on screen don't wait for it.
final class LitSong {
    let id = String(Int(Date().timeIntervalSince1970 * 1000))
    private let work = DispatchQueue(label: "lit score", qos: .userInitiated)
    private var docs: [String: PDFDocument] = [:]        // used on `work` only
    private var pictures: [String: Data] = [:]
    private var json: Data?
    let wordless, dark: Bool

    init(map m: SongMap, folder: URL, voices: [Voice], lights: [Light]) {
        let urls: [String: URL?] = ["": folder.appendingPathComponent(m.score), "d": m.score_dark.map { folder.appendingPathComponent($0) },
                                    "w": Player.wordless(folder, m.score), "wd": m.score_dark.flatMap { Player.wordless(folder, $0) }]
        wordless = urls["w"]! != nil
        dark = urls["d"]! != nil
        work.async { [self] in
            for (k, u) in urls { if let u { docs[k] = PDFDocument(url: u) } }
            json = describe(m, voices, lights)
        }
    }

    func song(_ reply: @escaping (Data?) -> Void) { work.async { reply(self.json) } }

    /// page n as a PNG at 3 pixels a point, its whole media box, as the map measures it
    func page(_ n: Int, words: Bool, dark d: Bool, _ reply: @escaping (Data?) -> Void) {
        work.async { [self] in
            let k = (words || docs["w"] == nil ? "" : "w") + (d && docs[(words || docs["w"] == nil ? "" : "w") + "d"] != nil ? "d" : "")
            let name = "\(k)/\(n)"
            if pictures[name] == nil, let p = docs[k]?.page(at: n), let im = Self.draw(p, 3, gray: false) {
                pictures[name] = NSBitmapImageRep(cgImage: im).representation(using: .png, properties: [:])
            }
            reply(pictures[name])
        }
    }

    static func draw(_ p: PDFPage, _ k: CGFloat, gray: Bool) -> CGImage? {
        context(p, k, gray: gray)?.makeImage()
    }
    static func context(_ p: PDFPage, _ k: CGFloat, gray: Bool) -> CGContext? {
        let box = p.bounds(for: .mediaBox)
        guard let g = CGContext(data: nil, width: Int((box.width * k).rounded()), height: Int((box.height * k).rounded()), bitsPerComponent: 8, bytesPerRow: 0,
                                space: gray ? CGColorSpaceCreateDeviceGray() : CGColorSpace(name: CGColorSpace.sRGB)!,
                                bitmapInfo: gray ? CGImageAlphaInfo.none.rawValue : CGImageAlphaInfo.noneSkipLast.rawValue) else { return nil }
        g.setFillColor(gray: 1, alpha: 1); g.fill(CGRect(x: 0, y: 0, width: g.width, height: g.height))
        g.scaleBy(x: k, y: k)
        g.translateBy(x: -box.minX, y: -box.minY)
        p.draw(with: .mediaBox, to: g)
        return g
    }

    // ---- where the staves are ----

    /// a page's ink: how dark each row is between two x's, and whether it's a staff line there
    private struct Ink {
        let w, h, stride: Int; let px: [UInt8]; let k: Double, x0: Double
        init?(_ p: PDFPage, _ k: CGFloat = 3) {
            guard let g = LitSong.context(p, k, gray: true), let d = g.data else { return nil }
            w = g.width; h = g.height; stride = g.bytesPerRow; self.k = Double(k); x0 = Double(p.bounds(for: .mediaBox).minX)
            px = [UInt8](UnsafeRawBufferPointer(start: d, count: stride * h))
        }
        func dark(_ row: Int, _ a: Double, _ b: Double) -> Double {
            let i = max(0, Int((a - x0) * k)), j = min(w, Int((b - x0) * k))
            guard row >= 0, row < h, j > i else { return 0 }
            var n = 0
            for x in i..<j where px[row * stride + x] < 200 { n += 1 }
            return Double(n) / Double(j - i)
        }
        /// the staves' top and bottom lines between two heights. Read in narrow slices, as a scan leans and beams or ties hide lines
        /// in places, and kept when two slices agree.
        func staves(_ top: Double, _ bottom: Double, _ xa: Double, _ xb: Double) -> [(Double, Double)] {
            var found: [(Double, Double)] = []
            let slices = 16
            for q in 0..<slices {
                let a = xa + (xb - xa) * Double(q) / Double(slices), b = a + (xb - xa) / Double(slices)
                var lines: [Double] = [], run: [Int] = []
                for row in Int(top * k)...Int(bottom * k) + 1 {
                    if row <= Int(bottom * k), dark(row, a, b) > 0.75 { run.append(row) }
                    else if !run.isEmpty { if run.count <= Int(2 * k) { lines.append(Double(run[0] + run.last! + 1) / 2 / k) }; run = [] }
                }
                // five lines evenly apart, whatever else is dark between them
                var i = 0
                next: while i < lines.count {
                    for j in lines.indices where j > i && lines[j] - lines[i] > 2.2 && lines[j] - lines[i] < 10 {
                        let gap = lines[j] - lines[i]
                        // from line to line, as rounding to whole pixels adds up over four gaps
                        var at = [i, j]
                        while at.count < 5, let n = lines.indices.filter({ $0 > at.last! }).min(by: { abs(lines[$0] - lines[at.last!] - gap) < abs(lines[$1] - lines[at.last!] - gap) }),
                              abs(lines[n] - lines[at.last!] - gap) < 0.75 { at.append(n) }
                        if at.count == 5, abs(lines[at[4]] - lines[i] - 4 * gap) < 1.8 { found.append((lines[i], lines[at[4]])); i = at[4] + 1; continue next }
                    }
                    i += 1
                }
            }
            var groups: [[(Double, Double)]] = []
            for f in found.sorted(by: { $0.0 + $0.1 < $1.0 + $1.1 }) {
                if let g = groups.last?.last, abs((g.0 + g.1) - (f.0 + f.1)) < 5 { groups[groups.count - 1].append(f) } else { groups.append([f]) }
            }
            var out: [(Double, Double)] = []
            for g in groups where g.count >= 2 {
                let t = g.map(\.0).sorted()[g.count / 2], b = g.map(\.1).sorted()[g.count / 2]
                if let o = out.last, t < o.1 { continue }
                out.append((t, b))
            }
            return out
        }
        /// dark pixels in a row between two x's
        func count(_ row: Int, _ a: Double, _ b: Double) -> Int {
            let i = max(0, Int((a - x0) * k)), j = min(w, Int((b - x0) * k))
            guard row >= 0, row < h, j > i else { return 0 }
            var n = 0
            for x in i..<j where px[row * stride + x] < 200 { n += 1 }
            return n
        }
        /// the emptiest height between two, nearest their middle. Rows with a little ink count as empty, for a scan's grain; but on a
        /// clean print those are the tails of a line of words (g, j, p, q, y), so a cut that lands in one moves to the nearest row
        /// with no ink at all, out to `room` if the rows between a and b have none.
        func gap(_ a: Double, _ b: Double, _ xa: Double, _ xb: Double, aim: Double = 0.5, room: (Double, Double)? = nil) -> Double {
            let found = loose(a, b, xa, xb, aim: aim)
            let (lo, hi) = room.map { (min($0.0, a), max($0.1, b)) } ?? (a, b)
            guard hi - lo > 2 else { return found }
            let rows = Array(Int(lo * k)...Int(hi * k)), n = rows.map { count($0, xa, xb) }, least = n.min()!
            // a scan: no row is clean
            guard Double(least) <= 0.002 * (xb - xa) * k else { return found }
            let at = rows.firstIndex(of: Int(found * k)) ?? 0
            guard n[at] > least + 1 else { return found }
            // a tail is short: further off, the ink is stems and barlines going through, which a cut may cross
            // and it only thins out: a row with more ink on the way (the edge of a box round a bar number) is a mark it would cut off
            // whole, so that way is shut
            var best: Int? = nil, dir = 0, open = [true, true]
            let most = 2 * n[at] + Int(k)
            for d in 1...Int(3.5 * k) {
                for (w, r) in [(0, at - d), (1, at + d)] where open[w] && r >= 0 && r < rows.count {
                    if n[r] <= least + 1 { best = r; dir = w == 0 ? -1 : 1; break }
                    if n[r] > most { open[w] = false }
                }
                if best != nil || open == [false, false] { break }
            }
            guard let s = best else { return found }
            // just clear of them: halfway into the empty rows, or 1.5 pt
            var e = s
            while e + dir >= 0, e + dir < rows.count, n[e + dir] <= least + 1, abs(e + dir - s) <= Int(3 * k) { e += dir }
            return Double(rows[s] + rows[e]) / 2 / k
        }
        /// the lines of sung words between two heights, top and foot: the ink that the copy without words lacks. Verses set close
        /// together come as one.
        func words(_ bare: Ink, _ a: Double, _ b: Double, _ xa: Double, _ xb: Double) -> [(Double, Double)] {
            guard bare.w == w, bare.h == h, b > a else { return [] }
            let i = max(0, Int((xa - x0) * k)), j = min(w, Int((xb - x0) * k))
            var runs: [(Int, Int)] = []
            for row in max(0, Int(a * k))...min(h - 1, Int(b * k)) {
                var n = 0
                for x in i..<j where px[row * stride + x] < 170 && bare.px[row * bare.stride + x] >= 200 { n += 1 }
                guard n > 2 else { continue }
                if let r = runs.last, Double(row - r.1) <= 1.8 * k { runs[runs.count - 1].1 = row } else { runs.append((row, row)) }
            }
            // lower than letters are high: an extender or a hyphen on its own
            return runs.filter { Double($0.1 - $0.0) > 3 * k }.map { (Double($0.0) / k, Double($0.1 + 1) / k) }
        }
        private func loose(_ a: Double, _ b: Double, _ xa: Double, _ xb: Double, aim: Double) -> Double {
            guard b - a > 2 else { return (a + b) / 2 }
            let rows = Array(Int(a * k)...Int(b * k)), ink = rows.map { dark($0, xa, xb) }
            let least = ink.min()!, mid = Double(rows[0]) + Double(rows.count) * aim
            var bestRow = rows[0], bestScore = -1e9, start = 0
            // runs of rows as empty as any: the longest near the middle, at its centre
            while start < rows.count {
                guard ink[start] <= least + 0.004 else { start += 1; continue }
                var end = start
                while end + 1 < rows.count, ink[end + 1] <= least + 0.004 { end += 1 }
                let c = Double(rows[start] + rows[end]) / 2, score = Double(min(end - start, Int(8 * k))) - 0.6 * abs(c - mid)
                if score > bestScore { bestScore = score; bestRow = Int(c) }
                start = end + 1
            }
            return Double(bestRow) / k
        }
    }

    private func describe(_ m: SongMap, _ voices: [Voice], _ lights: [Light]) -> Data? {
        guard let doc = docs[""] else { return nil }
        struct Out { var page, sys: Int; var x0, x1: Double; var staves: [(Double, Double)]; var cuts: [Double]; var singers: [[Int]] }
        var out: [Out] = []
        for (pg, systems) in Dictionary(grouping: m.systems, by: \.page).sorted(by: { $0.key < $1.key }) {
            guard let p = doc.page(at: pg), let ink = Ink(p) else { continue }
            let bare = docs["w"]?.page(at: pg).flatMap { Ink($0) }
            let order = systems.sorted { $0.top < $1.top }
            let height = Double(p.bounds(for: .mediaBox).height)
            var found: [(Sys, Double, Double, [(Double, Double)])] = []
            for s in order {
                let bars = m.bars.filter { $0.page == pg && $0.sys == s.sys }
                guard let xa = bars.map(\.xa).min(), let xb = bars.map(\.xb).max() else { continue }
                found.append((s, xa, xb, ink.staves(max(0, s.top - 6), min(height - 1, s.bottom + 6), xa, xb)))
            }
            // each head with the system whose staves it's nearest: the ledger lines of two systems can reach into one another
            var heads = [[(v: Int, y: Double)]](repeating: [], count: found.count)
            for l in lights where l.page == pg && !found.isEmpty {
                func away(_ f: (Sys, Double, Double, [(Double, Double)])) -> Double {
                    let a = f.3.first?.0 ?? f.0.top, b = f.3.last?.1 ?? f.0.bottom
                    return max(a - l.y, l.y - b, 0)
                }
                heads[found.indices.min { away(found[$0]) < away(found[$1]) }!].append((l.voice, l.y))
            }
            for (i, f) in found.enumerated() {
                let (s, xa, xb, staves) = f
                // room above for bar numbers and marks, and below for words, up to halfway to the neighbour
                let above = i > 0 ? (found[i - 1].3.last?.1 ?? found[i - 1].0.bottom) : 0, below = i + 1 < found.count ? (found[i + 1].3.first?.0 ?? found[i + 1].0.top) : height
                let t0 = staves.first?.0 ?? s.top, b0 = staves.last?.1 ?? s.bottom
                let top = ink.gap(max(above + 2, t0 - 48), t0 - 6, xa, xb, aim: i > 0 ? 0.4 : 0.2), end = ink.gap(b0 + 6, min(below - 2, b0 + 48), xa, xb, aim: 0.6)
                let use = staves.isEmpty ? [(s.top, s.bottom)] : staves
                // who sings on which staff, and how far their notes reach above and below it: a cut goes past the ledger lines
                var singers = [[Int]](repeating: [], count: use.count), reach = use
                for v in voices.indices {
                    let ys = heads[i].filter { $0.v == v }.map(\.y).sorted()
                    guard !ys.isEmpty else { continue }
                    let y = ys[ys.count / 2]
                    let k = use.indices.min { a, b in abs((use[a].0 + use[a].1) / 2 - y) < abs((use[b].0 + use[b].1) / 2 - y) }!
                    singers[k].append(v)
                    for y in ys {
                        // on the lines of another staff: the part goes there for a while (splitting off onto a staff of its own)
                        if let j = use.indices.first(where: { $0 != k && y > use[$0].0 - 3 && y < use[$0].1 + 3 }) { if !singers[j].contains(v) { singers[j].append(v) } }
                        // past the far side of another staff: on that one's ledger lines, or on the next one's
                        else if use.indices.contains(where: { ($0 > k && y > use[$0].1) || ($0 < k && y < use[$0].0) }) {
                            let j = use.indices.min { a, b in max(use[a].0 - y, y - use[a].1) < max(use[b].0 - y, y - use[b].1) }!
                            if !singers[j].contains(v) { singers[j].append(v) }
                            reach[j] = (min(reach[j].0, y - 5), max(reach[j].1, y + 5))
                        }
                        else { reach[k] = (min(reach[k].0, y - 5), max(reach[k].1, y + 5)) }
                    }
                }
                var cuts = [min(top, reach[0].0)]
                for j in use.indices.dropFirst() {
                    let a = max(use[j - 1].1 + 3, reach[j - 1].1), b = min(use[j].0 - 3, reach[j].0)
                    // past the words' tails if need be, up to the staff lines when no note stands above them
                    let lo = max(use[j - 1].1 + 0.5, reach[j - 1].1), hi = min(use[j].0 - 0.5, reach[j].0)
                    let cut = ink.gap(min(a, b), max(a, b), xa, xb, aim: 0.62, room: (min(lo, min(a, b)), max(hi, max(a, b))))
                    // The first line of words between two staves is the upper one's, sung to the notes over it: not above that, nor
                    // through any line. Just under it, as a dynamic there is the lower staff's; so too where the cut would slice a mark
                    // and that row is cleaner. With no room between words and the notes below, the words stay whole.
                    let lines: [(Double, Double)] = bare.map { ink.words($0, use[j - 1].1 + 0.5, use[j].0 - 0.5, xa, xb) } ?? []
                    var under: Double? = nil, near = lines.first.map { $0.1 }
                    for (q, l) in lines.enumerated() where cut < l.1 + 0.4 && (q == 0 || cut > l.0) { under = l.1 }
                    for l in lines where l.1 <= cut { near = l.1 }
                    func inked(_ y: Double) -> Int { ink.count(Int(y * ink.k), xa, xb) }
                    if under == nil, let n = near, inked(n + 0.4) < inked(cut) { under = n }
                    cuts.append(under.map { max(a, $0 + 0.4) } ?? cut)
                }
                cuts.append(max(end, reach[use.count - 1].1))
                out.append(Out(page: pg, sys: s.sys, x0: xa, x1: xb, staves: use, cuts: cuts, singers: singers))
            }
        }
        // a part with nothing to sing in a system: the staff it has in the other systems with as many staves
        for i in out.indices {
            let seen = Set(out[i].singers.flatMap { $0 })
            for v in voices.indices where !seen.contains(v) {
                var votes: [Int: Int] = [:]
                for o in out where o.staves.count == out[i].staves.count { if let k = o.singers.firstIndex(where: { $0.contains(v) }) { votes[k, default: 0] += 1 } }
                if let k = votes.max(by: { $0.value < $1.value })?.key { out[i].singers[k].append(v) }
            }
        }
        var passes: [Int: Int] = [:]
        let bars: [[String: Any]] = m.bars.map { b in
            let pass = passes[b.num, default: 0]; passes[b.num] = pass + 1
            return ["n": b.num, "p": b.page, "s": b.sys, "xa": b.xa, "xb": b.xb, "x": b.beat_x, "t": b.beat_t, "e": b.end_t, "l": b.letter ?? NSNull(), "pass": pass]
        }
        let pages: [[Double]] = (0..<doc.pageCount).map { i in let b = doc.page(at: i)!.bounds(for: .mediaBox); return [Double(b.width), Double(b.height), Double(b.minX)] }
        let o: [String: Any] = [
            "id": id, "pages": pages, "dark": dark, "wordless": wordless, "hide": m.hide ?? [],
            "voices": zip(voices, Lights.colours(voices.count)).map { ["name": $0.name, "colour": "#" + $1] },
            "systems": out.map { ["p": $0.page, "s": $0.sys, "x0": $0.x0, "x1": $0.x1, "cuts": $0.cuts, "staves": $0.staves.map { [$0.0, $0.1] }, "singers": $0.singers] as [String: Any] },
            "bars": bars,
            // voice, page, x, y, on, off
            "lights": lights.map { [Double($0.voice), Double($0.page), $0.x, $0.y, ($0.on * 1000).rounded() / 1000, ($0.off * 1000).rounded() / 1000] },
        ]
        return try? JSONSerialization.data(withJSONObject: o, options: [.sortedKeys])
    }
}
