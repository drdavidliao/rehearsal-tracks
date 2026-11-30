// The fix list's logic as the menu drives it (Sources/RehearsalPlayer/Fixes.swift), on the first two-head tie with head
// times in a song's map and its first untied note. Build and run (from player/):
//   swiftc -O -o /tmp/fixtest Sources/RehearsalPlayer/Model.swift Sources/RehearsalPlayer/Fixes.swift fixtest/main.swift && /tmp/fixtest "SONG/player map.json"
import Foundation

var failed = 0
func check(_ what: String, _ ok: Bool, _ got: Any = "") {
    print(ok ? "pass" : "FAIL", what, ok ? "" : "— got \(got)")
    if !ok { failed += 1 }
}
func show(_ f: [NoteFix]) -> String { f.sorted { $0.id < $1.id }.map { "\($0.id) \($0.start)-\($0.end) \($0.mute ? "m" : String($0.semitones))" }.joined(separator: ", ") }
func close(_ a: Double, _ b: Double) -> Bool { abs(a - b) < 1e-9 }

let map = try JSONDecoder().decode(SongMap.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
let notes = map.notes!
let n = notes.first { $0.splits && $0.heads.count == 2 && $0.end - $0.start > 0.5 }!
let (A, J, E) = (n.start, n.heads[1].t!, n.end)
let id = n.id
print("tie", id, A, J, E)
let plain = notes.first { $0.heads.count == 1 }!
let up: (inout NoteFix) -> Void = { $0.mute = false; $0.semitones += 1 }
let mute: (inout NoteFix) -> Void = { $0.mute.toggle(); if $0.mute { $0.semitones = 0 } }

check("the tie splits", n.splits, n.heads)
check("spans meet at the join", n.span(0) == (A, J) && n.span(1) == (J, E), (n.span(0), n.span(1)))

var f: [NoteFix] = []
Fixes.change(&f, n, head: 1, up)
check("up on head 2: one fix on head 2's span", show(f) == "\(id)~2 \(J)-\(E) 1", show(f))
check("its ring is on head 2 only", Fixes.ringed(f[0], notes).map(\.x) == [n.heads[1].x])
Fixes.change(&f, n, head: nil, up)
check("then up on the whole tie: one whole fix, head 2's gone", show(f) == "\(id) \(A)-\(E) 1", show(f))
check("its ring is on both heads", Fixes.ringed(f[0], notes).count == 2)
Fixes.change(&f, n, head: 1, mute)
check("mute head 2 of a whole +1: head 1 keeps +1, head 2 muted", show(f) == "\(id)~1 \(A)-\(J) 1, \(id)~2 \(J)-\(E) m", show(f))
Fixes.nudge(&f, n, head: 1, start: true, by: -0.02)
let j1 = f.first { $0.id == id + "~1" }!, j2 = f.first { $0.id == id + "~2" }!
check("head 2 start 20 ms earlier moves the join for both", close(j1.end, J - 0.02) && close(j2.start, J - 0.02), show(f))
Fixes.nudge(&f, n, head: 0, start: false, by: 0.02)
check("head 1 end 20 ms later moves it back for both", close(f.first { $0.id == id + "~1" }!.end, J) && close(f.first { $0.id == id + "~2" }!.start, J), show(f))
for _ in 0..<100 { Fixes.nudge(&f, n, head: 1, start: true, by: 0.02) }
let k2 = f.first { $0.id == id + "~2" }!
check("the join stops 40 ms before head 2's end", close(k2.start, k2.end - 0.04) && close(f.first { $0.id == id + "~1" }!.end, k2.start), show(f))
for _ in 0..<200 { Fixes.nudge(&f, n, head: 1, start: true, by: -0.02) }
check("and 40 ms after head 1's start", close(f.first { $0.id == id + "~2" }!.start, A + 0.04), show(f))
Fixes.change(&f, n, head: 1, mute)
check("unmute head 2: only head 1's fix is left", show(f).hasPrefix(id + "~1 ") && f.count == 1, show(f))
Fixes.clearTie(&f, n)
check("remove fixes on the whole tie", f.isEmpty, show(f))

// a whole fix nudged before the split keeps its nudged ends
f = [NoteFix(id: id, part: n.part, start: A - 0.04, end: E + 0.04, mute: false, semitones: -1)]
Fixes.change(&f, n, head: 0, up)
check("splitting a nudged whole fix keeps its ends; head 1 -1+1 = no fix", show(f) == "\(id)~2 \(J)-\(E + 0.04) -1", show(f))

// an untied note works as before
f = []
Fixes.change(&f, plain, head: nil, up)
check("untied note: a fix with the note's own id", show(f) == "\(plain.id) \(plain.start)-\(plain.end) 1", show(f))
Fixes.change(&f, plain, head: 0, up)
check("a head index on an untied note is the whole note", show(f) == "\(plain.id) \(plain.start)-\(plain.end) 2", show(f))
Fixes.nudge(&f, plain, head: nil, start: true, by: -0.02)
check("nudging it as before", close(f[0].start, plain.start - 0.02), show(f))

// a tie without head times (a map not yet given them) is one note
let old = try JSONDecoder().decode(Note.self, from: #"{"id":"X1.0","part":"S","bar":1,"beat":1,"midi":60,"word":"","start":1,"end":3,"heads":[{"page":0,"x":1,"y":1},{"page":0,"x":9,"y":1}]}"#.data(using: .utf8)!)
check("a tie without times doesn't split", !old.splits)
f = []
Fixes.change(&f, old, head: 1, up)
check("so a head's change is the whole note's", show(f) == "X1.0 1.0-3.0 1", show(f))

// the fixes file
f = []
Fixes.change(&f, n, head: 1, up)
let back = try JSONDecoder().decode([NoteFix].self, from: JSONEncoder().encode(f))
check("a head's fix survives the fixes file", show(back) == show(f), show(back))
check("an old fixes file still reads", (try? JSONDecoder().decode([NoteFix].self, from: #"[{"end":2.7,"id":"S9.3","mute":false,"part":"S","semitones":1,"start":2.5}]"#.data(using: .utf8)!))?.count == 1)
check("target of a head's id", Fixes.target("T1 57.0~2") == ("T1 57.0", 1) && Fixes.target("S9.3") == ("S9.3", nil))

// the menu's "This note" line
print("head 2 is at:", Fixes.whereSung(J, map.bars) ?? "nil")
let b = map.bars.first { $0.beat_t.count > 1 }!
let mid = b.beat_t[0] + 0.5 * (b.beat_t[1] - b.beat_t[0])
check("whereSung between beats", Fixes.whereSung(mid, map.bars) == "bar \(b.num), between beats 1 and 2", Fixes.whereSung(mid, map.bars) ?? "nil")
print(failed == 0 ? "all passed" : "\(failed) FAILED")
exit(failed == 0 ? 0 : 1)
