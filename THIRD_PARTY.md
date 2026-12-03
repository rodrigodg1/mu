# Third-party components

MU LAN assembles existing game components. It is independent of Webzen, MUnique and the MuMain maintainers.

The repository's integration code, launchers, scripts and documentation use the MIT License in `LICENSE`. That license does not relicense downloaded components or original MU game assets.

- **OpenMU server and panel:** [MUnique/OpenMU](https://github.com/MUnique/OpenMU), MIT license. The multi-platform Docker image is pinned by digest in `server/compose.yaml`. Source context used to inspect the model is recorded in `versions.json`; the container does not report its exact source revision.
- **Visual panel extension:** rebuilds OpenMU's Shared UI from the pinned v0.10.1 source in `versions.json`, compiling against the installed image's assemblies. Integration patches and new catalog components are in `server/editor/`. The generated image retains OpenMU's MIT notice and this repository's MIT notice under `/app/editor-licenses/`; the engine and its original item images come from the base image.
- **MuMain client:** [sven-n/MuMain](https://github.com/sven-n/MuMain), pinned release and source commit in `versions.json`. Upstream describes its ancestry as the Season 5.2 client modernized for Season 6. No top-level license file was found in that revision. This repository does not grant rights to relicense the client or original game assets.
- **Game data:** the matching pinned MuMain data release. Original MU names, models, terrain, artwork and other assets retain their owners' rights. They are downloaded by the player installer and are not committed here. Generated player packages are intended for the operator's private LAN distribution; this project does not establish permission for public redistribution of third-party assets.
- **PostgreSQL:** official multi-platform Docker image, pinned by digest; [PostgreSQL License](https://www.postgresql.org/about/licence/).
- **Bundled player libraries:** OpenSSL 3 ([Apache License 2.0](https://github.com/openssl/openssl/blob/master/LICENSE.txt)) and libjpeg-turbo ([upstream license information](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/LICENSE.md)). A source build may link additional Homebrew libraries; the installer copies their license notices into the generated player app. The installed app bundles non-system libraries so recipients do not need Homebrew.
- **Apple frameworks:** AppKit, SwiftUI, WebKit and Metal are provided by macOS and Apple's development tools.

The launchers, host lifecycle code and guides in this repository connect these components. They are not a new implementation of the MU engine. Preserve third-party notices when sharing generated packages.
