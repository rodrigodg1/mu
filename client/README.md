# Player client

This directory contains the independent macOS player launcher, its initial public game configuration and the double-click installer. The installer code is `tools/client.py`; dependency URLs, versions and SHA-256 hashes are in `versions.json`. Players do not need Docker, PostgreSQL, the host's config file or the admin password.

## Receive a ready app

1. Ask the host for the generated `MU-Player-macos-ARCH-OSplus.zip` file and the LAN address.
2. Check that the architecture and minimum macOS version match your Mac. The host can make separate ARM and Intel builds.
3. Extract the ZIP, put **MU Player.app** in `~/Applications`, and open it. Ad hoc signing is used, not Apple notarization. macOS may require you to approve an app from a developer you trust through **System Settings → Privacy & Security**.
4. Enter `127.0.0.1` when the world is in local mode on this Mac, or the host's LAN address when it is in LAN mode. Choose **Jogar**, select **Valhalla → Server 0**, and use your own game account. Allow local-network access if macOS requests it.

The package includes the game runtime, data, non-system libraries and available library notices. It has no Docker/server module or host credential. No development tools or Homebrew are required to run a compatible ready package. Keep any game password in the game's own login interface; the player launcher saves only the server address in macOS preferences.

## Install from the repository: Apple Silicon / macOS 26+

Prerequisite: Apple's Command Line Tools, which provide Python 3, Swift and the Mach-O packaging tools. Install them with `xcode-select --install` if missing. No Python packages are required.

From the repository root:

```sh
./mu client install
open "$HOME/Applications/MU Player.app"
```

Alternatively double-click **Install MU Player.command** in this directory. Installation needs internet access initially. It downloads and checks the pinned runtime, matching data, OpenSSL and libjpeg-turbo bottles. The bottle pull uses a short-lived anonymous public-registry token; it is not a GitHub account credential and is neither saved nor packaged. The installer verifies the library symbols the game imports, changes Homebrew library paths to bundled paths, calculates the runtime's actual minimum OS from its Mach-O commands, and locally signs the app.

The result is installed outside Git at `~/Applications/MU Player.app`. Caches are outside Git in `~/Library/Caches/MU LAN/`. The app can be moved independently after installation. The downloaded data archive currently lacks sound and music files.

## Build on Intel or another supported macOS version

The upstream macOS target selects `osx-x64` for Intel and `osx-arm64` for Apple Silicon. Full source builds, installation and strict signature checks passed on Intel/macOS 15 and Apple Silicon/macOS 26 hosted runners with .NET SDK 10.0.404. The generated packages require macOS 15 and 26, respectively. Interactive gameplay on those runners was not tested; see the [validation record](../docs/VALIDATION.md). Compatibility is limited to the SDK, compiler, libraries, OS and hardware used for a build. macOS 14+ is the toolchain target range, not a claim that every combination was tested.

Install Command Line Tools, Homebrew and a **.NET 10 SDK**. The documented SDK for the CI build is **10.0.404**; Microsoft's [macOS .NET installation guide](https://learn.microsoft.com/dotnet/core/install/macos) provides SDK downloads. Then:

```sh
brew install cmake ninja pkgconf openssl@3 jpeg-turbo cryptopp brotli
dotnet --version
./mu client install --build --jobs 8
```

This clones exactly the pinned MuMain commit, checks out its source without duplicating the large tracked data directory, makes the verified data available, and builds the native client with the editor and control socket disabled. CMake fetches pinned submodules/dependencies, while the upstream C# project pins its package versions. Downloaded sources and build outputs stay in the external cache. The build targets that Mac's major macOS version; Homebrew libraries can raise the required minimum and the generated manifest records it.

The installer exposes the persistent NuGet cache through a temporary private path under `/tmp` during compilation. This avoids the .NET native linker's handling of spaces in package paths, including the default `MU LAN` cache folder. The temporary link is removed afterwards; packages remain in the external cache for later builds.

The first source build can take tens of minutes and requires several GB of free space. The Homebrew toolchain is external to this repository and can change; record its versions when reporting a build failure. The `Native client build` GitHub workflow exercises this path on an Intel macOS runner when manually dispatched.

## Connect and package

To prefill a host address from a Terminal command:

```sh
./mu client play --server HOST_LAN_IP
```

To create a clean player-only ZIP after installing:

```sh
./mu client package
```

The ZIP goes to the external state directory's `exports/` folder. Share it privately with friends who match its architecture and minimum OS. Do not put the generated app or hundreds of megabytes of original game assets in Git. The repository provides the complete installer and configuration needed to assemble the client, while the pinned upstream releases provide the third-party runtime/data. See `THIRD_PARTY.md` before redistributing third-party components publicly.

To uninstall, quit the game and delete `~/Applications/MU Player.app`. The host's database is unaffected. The previous installation is temporarily retained as `MU Player.previous.app` during an update so a failed update does not erase the last working app. Delete that previous app when it is no longer needed. Per-player settings/logs under Application Support and installer caches can be removed separately.
