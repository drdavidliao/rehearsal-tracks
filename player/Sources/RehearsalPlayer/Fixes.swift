// Note fixes as a list: what each menu item does to it, apart from the app so it can be tested (fixtest/main.swift)
import Foundation

enum Fixes {
    /// changes the fix of a note, or of one head of a tie (`head`, from 0). A change to the whole tie replaces its heads'
    /// fixes; a change to one head of a tie fixed whole first gives each head the whole fix, then changes that one.
    static func change(_ fixes: inout [NoteFix], _ n: Note, head: Int? = nil, _ edit: (inout NoteFix) -> Void) {
        if let k = head, n.splits {
            if let whole = fixes.first(where: { $0.id == n.id }) {
                fixes.removeAll { $0.id == n.id }
                for j in n.heads.indices {
                    let (a, b) = n.span(j)
                    fixes.append(NoteFix(id: n.headID(j), part: n.part, start: j == 0 ? whole.start : a,
                                         end: j == n.heads.count - 1 ? whole.end : b, mute: whole.mute, semitones: whole.semitones))
                }
            }
            let id = n.headID(k), (a, b) = n.span(k)
            var f = fixes.first(where: { $0.id == id }) ?? NoteFix(id: id, part: n.part, start: a, end: b, mute: false, semitones: 0)
            edit(&f)
            fixes.removeAll { $0.id == id }
            if f.mute || f.semitones != 0 { fixes.append(f) }
        } else {
            var f = fixes.first(where: { $0.id == n.id }) ?? NoteFix(id: n.id, part: n.part, start: n.start, end: n.end, mute: false, semitones: 0)
            edit(&f)
            fixes.removeAll { $0.id == n.id || $0.id.hasPrefix(n.id + "~") }
            if f.mute || f.semitones != 0 { fixes.append(f) }
        }
    }

    /// moves a fix's start or end by `by` seconds, keeping it 40 ms long. Where a tie's head before or after has a fix
    /// that meets this one, the join moves for both, so they never overlap or leave a gap.
    static func nudge(_ fixes: inout [NoteFix], _ n: Note, head: Int?, start: Bool, by: Double) {
        let id = head.map { n.headID($0) } ?? n.id
        guard let i = fixes.firstIndex(where: { $0.id == id }) else { return }
        var f = fixes[i]
        let old = start ? f.start : f.end
        let nb = head.flatMap { k -> Int? in
            let other = n.headID(start ? k - 1 : k + 1)
            return fixes.firstIndex { $0.id == other && abs((start ? $0.end : $0.start) - old) < 1e-6 }
        }
        var new = old + by
        if start {
            new = min(new, f.end - 0.04)
            if let j = nb { new = max(new, fixes[j].start + 0.04) }
            f.start = new
        } else {
            new = max(new, f.start + 0.04)
            if let j = nb { new = min(new, fixes[j].end - 0.04) }
            f.end = new
        }
        fixes[i] = f
        if let j = nb { if start { fixes[j].end = new } else { fixes[j].start = new } }
    }

    /// removes a note's fix and its heads' fixes
    static func clearTie(_ fixes: inout [NoteFix], _ n: Note) { fixes.removeAll { $0.id == n.id || $0.id.hasPrefix(n.id + "~") } }

    /// the note a fix is on, and its head (from 0) for a head's fix
    static func target(_ id: String) -> (note: String, head: Int?) {
        let parts = id.split(separator: "~", omittingEmptySubsequences: false)
        if parts.count == 2, let k = Int(parts[1]) { return (String(parts[0]), k - 1) }
        return (id, nil)
    }

    /// the heads a fix rings: its head's, or all the note's
    static func ringed(_ f: NoteFix, _ notes: [Note]) -> [NoteHead] {
        let (nid, head) = target(f.id)
        guard let n = notes.first(where: { $0.id == nid }) else { return [] }
        guard let k = head else { return n.heads }
        return k >= 0 && k < n.heads.count ? [n.heads[k]] : []
    }

    /// "bar 58, beat 1" for a time in the song: the beat when it's on one, else the beats it's between
    static func whereSung(_ t: Double, _ bars: [Bar]) -> String? {
        guard let b = bars.first(where: { $0.beat_t.first! - 0.005 <= t && t < $0.end_t }) else { return nil }
        let k = (b.beat_t.lastIndex { $0 <= t + 0.005 }) ?? 0
        let next = k + 1 < b.beat_t.count ? b.beat_t[k + 1] : b.end_t
        let near = 0.06 * (next - b.beat_t[k])
        if t - b.beat_t[k] < near + 0.005 { return "bar \(b.num), beat \(k + 1)" }
        if next - t < near { return k + 1 < b.beat_t.count ? "bar \(b.num), beat \(k + 2)" : "bar \(b.num + 1), beat 1" }
        return "bar \(b.num), between beats \(k + 1) and \(k + 2)"
    }
}
