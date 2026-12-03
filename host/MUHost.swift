import SwiftUI
import Combine
import AppKit
import WebKit

private let gold = Color(red: 0.84, green: 0.67, blue: 0.38)
private let ink = Color(red: 0.055, green: 0.062, blue: 0.074)

@MainActor
final class LocalWorld: ObservableObject {
    let root = Bundle.main.bundleURL.resolvingSymlinksInPath().deletingLastPathComponent().deletingLastPathComponent()
    @Published var ready = false
    @Published var busy = false
    @Published var message = "Seu mundo está neste Mac."
    @Published var error: String?
    @Published var showAccess = false
    @Published var panelRevision = 0

    var credentials: [String: String] {
        let base = ProcessInfo.processInfo.environment["MU_STATE_HOME"].map { URL(fileURLWithPath: $0) } ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/MU LAN")
        guard let text = try? String(contentsOf: base.appendingPathComponent("server/config.env"), encoding: .utf8) else { return [:] }
        return Dictionary(text.split(separator: "\n").compactMap { line in
            let parts = line.split(separator: "=", maxSplits: 1).map(String.init)
            return parts.count == 2 ? (parts[0], parts[1]) : nil
        }, uniquingKeysWith: { first, _ in first })
    }

    var panelURL: URL { URL(string: "http://127.0.0.1:" + (credentials["ADMIN_PORT"] ?? "8089") + "/")! }

    func refresh() {
        guard !busy else { return }
        Task {
            var request = URLRequest(url: panelURL)
            request.timeoutInterval = 2
            do {
                let (_, response) = try await URLSession.shared.data(for: request)
                ready = (response as? HTTPURLResponse)?.statusCode == 200
            } catch { ready = false }
        }
    }

    func run(_ action: String, then: (() -> Void)? = nil) {
        guard !busy else { return }
        busy = true
        error = nil
        message = action == "backup" ? "Salvando personagens e criando backup…" : action == "stop" ? "Salvando e encerrando o mundo…" : "Preparando seu mundo…"
        let script = root.appendingPathComponent("scripts/control.sh")
        DispatchQueue.global(qos: .userInitiated).async {
            let process = Process()
            let pipe = Pipe()
            process.executableURL = URL(fileURLWithPath: "/bin/bash")
            process.arguments = [script.path, action]
            process.standardOutput = pipe
            process.standardError = pipe
            do {
                try process.run()
                let data = pipe.fileHandleForReading.readDataToEndOfFile()
                process.waitUntilExit()
                let output = String(data: data, encoding: .utf8) ?? ""
                let succeeded = process.terminationStatus == 0
                DispatchQueue.main.async {
                    self.busy = false
                    if succeeded {
                        self.message = action == "backup" ? "Backup salvo na pasta backups." : action == "stop" ? "Mundo encerrado. Progresso salvo." : "Mundo pronto. Boa aventura."
                        if action == "backup" { NSWorkspace.shared.open(FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/MU LAN/server/backups")) }
                        self.refresh()
                        then?()
                    } else {
                        self.message = "Não foi possível concluir a ação."
                        self.error = String(output.suffix(6000))
                    }
                }
            } catch {
                DispatchQueue.main.async {
                    self.busy = false
                    self.error = error.localizedDescription
                }
            }
        }
    }

    func copy(_ value: String) {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(value, forType: .string)
    }
}

struct GoldButton: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 15, weight: .semibold))
            .foregroundStyle(ink)
            .padding(.horizontal, 23).padding(.vertical, 15)
            .background(LinearGradient(colors: [Color(red: 0.92, green: 0.77, blue: 0.48), gold], startPoint: .topLeading, endPoint: .bottomTrailing))
            .clipShape(RoundedRectangle(cornerRadius: 7))
            .opacity(configuration.isPressed ? 0.8 : 1)
    }
}

struct LauncherView: View {
    @EnvironmentObject var world: LocalWorld
    @Environment(\.openWindow) private var openWindow
    private let timer = Timer.publish(every: 8, on: .main, in: .common).autoconnect()

    func openPanel() {
        world.run("start") { openWindow(id: "admin") }
    }

    var body: some View {
        ZStack {
            ink
            LinearGradient(colors: [gold.opacity(0.06), .clear, Color(red: 0.06, green: 0.13, blue: 0.14).opacity(0.45)], startPoint: .topLeading, endPoint: .bottomTrailing)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 13) {
                    Image(systemName: "shield.lefthalf.filled").font(.system(size: 24)).foregroundStyle(gold)
                    Text("MU LAN").font(.system(size: 18, weight: .semibold, design: .serif)).tracking(4)
                    Spacer()
                    Circle().fill(world.ready ? Color.green : Color.gray).frame(width: 7, height: 7)
                    Text(world.busy ? "PREPARANDO" : world.ready ? "MUNDO ATIVO" : "MUNDO DESLIGADO")
                        .font(.system(size: 10, weight: .semibold, design: .monospaced)).tracking(1.5).foregroundStyle(.secondary)
                }.padding(.bottom, 30)
                Rectangle().fill(Color.white.opacity(0.08)).frame(height: 1)

                HStack(alignment: .top, spacing: 36) {
                    VStack(alignment: .leading, spacing: 0) {
                        Text("SEASON 6 · EPISODE 3").font(.system(size: 10, weight: .semibold)).tracking(3).foregroundStyle(gold).padding(.top, 42)
                        Text("Seu mundo.\nSuas regras.").font(.system(size: 56, weight: .regular, design: .serif)).lineSpacing(1).padding(.top, 17)
                        Text("Volte a Lorencia. Explore o continente de MU\ne administre sua própria aventura.")
                            .font(.system(size: 15)).lineSpacing(6).foregroundStyle(Color.white.opacity(0.58)).padding(.top, 18)
                        HStack(spacing: 12) {
                            Button { world.run("play") } label: { Label("Entrar no mundo", systemImage: "play.fill") }.buttonStyle(GoldButton())
                            Button { openPanel() } label: { Label("Painel de administração", systemImage: "slider.horizontal.3") }
                                .buttonStyle(.plain).padding(.horizontal, 15).padding(.vertical, 16)
                                .background(.white.opacity(0.045), in: RoundedRectangle(cornerRadius: 7))
                                .overlay(RoundedRectangle(cornerRadius: 7).stroke(.white.opacity(0.12)))
                        }.padding(.top, 29).disabled(world.busy)
                        HStack(spacing: 7) {
                            if world.busy { ProgressView().controlSize(.mini) }
                            Text(world.message).font(.system(size: 11)).foregroundStyle(.secondary)
                        }.frame(height: 27).padding(.top, 11)
                        HStack(spacing: 22) {
                            Label("App nativo", systemImage: "desktopcomputer")
                            Label("Banco local", systemImage: "externaldrive")
                            Label("Interface clássica", systemImage: "sparkle")
                        }.font(.system(size: 10)).foregroundStyle(gold.opacity(0.85)).padding(.top, 17)
                    }.frame(maxWidth: .infinity, alignment: .leading)

                    VStack(alignment: .leading, spacing: 18) {
                        HStack { Text("O CONTINENTE ESPERA").tracking(2); Spacer(); Image(systemName: "globe.europe.africa") }
                            .font(.system(size: 10, weight: .semibold)).foregroundStyle(gold)
                        Text("Uma jornada clássica").font(.system(size: 25, design: .serif))
                        VStack(spacing: 0) {
                            mapRow("01", "Lorencia", "O início da aventura", "leaf")
                            mapRow("02", "Noria", "A terra dos elfos", "tree")
                            mapRow("03", "Devias", "Além da neve", "snowflake")
                            mapRow("04", "Dungeon · Atlans · Lost Tower", "E os demais mapas da Season 6", "mountain.2")
                        }
                        Text("7 CLASSES").font(.system(size: 9, weight: .semibold)).tracking(2).foregroundStyle(gold)
                        Text("Dark Knight · Dark Wizard · Fairy Elf\nMagic Gladiator · Dark Lord\nSummoner · Rage Fighter")
                            .font(.system(size: 12)).lineSpacing(7).foregroundStyle(.white.opacity(0.6)).fixedSize(horizontal: false, vertical: true)
                    }.padding(25).frame(width: 315)
                        .background(.white.opacity(0.025), in: RoundedRectangle(cornerRadius: 12))
                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(gold.opacity(0.2)))
                        .padding(.top, 35)
                }

                HStack(alignment: .top, spacing: 14) {
                    actionCard("Personagens e itens", "Crie personagens, ajuste níveis e edite inventário e baú.", "person.crop.rectangle") { openPanel() }
                    actionCard("Backup do mundo", "Salve o banco com personagens, itens e configurações.", "externaldrive.badge.timemachine") { world.run("backup") }
                    actionCard("Seu acesso", "Veja a senha do painel e o endereço para os jogadores.", "key") { world.showAccess = true }
                }.padding(.top, 28).disabled(world.busy)
                Spacer(minLength: 20)
                Rectangle().fill(.white.opacity(0.08)).frame(height: 1)
                HStack {
                    Text("Powered by OpenMU + MuMain").font(.system(size: 10)).foregroundStyle(.secondary)
                    Spacer()
                    Button("Abrir pasta") { NSWorkspace.shared.open(world.root) }
                    Button("Logs") { world.run("logs") }.disabled(world.busy)
                    Button("Encerrar mundo") { world.run("stop") }.disabled(world.busy || !world.ready)
                }.buttonStyle(.plain).font(.system(size: 11)).foregroundStyle(.white.opacity(0.6)).padding(.top, 17)
            }.padding(.horizontal, 38).padding(.top, 28).padding(.bottom, 22)
        }
        .foregroundStyle(.white).preferredColorScheme(.dark)
        .frame(minWidth: 1120, minHeight: 810)
        .onAppear { world.refresh() }.onReceive(timer) { _ in world.refresh() }
        .sheet(isPresented: $world.showAccess) { AccessView().environmentObject(world) }
        .alert("A ação não foi concluída", isPresented: Binding(get: { world.error != nil }, set: { if !$0 { world.error = nil } })) {
            Button("OK") { world.error = nil }
        } message: { Text(world.error ?? "") }
    }

    private func mapRow(_ number: String, _ name: String, _ subtitle: String, _ icon: String) -> some View {
        HStack(spacing: 13) {
            Text(number).font(.system(size: 10, design: .monospaced)).foregroundStyle(gold.opacity(0.5))
            VStack(alignment: .leading, spacing: 4) {
                Text(name).font(.system(size: 12, weight: .medium))
                Text(subtitle).font(.system(size: 10)).foregroundStyle(.secondary)
            }
            Spacer()
            Image(systemName: icon).foregroundStyle(gold.opacity(0.7))
        }.padding(.vertical, 11)
    }

    private func actionCard(_ title: String, _ text: String, _ icon: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(alignment: .top, spacing: 12) {
                Image(systemName: icon).font(.system(size: 18)).foregroundStyle(gold).frame(width: 24)
                VStack(alignment: .leading, spacing: 7) {
                    Text(title).font(.system(size: 13, weight: .medium))
                    Text(text).font(.system(size: 11)).foregroundStyle(.secondary).lineSpacing(4).fixedSize(horizontal: false, vertical: true)
                }
                Spacer(minLength: 0)
                Image(systemName: "arrow.up.right").font(.system(size: 9)).foregroundStyle(.secondary)
            }.padding(18).frame(maxWidth: .infinity, minHeight: 96, alignment: .topLeading)
                .background(.white.opacity(0.03), in: RoundedRectangle(cornerRadius: 9))
                .overlay(RoundedRectangle(cornerRadius: 9).stroke(.white.opacity(0.08)))
        }.buttonStyle(.plain)
    }
}

struct AccessView: View {
    @EnvironmentObject var world: LocalWorld
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("Acesso do administrador").font(.system(size: 28, design: .serif))
            Text("Painel: " + world.panelURL.absoluteString).textSelection(.enabled)
            Text("Usuário: admin").textSelection(.enabled)
            HStack {
                Text(world.credentials["ADMIN_PASSWORD"] ?? "Inicialize o servidor primeiro").font(.system(.body, design: .monospaced)).textSelection(.enabled)
                Button("Copiar senha") { world.copy(world.credentials["ADMIN_PASSWORD"] ?? "") }
            }
            Divider()
            Text("Endereço para jogadores: " + (world.credentials["LAN_ADDRESS"] ?? "Não configurado")).textSelection(.enabled)
            Text("Crie uma conta de jogo para cada amigo em Accounts. Compartilhe o endereço do servidor e a conta desse jogador. A senha do painel permite administrar todo o mundo.")
                .font(.system(size: 12)).foregroundStyle(.secondary).lineSpacing(5)
            HStack { Spacer(); Button("Concluído") { dismiss() }.keyboardShortcut(.defaultAction) }
        }.padding(30).frame(width: 540).preferredColorScheme(.dark)
    }
}

struct AdminWebView: NSViewRepresentable {
    let url: URL
    func makeNSView(context: Context) -> WKWebView {
        let web = WKWebView()
        web.load(URLRequest(url: url))
        return web
    }
    func updateNSView(_ view: WKWebView, context: Context) {}
}

struct AdminPane: View {
    @EnvironmentObject var world: LocalWorld
    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 16) {
                Label("Administração do mundo", systemImage: "shield.lefthalf.filled").foregroundStyle(gold)
                Text("Usuário: admin").foregroundStyle(.secondary)
                Spacer()
                Button("Copiar senha") { world.copy(world.credentials["ADMIN_PASSWORD"] ?? "") }
                Button("Recarregar") { world.panelRevision += 1 }
                Button("Abrir no navegador") { NSWorkspace.shared.open(world.panelURL.appendingPathComponent("accounts")) }
            }.font(.system(size: 12)).padding(14).background(ink)
            AdminWebView(url: world.panelURL.appendingPathComponent("accounts")).id(world.panelRevision)
        }.preferredColorScheme(.dark)
    }
}

@main
struct MULocalApp: App {
    @StateObject private var world = LocalWorld()
    var body: some Scene {
        Window("MU Host", id: "launcher") {
            LauncherView().environmentObject(world)
        }.windowResizability(.contentSize).defaultSize(width: 1120, height: 810)
        Window("Painel de administração · MU Host", id: "admin") {
            AdminPane().environmentObject(world).frame(minWidth: 1000, minHeight: 720)
        }.defaultSize(width: 1280, height: 850)
    }
}
