// The microphone for serve.py, as a small app of its own: macOS only lets an app that says why ask for the microphone.
//   mic STEM SERVER_PID [fake|status|sing] [WAV] [DEVICE_UID]
// Writes STEM.pcm (16-bit mono) and STEM.info {"rate","device"} or {"error"}; ends when STEM.stop appears, the server is gone, or after
// 45 minutes; then writes STEM.done. fake: a test tone, the microphone untouched.
// sing: plays WAV while recording, both in one audio engine, and ends when it is over. STEM.info then also has "start" (Unix time at which
// WAV's first sample leaves the output) and "skew" (seconds from the first recorded sample to that moment, the device's own latencies
// taken off). Gaps in the input are filled with silence, so the recording never slides. DEVICE_UID: both ways through that device (tests);
// with it every input channel is also kept, interleaved, in STEM.all.
import AVFoundation
import CoreAudio
let a = CommandLine.arguments, stem = a.count > 1 ? a[1] : "", pid = Int32(a.count > 2 ? a[2] : "0") ?? 0, mode = a.count > 3 ? a[3] : "", wav = a.count > 4 ? a[4] : "", uid = a.count > 5 ? a[5] : ""
func put(_ d: [String: Any], _ ext: String) { try? JSONSerialization.data(withJSONObject: d).write(to: URL(fileURLWithPath: stem + ext), options: .atomic) }
func end() -> Never { put([:], ".done"); exit(0) }
if mode == "status" { put(["status": AVCaptureDevice.authorizationStatus(for: .audio).rawValue, "device": AVCaptureDevice.default(for: .audio)?.localizedName ?? ""], ".info"); end() }
FileManager.default.createFile(atPath: stem + ".pcm", contents: nil)
guard let file = FileHandle(forWritingAtPath: stem + ".pcm") else { exit(1) }
let q = DispatchQueue(label: "write"), engine = AVAudioEngine(), player = AVAudioPlayerNode()
var all: FileHandle? = nil, over = Double.infinity
func write(_ s: [Int16], _ to: FileHandle? = nil) { q.async { s.withUnsafeBytes { (to ?? file).write(Data($0)) } } }
func unix(_ host: UInt64) -> Double { Date().timeIntervalSince1970 + (AVAudioTime.seconds(forHostTime: host) - AVAudioTime.seconds(forHostTime: mach_absolute_time())) }

func number(_ id: AudioObjectID, _ sel: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal) -> UInt32 {
    var ad = AudioObjectPropertyAddress(mSelector: sel, mScope: scope, mElement: 0), v: UInt32 = 0, n: UInt32 = 4; AudioObjectGetPropertyData(id, &ad, 0, nil, &n, &v); return v
}
func list(_ id: AudioObjectID, _ sel: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal) -> [AudioObjectID] {
    var ad = AudioObjectPropertyAddress(mSelector: sel, mScope: scope, mElement: 0), n: UInt32 = 0; AudioObjectGetPropertyDataSize(id, &ad, 0, nil, &n)
    var v = [AudioObjectID](repeating: 0, count: Int(n) / 4); AudioObjectGetPropertyData(id, &ad, 0, nil, &n, &v); return v
}
func text(_ id: AudioObjectID, _ sel: AudioObjectPropertySelector) -> String {
    var ad = AudioObjectPropertyAddress(mSelector: sel, mScope: kAudioObjectPropertyScopeGlobal, mElement: 0), v: Unmanaged<CFString>? = nil, n = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    AudioObjectGetPropertyData(id, &ad, 0, nil, &n, &v); return (v?.takeRetainedValue() as String?) ?? ""
}
let system = AudioObjectID(kAudioObjectSystemObject)
let forced = uid.isEmpty ? nil : list(system, kAudioHardwarePropertyDevices).first { text($0, kAudioDevicePropertyDeviceUID) == uid }
let inDev = forced ?? number(system, kAudioHardwarePropertyDefaultInputDevice), outDev = forced ?? number(system, kAudioHardwarePropertyDefaultOutputDevice)
func late(_ d: AudioObjectID, _ scope: AudioObjectPropertyScope) -> Double {      // the device's and its stream's own latency: what the engine's times leave out
    let s = list(d, kAudioDevicePropertyStreams, scope).first.map { number($0, kAudioStreamPropertyLatency) } ?? 0; var r = 48000.0, n = UInt32(8)
    var ad = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyNominalSampleRate, mScope: kAudioObjectPropertyScopeGlobal, mElement: 0); AudioObjectGetPropertyData(d, &ad, 0, nil, &n, &r)
    return Double(number(d, kAudioDevicePropertyLatency, scope) + s) / r
}

var next: AVAudioFramePosition? = nil, firstHost: UInt64 = 0, rate = 48000.0
func begin() {
    if mode == "fake" {
        put(["rate": 48000, "device": "test tone"], ".info"); var n = 0
        Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in write((0..<2400).map { Int16(9000 * sin(Double(n + $0) * 2 * .pi * 294 / 48000)) }); n += 2400 }; return
    }
    if var d = forced {
        for u in [engine.outputNode.audioUnit, engine.inputNode.audioUnit] { if let u = u { AudioUnitSetProperty(u, kAudioOutputUnitProperty_CurrentDevice, kAudioUnitScope_Global, 0, &d, 4) } }
        FileManager.default.createFile(atPath: stem + ".all", contents: nil); all = FileHandle(forWritingAtPath: stem + ".all")
    }
    var backing: AVAudioFile? = nil
    if mode == "sing" {
        guard let f = try? AVAudioFile(forReading: URL(fileURLWithPath: wav)) else { put(["error": "The version could not be opened to play."], ".info"); end() }
        backing = f; engine.attach(player); engine.connect(player, to: engine.mainMixerNode, format: f.processingFormat)
    }
    listen(backing)
    NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: .main) { _ in
        if told || (backing == nil && next != nil) || again > 4 { q.sync {}; put([:], ".cut"); end() }      // unplugged or changed: keep what there is
        again += 1; engine.stop(); engine.inputNode.removeTap(onBus: 0); listen(backing)                     // the device settling before anything has begun: start over
    }
}
var told = false, again = 0
func listen(_ backing: AVAudioFile?) {
    let node = engine.inputNode, f = node.outputFormat(forBus: 0); rate = f.sampleRate
    guard f.sampleRate > 0, f.channelCount > 0 else { put(["error": "No microphone was found."], ".info"); end() }
    let name = text(inDev, kAudioObjectPropertyName)
    node.installTap(onBus: 0, bufferSize: 2400, format: f) { b, when in
        guard let c = b.floatChannelData else { return }
        let ch = Int(f.channelCount), use = min(2, ch), gain: Float = ch == 2 ? 0.5 : 1      // an interface: its first two inputs added; a stereo microphone: the average
        if let n = next, when.isSampleTimeValid, when.sampleTime > n, when.sampleTime - n < 48000 * 10 { write([Int16](repeating: 0, count: Int(when.sampleTime - n))) }
        if when.isSampleTimeValid { next = when.sampleTime + AVAudioFramePosition(b.frameLength) }
        write((0..<Int(b.frameLength)).map { i in var v: Float = 0; for k in 0..<use { v += c[k][i * b.stride] }; return Int16(max(-1, min(1, v * gain)) * 32767) })
        if let h = all { write((0..<Int(b.frameLength) * ch).map { Int16(max(-1, min(1, c[$0 % ch][$0 / ch * b.stride])) * 32767) }, h) }
        if let back = backing, !told, when.isHostTimeValid {                                 // the microphone is running: now set the version going, both on this clock
            told = true; let mic = when.hostTime
            DispatchQueue.main.async {
                let at = mach_absolute_time() + AVAudioTime.hostTime(forSeconds: 0.35); player.scheduleFile(back, at: nil, completionHandler: nil); player.play(at: AVAudioTime(hostTime: at))
                let out = late(outDev, kAudioObjectPropertyScopeOutput), inn = late(inDev, kAudioObjectPropertyScopeInput), secs = Double(back.length) / back.processingFormat.sampleRate
                let start = unix(at) + out; over = start + secs + 0.3
                put(["rate": rate, "device": name, "output": text(outDev, kAudioObjectPropertyName), "start": start, "seconds": secs,
                     "skew": AVAudioTime.seconds(forHostTime: at) + out - (AVAudioTime.seconds(forHostTime: mic) - inn), "latency": [out, inn]], ".info")
            }
        }
    }
    do { try engine.start(); if backing == nil { put(["rate": rate, "device": name.isEmpty ? "the microphone" : name], ".info") } }
    catch { put(["error": "The microphone did not start: \(error.localizedDescription)"], ".info"); end() }
}
let began = Date()
Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in
    if FileManager.default.fileExists(atPath: stem + ".stop") || kill(pid, 0) != 0 || Date().timeIntervalSince(began) > 45 * 60 || Date().timeIntervalSince1970 > over { player.stop(); engine.stop(); q.sync {}; end() }
}
if mode == "fake" { begin() } else {
    AVCaptureDevice.requestAccess(for: .audio) { ok in DispatchQueue.main.async {
        if ok { begin() } else { put(["error": "The Mac is not allowing the microphone. Turn on “Arranging Mic” in System Settings, Privacy & Security, Microphone, then try again."], ".info"); end() } } }
}
RunLoop.main.run()
