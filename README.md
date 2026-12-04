# MU LAN

Run a MU Online Season 6 Episode 3 world on one Mac, either for that Mac alone or with friends on the same private LAN. The host runs OpenMU and PostgreSQL in Docker. Each player runs an independent native **MU Player.app** with no Docker, database or administrator password.

This repository contains the host configuration, player installer, both launcher sources, pinned downloads, backup/restore commands and tests. Runtime binaries and game assets are fetched from pinned upstream releases instead of storing hundreds of megabytes in Git. The public repository contains no player accounts, credentials, database dumps or private keys.

The launchers, installation/operation scripts and documentation in this repository are released under the [MIT License](LICENSE). External engines, libraries and original game assets retain their own licenses and rights; see [THIRD_PARTY.md](THIRD_PARTY.md).

## Host Mac: create the world

Install [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) for the Mac's architecture and open it. Install Apple's Command Line Tools (`xcode-select --install`) for Python 3 and the optional native host launcher. Use a macOS version supported by Docker Desktop. Docker currently supports its current and previous two major macOS versions; the installed game client has separate requirements below.

Clone the repository on the Mac that will host the world:

```sh
git clone https://github.com/rodrigodg1/mu.git
cd mu
chmod +x mu
```

For **local play on this Mac only**, initialize the local mode:

```sh
./mu server init --mode local
./mu server start
./mu server credentials
```

For **play with friends on a private LAN**, initialize LAN mode instead:

```sh
./mu server init --mode lan --address YOUR_HOST_LAN_IP
./mu server start
./mu server credentials
```

Replace `YOUR_HOST_LAN_IP` with the host Mac's private IPv4 address, for example `192.168.1.50`. Find it in **System Settings → Network → your connected interface → Details → TCP/IP**. The example is not a preconfigured server address. LAN initialization without `--address` detects the default network interface; verify the address before sharing it. Local mode needs no LAN address and publishes game ports only on `127.0.0.1`.

The initialization generates passwords outside Git, creates Docker project `mu-lan`, waits for the database and server, then disables the upstream test logins before opening game ports. It preserves existing data and never invokes OpenMU's database reinitialization flag. The image digests support both ARM64 and AMD64; Docker selects the host architecture.

Open the host-only panel at **http://127.0.0.1:8089/**. Sign in as `admin` with the generated password shown by `./mu server credentials`. Create a **Normal** game account under **Accounts → Create**. For LAN play, create a separate account for each friend and give them the host's LAN address. Keep the panel password on the host.

For a native host window, run `./mu build-host`, then open `dist/MU Host.app`. It includes the public host helpers and Docker configuration, so you can copy it to `~/Applications` without keeping it beside this checkout. Docker Desktop and Command Line Tools must remain installed on the host. The app starts/stops the Docker world, opens the panel and creates backups; private state stays in Application Support. The command-line procedures work without building that window.

## Player Mac: install the client

The client installer is in [client/](client/README.md). Players do not run the server commands.

The easiest option is to receive a ready **MU Player.app** ZIP from the host, extract it and copy the app to `~/Applications`. That package contains the runtime, matching game assets and required non-system libraries. The host creates it with:

```sh
./mu client install
./mu client package
```

The package path is printed. Share that ZIP privately with friends using compatible Macs. It contains no host configuration or credentials. It is outside the Git checkout.

A player can also clone this repository and run `./mu client install` or double-click **client/Install MU Player.command**. Assembling this app needs Command Line Tools. For the ready Apple Silicon runtime, the installer downloads and checks pinned macOS-26 library bottles, verifies the game's imported symbols and bundles those libraries. This path needs no Homebrew installation:

```sh
./mu client install
open "$HOME/Applications/MU Player.app"
```

For a world initialized in local mode, enter `127.0.0.1` in **MU Player** on the host Mac. Select **Jogar**, choose **Valhalla → Server 0**, and sign in with a game account created by the host.

For a world initialized in LAN mode, all players, including the host, enter its LAN address in MU Player. To change an existing world between modes, use `./mu server configure --mode local` or `./mu server configure --mode lan --address HOST_LAN_IP`, then run `./mu server start`. Both modes use the same database; changing modes does not create a new world. If macOS asks, allow the game's connection to the local network.

### Mac compatibility

| Computer | Client path | Status |
| --- | --- | --- |
| Apple Silicon, macOS 26+ | Download the pinned ready runtime; install/package it | Ready app exercised on M4 Pro / macOS 27.0.1; source build and signing passed on ARM macOS 26 CI |
| Intel, macOS 15+ | `./mu client install --build` | Full x86_64 build, installation and signing passed on macOS 15 CI; gameplay on Intel is unverified |
| Intel macOS 14, or Apple Silicon macOS 14–15 | `./mu client install --build` with a compatible SDK/Homebrew toolchain | Build and runtime on these combinations remain unverified |
| Older macOS | No supported installation provided | Upgrade or use a supported Mac |

A source build targets the major macOS version of the machine which builds it. A packaged runtime is for its recorded architecture and that OS version or newer; an ARM package does not become an Intel package. See [client/README.md](client/README.md) for the exact build prerequisites. This is not a promise of compatibility with every Mac or historical macOS release.

## Play on the same network

- Connect the host and players to the same private LAN. Guest Wi-Fi or access-point client isolation can prevent connections even when all Macs have internet access.
- In LAN mode, keep Docker Desktop and the world running on the host. The game uses TCP **44406**, **45901–45906**, and **45980**, bound only to the configured private address. The connect server sends that same address to players after server selection. Local mode binds and advertises `127.0.0.1` instead.
- Keep the admin panel on host loopback **8089**. PostgreSQL has no published host port. Friends need neither port nor password for the panel/database.
- Allow the host/game through macOS's local-network/firewall prompts if required. Do not disable the firewall globally or forward these ports on the router for this LAN setup.
- A DHCP reservation on the router keeps the host address stable. After an address change, run `./mu server configure --address NEW_HOST_LAN_IP`, then `./mu server start`, and tell players the new address.

Run `./mu server doctor` on the host. It tests game ports, checks the connect-server redirect, verifies local-only administration/database isolation and confirms that the bundled test logins remain disabled. A check from the host cannot prove that another physical Mac can cross a particular Wi-Fi/firewall configuration.

## Administration and data

The panel includes a **Catálogo visual · Itens e conjuntos** beside each inventory or vault. Browse image cards by category, preview a complete armor set, choose its level/Luck/Excellent options, then add it to free grid space. Existing item editors use checkboxes and lists for the supported options. See the [visual editor guide](docs/VISUAL_EDITOR.md) for the save workflow and limits.

Use **Accounts → Edit → Characters** to create or edit characters. The account and character pages group general data, items, characters or skills, and advanced settings into separate sections. The character's **Edição rápida** groups class, level, resets, attributes, experience and points above the detailed form. Use the character's inventory grid to create/edit items, or the account's **Vault** grid for shared storage, then save. Catalog additions go into the backpack or vault; equip wings in the game if the character meets their requirements. A new account's vault may be created when its character first opens a warehouse NPC.

The authenticated administration panel shares a responsive visual theme across navigation, forms, tables and buttons. The existing theme switch selects light or dark mode.

Log the game account out before editing it; the game server can overwrite stored changes with its online in-memory account. A generic editor can need a saved-data refresh after creating an object. Editing levels/classes does not automatically complete advancement quests or grant skills. See [administration details](docs/ADMINISTRATION.md).

All private state is outside this checkout by default:

| Location | Purpose |
| --- | --- |
| `~/Library/Application Support/MU LAN/server/config.env` | Generated database/admin credentials and private LAN configuration; mode 600 |
| `~/Library/Application Support/MU LAN/server/backups/` | Private database/key/credential backups |
| `~/Library/Application Support/MU LAN/exports/` | Player-only distribution ZIPs |
| `~/Library/Caches/MU LAN/` | Download archives, extracted public data and source builds |
| `~/Applications/MU Player.app` | Independent installed player app |
| Docker project volumes | World database, admin encryption keys and server logs |
| `~/Library/Application Support/MuMain/` | Per-player game preferences and logs |

`MU_STATE_HOME`, `MU_CACHE_HOME` and `MU_APPLICATIONS_HOME` can override the three local roots. The tools reject paths inside Git checkouts or app bundles for these roots, including when the host helpers run from a moved app. Keep `server/config.env` if retaining an existing PostgreSQL volume: regenerating its database password does not change the role stored in that volume.

## Back up, transfer and remove

```sh
./mu server backup
./mu server verify-backup "/path/printed/by/backup"
```

A backup briefly stops the world to save online accounts, dumps PostgreSQL, archives panel keys and saves the private access configuration and record counts with SHA-256 checksums. It resumes a previously running world. Test restores use a separate temporary database. Backups are private; never commit or send one to players.

To move the world to another host Mac: clone this repository there, install Docker, initialize the new host with its LAN address, transfer a private backup separately, and run:

```sh
./mu server restore "/outside/the/checkout/world-backup" --replace-world
./mu server doctor
```

The restore makes a recovery backup, replaces only this project's database/panel keys and preserves the new host's generated credentials and LAN address. It disables reserved upstream test logins after restoring. This also accepts the previous MU Local backup format containing `database.dump`, `panel-keys.tar.gz` and `SHA256SUMS`. See [operations and recovery](docs/OPERATIONS.md).

```sh
./mu server stop                         # Stop; keep all data
./mu server down                         # Remove this project's containers/network; keep volumes
./mu server erase --confirm-project mu-lan  # Back up, then remove its containers/network/world volumes
```

`erase` retains private recovery backups. To uninstall the player, quit the game and delete `~/Applications/MU Player.app`. To remove the launcher, delete `dist/MU Host.app` or this checkout. Neither action erases the Docker world. Cache, preferences and private backups can be deleted separately after deciding whether they are still needed. The scripts never run a global Docker prune or delete other Docker projects.

## Scope and validation

The client and server retain the Season 6 content supplied by [MuMain](https://github.com/sven-n/MuMain) and [OpenMU](https://github.com/MUnique/OpenMU). The matching data archive lacks sound/music files. Exact equivalence for every class, map, monster, skill and event has not been validated. The LAN game protocol is not a TLS transport; use it on the intended trusted private network.

See [docs/VALIDATION.md](docs/VALIDATION.md), [versions.json](versions.json), [THIRD_PARTY.md](THIRD_PARTY.md), and [tests/](tests/) for evidence, pinned inputs, third-party notices and repeatable checks.
