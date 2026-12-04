# Validation record

Date: 2026-12-03, Australia/Brisbane. Local checks used an Apple M4 Pro Mac with macOS 27.0.1, Docker Engine 29.8.0, Compose v5.5.1 and Swift 6.4. These are tested conditions, not minimum hardware requirements. No independent reproduction is claimed.

## Completed locally

- Initialized a separate Docker project from the new repository, with private state outside the checkout. The base initialization file published only the panel on loopback. The world stopped and the reserved upstream test accounts were banned before the LAN override was enabled.
- Started the LAN world and verified TCP 44406, 45901–45906 and 45980 at the configured private address. Sent the actual connect-server protocol request and verified that its response advertised that same private address and a published game listener. No fixed assumption that the open-source listener uses port 45901 is made; the tested server returned 45902.
- Checked that unauthenticated panel requests redirect to login, the panel binding is loopback-only, and PostgreSQL has no published host port. Confirmed that no reserved test login remains enabled.
- Restored the previous private world into the new project's database and panel-key volume. The source snapshot and credentials remained outside this public checkout. The new host's generated database/panel credentials and address were preserved. Reserved test logins were disabled after restoration.
- Exercised a complete database/key-ring restore against the destination world, including a recovery backup, and ran the LAN doctor afterwards. The previous world was kept as a recovery copy rather than erased.
- Installed the Apple Silicon player from the pinned runtime/data and public macOS-26 Homebrew bottles. Compared its imported library symbols with the bundled exports, rewrote external library paths, and signed the inner game and outer player app. No Homebrew installation is required on a recipient of this ready package.
- Built a player-only ZIP outside Git, with no host module or server configuration. The package contains public third-party notices and the repository's MIT license. The initial config disables saved game credentials.
- Extracted that player ZIP into a separate temporary location and passed complete strict signature verification there. The installed player also retained a valid signature after opening the native game.
- Built the host launcher for both ARM64 and x86_64 with `lipo`, using the same source and no embedded machine path or credential.
- Passed 15 unit checks covering private path boundaries, config permissions, archive traversal, host validation, initialization order, project-scoped deletion guards, the redirect protocol, checksum validation, visual-editor opt-out and credential/artifact detection. The path checks also reject other Git checkouts, symlinks and app bundles when the helper has been relocated.
- Passed source auditing and Gitleaks 8.30.1 with no detected credentials. The source audit also compares public files with actual local host passwords without printing those values. Private state, exports and caches are outside the repository, not merely ignored files in it.
- Extracted the Git source tree into a fresh temporary checkout, used separate external state/cache/application roots, and passed the CLI help and all 15 unit checks without the previous Desktop installation.
- Opened the independent player launcher, entered the host's LAN address and launched its bundled native game. The game window opened. This check does not establish an authenticated multiplayer session.
- Moved the host app outside the checkout to Applications, ran its bundled LAN doctor and opened the panel's login page through the native window. The app includes only an explicit list of public helpers; Python bytecode writes are disabled by its entry point so running them does not modify the signed bundle.

## GitHub checks

The [Checks run for 446584d](https://github.com/rodrigodg1/mu/actions/runs/47022399311) passed on fresh hosted runners:

- Linux AMD64: 14 unit checks, source auditing and a fresh Docker deployment, including initialization, LAN redirect, private panel, disabled test logins, backup and a temporary database restore with matching counts.
- Apple Silicon macOS 26 and Intel macOS 15: compiled the host launcher, verified its ARM64/x86_64 architectures, copied the app outside the checkout, ran its bundled CLI and verified the moved bundle's signature afterwards.

Full client source builds passed at fccd5e4 with .NET SDK 10.0.404:

| Hosted runner | Generated architecture | Manifest minimum macOS | Build, installation and strict signature check |
| --- | --- | --- | --- |
| Apple Silicon / macOS 26 | ARM64 | 26 | [Passed](https://github.com/rodrigodg1/mu/actions/runs/47020802465) |
| Intel / macOS 15 | x86_64 | 15 | [Passed](https://github.com/rodrigodg1/mu/actions/runs/47020244000) |

Both builds compiled MuMain and its native .NET library, assembled the matching data and non-system libraries, installed the player and reported `built_from_source: true`. The installer supplies a temporary path without spaces to the persistent NuGet cache because the .NET native linker splits package paths at spaces. Both successful builds exercised this workaround. These were build/packaging checks; interactive gameplay on those runners was not tested.

## Visual item editor checks

Local mode was checked on Apple Silicon macOS with Docker Desktop: `./mu server doctor` connected to every game port, checked the `127.0.0.1` redirect and verified the published bindings. The LAN-mode host diagnostic also passed before switching modes. A second physical Mac and end-to-end gameplay after switching modes were not tested in this check.

The shared administration theme compiled in the Docker overlay and the existing C# placement and item-option checks passed. Browser control was interrupted before the new global theme could be visually checked in both light and dark modes; contrast and small-screen rendering remain to be checked.

The quick character editor was compiled against the pinned server assemblies and exercised in an isolated Docker world on Apple Silicon macOS. In the panel, a test character's class, level, resets and strength were changed together; after the saved confirmation, reloading the character retained Blade Knight, level 250, four resets and strength 500. The check did not exercise an in-game login or automatic progression, quests and skills. Changing these fields does not recalculate related fields.

The grouped account and character forms were also checked in a loopback-only Docker world on Apple Silicon macOS. After using the keyboard and waiting for the save confirmation, reloading retained Muse Elf, level 300, three resets and strength 800. A section link moved the page to the inventory. An existing Short Bow was edited to +7 with Luck and an Excellent option; the panel retained these values after saving and reloading. A Wings of Spirits +7 with Luck added through the catalog also remained in the account vault. A PostgreSQL query joined each item to its character inventory or account vault and found the corresponding option records before and after restarting the world container. The Mac game window could not be captured during this check, so these tests do not establish how the items or character changes appear in game.

On the same local Mac, built the Shared UI overlay with the pinned .NET SDK inside Docker, retaining the installed assembly version 0.10.1.0. The build ran C# checks against the base image's real model assemblies for five-piece placement, occupied cells, inventory/vault boundaries, enabled extensions, full-storage rejection without partial mutation, and level/Luck/Excellent links surviving a reopened editor model.

Created a disposable Docker world with its own database, keys and loopback-only test panel. Its initialized configuration exposed 694 item definitions and 57 armor bundles in the catalog. Through the real browser UI:

- Selected and previewed five Dark Master pieces, added them to a vault at +13 with Luck and all six configured Excellent options, saved the account and reloaded. All five pieces and options remained.
- Tried the same selection in a full character inventory. The editor reported insufficient room and added no pieces.
- Created a separate test character with an empty inventory, added five pieces at +9, chose a Harmony option from its list and one Excellent checkbox for the boots, saved and reloaded. All five pieces remained; the boots retained both option links.
- Inspected the rendered catalog, image previews, selected cards and inventory grid together. No manual item-name entry was needed for these additions.

These writes used only disposable fixture accounts. The operator's world was backed up before applying the overlay. The extension changes only the Shared UI assembly and notices; it introduces no database migration or client update. See [VISUAL_EDITOR.md](VISUAL_EDITOR.md) for repeatable manual steps and remaining editor limits. The normal Docker CI procedure builds and tests the overlay too.

## Repeat the checks

On December 4, 2026, the README's local and LAN initialization options were checked against the CLI on macOS. `docker compose config` was evaluated with temporary example settings for both modes: local mode bound and advertised `127.0.0.1`; LAN mode bound the example private address and advertised that address, while the administration panel remained on loopback. The 17 Python tests and the public-file audit passed. Docker Desktop was not running during this documentation check, so a fresh world, the running panel and a second-player connection were not retested.

```sh
python3 -m unittest discover -s tests -v
python3 tools/audit.py
./mu server doctor
./mu server backup
./mu server verify-backup "/private/backup/directory"
python3 tools/check_player.py
```

`bash tests/integration.sh` creates a disposable Docker project with its own external temporary state and admin port. Run it on an otherwise unused LAN game-port address; it cannot coexist with another world publishing those same game ports on that address. Its cleanup removes only that generated project and its volumes. The normal GitHub Checks workflow runs this on a Linux AMD64 runner, runs source checks, and builds the host launcher on Apple Silicon and Intel macOS runners.

The manually dispatched **Native client build** workflow tests the full source-build path on its selected Mac runner. Its status must be checked separately from the lightweight launcher build. No original game runtime/data is uploaded as an artifact by that workflow.

## Remaining coverage limits

- A second physical Mac and a real multiplayer session were not available for automated testing. Host-side redirect/port tests cannot establish the behavior of a particular Wi-Fi guest network, access-point isolation, firewall or local-network privacy prompt on a friend's Mac.
- The downloaded runtime and library bottles target ARM64/macOS 26+. Intel source building/packaging passed on macOS 15, and ARM source building/packaging passed on macOS 26. Runtime on Intel or older macOS was not tested. macOS 14 and ARM macOS 15 source builds remain unverified; no claim is made for every historical macOS release.
- The source-build toolchain includes external Homebrew packages. Their versions can vary by supported Mac/OS; the MuMain commit, runtime/data inputs, ARM runtime libraries and Docker artifacts are pinned in `versions.json`.
- The matching data release lacks sounds/music. There is no exhaustive test of every class, map, monster, skill, event, combat behavior or balance rule.
- The panel is a generic editor. Online game accounts must be logged out before editing saved data. Creating an object can require refreshing its saved-data context before editing it.
- The setup is for a trusted LAN. No public hosting, WAN access, HTTPS deployment, hostile-peer security evaluation or game-transport encryption was validated.
- OpenMU's image has no source-revision label. Its digest pins the executed artifact, while the reference source commit is a separate documentation reference.

## Completion checklist

- [x] Host/player responsibilities, actual command behavior and data locations are documented.
- [x] Docker, client inputs, architectures, versions and checksums are recorded.
- [x] Executed checks and limitations are stated, with repeatable commands.
- [x] A fresh clone provides the installer, configuration, source and instructions; original game files come from pinned upstream downloads.
- [x] LAN boundaries, private storage, trust assumptions and editor limitations are explicit.
- [x] The implementation can be used from its README without prior chat context.
- [x] No private world state, credentials or rebuildable game archives are intended for Git; MIT scope and third-party rights are distinct.
