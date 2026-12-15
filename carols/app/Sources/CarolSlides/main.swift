// Carol Slides: runs carols/serve.py for a set folder and shows its control page in a window that floats over the call
// app and takes clicks without taking the keyboard from it (DESIGN.md, "The windows"). Page Down and Page Up are hot keys
// from any app. Nothing here knows any carol.
import AppKit
import Carbon.HIToolbox
import WebKit

/// a web view whose clicks don't make its panel the key window, so the call app keeps the keyboard
final class ClickThroughWebView: WKWebView {
    override var needsPanelToBecomeKey: Bool { false }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    // no right-click menu: its Reload, Back and the rest only take the controls away mid-song
    override func menu(for event: NSEvent) -> NSMenu? { nil }
    override func willOpenMenu(_ menu: NSMenu, with event: NSEvent) { menu.removeAllItems() }
    override func rightMouseDown(with event: NSEvent) {}
}

final class Panel: NSPanel {
    override var canBecomeKey: Bool { true }
}

final class App: NSObject, NSApplicationDelegate, NSWindowDelegate, WKScriptMessageHandler, WKNavigationDelegate {
    var panel: Panel!
    var web: ClickThroughWebView!
    var server: Process?
    var hotKeys: [EventHotKeyRef?] = []
    let defaults = UserDefaults.standard

    var carolsDir: String {
        Bundle.main.object(forInfoDictionaryKey: "CarolsDir") as? String ?? FileManager.default.currentDirectoryPath
    }
    var python: String { Bundle.main.object(forInfoDictionaryKey: "Python") as? String ?? "/usr/bin/python3" }

    func applicationDidFinishLaunching(_ n: Notification) {
        makeMenu()
        let cfg = WKWebViewConfiguration()
        cfg.userContentController.add(self, name: "app")
        web = ClickThroughWebView(frame: NSRect(x: 0, y: 0, width: 480, height: 760), configuration: cfg)
        web.navigationDelegate = self
        web.allowsBackForwardNavigationGestures = false
        web.allowsMagnification = false
        panel = Panel(contentRect: NSRect(x: 60, y: 120, width: 480, height: 760),
                      styleMask: [.titled, .closable, .resizable, .nonactivatingPanel, .utilityWindow],
                      backing: .buffered, defer: false)
        panel.title = "Carol Slides"
        panel.level = .floating
        panel.becomesKeyOnlyIfNeeded = true
        panel.hidesOnDeactivate = false
        panel.isFloatingPanel = true
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        panel.contentView = web
        panel.delegate = self
        panel.setFrameAutosaveName("CarolSlidesPanel")
        panel.orderFrontRegardless()
        registerHotKeys()
        if let set = defaults.string(forKey: "setFolder"), FileManager.default.fileExists(atPath: set) { open(set) }
        else { chooseSet(nil) }
    }

    func makeMenu() {
        let main = NSMenu(), appItem = NSMenuItem(), fileItem = NSMenuItem()
        main.addItem(appItem); main.addItem(fileItem)
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Quit Carol Slides", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appItem.submenu = appMenu
        let file = NSMenu(title: "File")
        file.addItem(withTitle: "Open Set Folder…", action: #selector(chooseSet(_:)), keyEquivalent: "o")
        fileItem.submenu = file
        NSApp.mainMenu = main
    }

    @objc func chooseSet(_ sender: Any?) {
        let p = NSOpenPanel()
        p.canChooseDirectories = true; p.canChooseFiles = false
        p.message = "Choose a set folder: the one with set.txt in it"
        NSApp.activate(ignoringOtherApps: true)
        if p.runModal() == .OK, let url = p.url {
            defaults.set(url.path, forKey: "setFolder")
            open(url.path)
        }
    }

    /// starts the server for the set and loads its control page once it says where it is
    func open(_ set: String) {
        server?.terminate()
        let proc = Process(), out = Pipe()
        proc.executableURL = URL(fileURLWithPath: python)
        proc.arguments = [carolsDir + "/serve.py", set]
        proc.standardOutput = out
        proc.standardError = FileHandle.standardError
        var buffer = ""
        out.fileHandleForReading.readabilityHandler = { [weak self] h in
            guard let s = String(data: h.availableData, encoding: .utf8), !s.isEmpty else { return }
            buffer += s
            if buffer.contains("still trying"), !buffer.contains("http://") {
                DispatchQueue.main.async {
                    self?.web.loadHTMLString("<body style='font:14px -apple-system;padding:20px;background:#15171c;color:#e8e8ea'>Ports 41937, 52613 and 36281 are all in use by other programs. Still trying every second: close one and the controls appear here.</body>", baseURL: nil)
                }
            }
            if let r = buffer.range(of: #"http://localhost:\d+/"#, options: .regularExpression) {
                let url = String(buffer[r]) + "control"
                h.readabilityHandler = nil
                DispatchQueue.main.async { self?.web.load(URLRequest(url: URL(string: url)!)) }
            }
        }
        do { try proc.run() } catch {
            web.loadHTMLString("<body style='font:14px -apple-system;padding:20px'>Couldn't start the server: \(error.localizedDescription)</body>", baseURL: nil)
            return
        }
        server = proc
        panel.title = "Carol Slides · " + (set as NSString).lastPathComponent
    }

    /// if the page's process dies, the controls come straight back, where the state left them
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }
    /// the page never goes anywhere but the control page: no link or back step takes it elsewhere
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let u = a.request.url
        let ok = a.targetFrame?.isMainFrame == false || u?.host == "localhost" || u?.host == "127.0.0.1" || u?.scheme == "about"
        decisionHandler(ok && a.navigationType != .backForward ? .allow : .cancel)
    }

    func applicationWillTerminate(_ n: Notification) { server?.terminate() }
    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }

    // the page asks for the keyboard (the Find box); the window says when it has it
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        if (m.body as? String) == "wantKeys" { panel.makeKey() }
    }
    func windowDidBecomeKey(_ n: Notification) { web.evaluateJavaScript("window.keyed && keyed(true)") }
    func windowDidResignKey(_ n: Notification) { web.evaluateJavaScript("window.keyed && keyed(false)") }
    func windowWillClose(_ n: Notification) { NSApp.terminate(nil) }

    // Page Down and Page Up from any app: registered hot keys, which need no Accessibility permission
    func registerHotKeys() {
        var spec = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        let me = Unmanaged.passUnretained(self).toOpaque()
        InstallEventHandler(GetApplicationEventTarget(), { _, ev, ctx in
            var id = EventHotKeyID()
            GetEventParameter(ev, EventParamName(kEventParamDirectObject), EventParamType(typeEventHotKeyID), nil,
                              MemoryLayout<EventHotKeyID>.size, nil, &id)
            let app = Unmanaged<App>.fromOpaque(ctx!).takeUnretainedValue()
            app.web.evaluateJavaScript(id.id == 1 ? "press('next')" : "press('back')")
            return noErr
        }, 1, &spec, me, nil)
        var ok = true
        for (i, code) in [(UInt32(1), UInt32(kVK_PageDown)), (UInt32(2), UInt32(kVK_PageUp))] {
            var ref: EventHotKeyRef?
            let st = RegisterEventHotKey(code, 0, EventHotKeyID(signature: OSType(0x4352_4C53), id: i), GetApplicationEventTarget(), 0, &ref)
            if st != noErr { ok = false }
            hotKeys.append(ref)
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in
            self?.web.evaluateJavaScript("window.hotkeys && hotkeys(\(ok))")
        }
    }
}

let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
