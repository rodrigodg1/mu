import AppKit
import Foundation

@main
final class PlayerApp: NSObject, NSApplicationDelegate {
    private var window: NSWindow!
    private let serverField = NSTextField(string: "")
    private let status = NSTextField(wrappingLabelWithString: "Entre com a conta de jogo criada pelo administrador.")
    private let gold = NSColor(calibratedRed: 0.84, green: 0.67, blue: 0.38, alpha: 1)

    static func main() {
        let app = NSApplication.shared
        let delegate = PlayerApp()
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let root = NSMenuItem()
        let submenu = NSMenu()
        submenu.addItem(withTitle: "Encerrar MU Player", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        root.submenu = submenu
        menu.addItem(root)
        NSApplication.shared.mainMenu = menu
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 580, height: 380),
                          styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
        window.title = "MU Player · Rede local"
        window.backgroundColor = NSColor(calibratedWhite: 0.06, alpha: 1)
        window.appearance = NSAppearance(named: .darkAqua)
        let stack = NSStackView()
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 18
        stack.translatesAutoresizingMaskIntoConstraints = false
        window.contentView!.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: window.contentView!.leadingAnchor, constant: 35),
            stack.trailingAnchor.constraint(equalTo: window.contentView!.trailingAnchor, constant: -35),
            stack.topAnchor.constraint(equalTo: window.contentView!.topAnchor, constant: 30)])
        let eyebrow = NSTextField(labelWithString: "MU  /  SEASON 6")
        eyebrow.textColor = gold
        eyebrow.font = .systemFont(ofSize: 11, weight: .semibold)
        let title = NSTextField(labelWithString: "Seu grupo. Uma aventura.")
        title.font = .systemFont(ofSize: 30, weight: .medium)
        stack.addArrangedSubview(eyebrow)
        stack.addArrangedSubview(title)
        stack.addArrangedSubview(NSTextField(labelWithString: "Endereço do servidor na rede local"))
        serverField.placeholderString = "IP ou nome do Mac servidor"
        serverField.font = .systemFont(ofSize: 16)
        serverField.stringValue = UserDefaults.standard.string(forKey: "serverHost") ?? ""
        let args = ProcessInfo.processInfo.arguments
        if let index = args.firstIndex(of: "--server"), args.count > index + 1 {
            serverField.stringValue = args[index + 1]
        }
        stack.addArrangedSubview(serverField)
        serverField.widthAnchor.constraint(equalTo: stack.widthAnchor).isActive = true
        let button = NSButton(title: "Jogar", target: self, action: #selector(play))
        button.bezelStyle = .rounded
        button.controlSize = .large
        button.keyEquivalent = "\r"
        stack.addArrangedSubview(button)
        status.font = .systemFont(ofSize: 12)
        status.textColor = .secondaryLabelColor
        stack.addArrangedSubview(status)
        status.widthAnchor.constraint(equalTo: stack.widthAnchor).isActive = true
        let footer = NSTextField(wrappingLabelWithString: "O servidor deve estar ligado na mesma rede. Para trocar o endereço, feche o jogo antes de abrir outra sessão.")
        footer.font = .systemFont(ofSize: 11)
        footer.textColor = .secondaryLabelColor
        stack.addArrangedSubview(footer)
        footer.widthAnchor.constraint(equalTo: stack.widthAnchor).isActive = true
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApplication.shared.activate(ignoringOtherApps: true)
    }

    @objc private func play() {
        let host = serverField.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !host.isEmpty, host.count <= 253,
              host.range(of: "^[A-Za-z0-9][A-Za-z0-9.-]*[A-Za-z0-9]$", options: .regularExpression) != nil else {
            status.stringValue = "Informe o IP ou nome do servidor, sem http:// ou número de porta."
            return
        }
        let game = Bundle.main.bundleURL.appendingPathComponent("Contents/Resources/Runtime/Main.app")
        guard FileManager.default.fileExists(atPath: game.path) else {
            status.stringValue = "O cliente está incompleto. Execute o instalador novamente."
            return
        }
        let manifest = Bundle.main.bundleURL.appendingPathComponent("Contents/Resources/client-build.json")
        if let data = try? Data(contentsOf: manifest),
           let build = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let minimum = build["minimum_macos_major"] as? Int,
           ProcessInfo.processInfo.operatingSystemVersion.majorVersion < minimum {
            status.stringValue = "Este pacote requer macOS \(minimum) ou mais recente. Use um pacote compatível com seu Mac."
            return
        }
        UserDefaults.standard.set(host, forKey: "serverHost")
        let configuration = NSWorkspace.OpenConfiguration()
        configuration.createsNewApplicationInstance = true
        configuration.arguments = ["connect", "/u" + host, "/p44406"]
        NSWorkspace.shared.openApplication(at: game, configuration: configuration) { [weak self] _, error in
            DispatchQueue.main.async {
                self?.status.stringValue = error.map { "Não foi possível abrir o jogo: " + $0.localizedDescription }
                    ?? "Jogo aberto. Selecione Valhalla / Server 0 e entre com sua conta."
            }
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
