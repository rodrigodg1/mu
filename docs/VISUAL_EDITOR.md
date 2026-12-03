# Visual inventory and vault editor

Start the server with `./mu server start`, then open the administration panel at `http://127.0.0.1:8089/` or use **Painel de administração** in MU Host. Sign in with the host's administrator account. Players use their own game accounts and do not receive panel access.

## Add items or an armor set

1. Log the game account out. Open **Accounts → Edit** for the account. Use its **Vault**, or open one of its **Characters** to use the character's **Inventory**.
2. In **Catálogo visual · Itens e conjuntos**, browse the image cards. The category list separates weapons, armor, wings, accessories, jewels and other items. Searching by name is optional. Use **Anterior/Próxima** for additional pages.
3. Check **Conjuntos de armadura** to browse armor sets. Each card shows a representative piece and the number of included pieces. Select a card to preview every piece and its grid dimensions.
4. Choose the level and optional Luck, Skill and Excellent settings. The editor applies only the options each definition supports and caps the level at that definition's maximum. Excellent means the configured Excellent options; it does not add Ancient, Harmony or sockets automatically.
5. Choose **Adicionar seleção à grade**. The editor checks space for the entire selection before creating items. It keeps existing items and equipment slots. A selection which cannot fit adds no pieces. Inventory extensions and the extended vault are used only when enabled for that owner.
   The selection goes into the backpack or vault, not equipped slots. To display wings on the character, equip them in the game after saving; class, advancement, level and attribute requirements still apply.
6. Review the grid. Select individual pieces to change their options: Excellent and wing options use checkboxes; Ancient, Harmony, socket and other supported options use lists. **Catálogo visual · Trocar item** lets you choose another definition by its image.
7. Choose the page's **Save** button to write the character/account. Reload and check the grid before logging into the game. Preparing items in the catalog does not itself save them.

The armor bundles group the configured helmet/armor/pants/gloves/boots with the same MU item number, with at least three configured pieces. Their preview lists the actual members. These bundles do not grant an Ancient set bonus or bypass class/stat requirements. Set the appropriate Ancient option per piece when needed. Custom configurations which reuse item numbers across unrelated armor lines require reviewing the members before insertion.

The catalog reads definitions from the server's configuration and uses the image library already shipped with OpenMU. Its available items depend on that configuration. A missing enhanced image falls back to the base image; custom items can require adding their own images. The grid remains the authority for placement, and the game enforces equipment requirements.

A newly created character can need the parent's **Save/Refresh** before its editor has a usable saved-data context. A server restart clears the old context if the new editor remains empty. Do not save two editor tabs for the same account at once.

## Build and storage

The normal server commands enable `server/compose.visual.yaml`. On first start they download the checksum-pinned OpenMU v0.10.1 source archive and build the panel extension with .NET SDK 10.0.404 inside Docker. The host does not need a separate .NET installation. The first build needs internet access and Docker disk space for the SDK; later starts reuse build layers.

`tools/editor.py` creates a public-only build context in the external cache. `server/editor/patch.py` checks the expected integration points and adds the catalog, option lists and placement code. The build compiles the Shared UI assembly against the actual DLLs of the pinned server image. A build test checks its assembly version, complete-set placement, occupied cells, extension boundaries, failed-placement behavior and persistent option links. Only the Shared UI DLL and license notices are added to the runtime image. The engine, PostgreSQL version and database schema remain those of the pinned base image.

The panel keeps OpenMU's authentication, permissions, persistence context and parent Save workflow. This extension adds no public port or separate credentials. The host operator and Docker administrator remain trusted. It does not protect edits against an online game session overwriting the same account; log out first.

The native host app bundles these public build helpers too. Rebuild it with `./mu build-host` after updating the repository, then replace the installed app. The player app needs no update for this panel change.

## Disable or remove

To run the original pinned panel for a server start:

```sh
MU_VISUAL_EDITOR=0 ./mu server start
```

The next ordinary start enables the visual extension again. This changes the running container, so connected players must reconnect. It does not erase items saved with the visual editor.

The usual `server down` and project-scoped `server erase` commands still apply. Rebuildable panel sources/contexts are under the external cache's `downloads/` and `panel-build/` directories. Local images have names `mu-lan-visual:REVISION`; remove only unused images for this project if reclaiming space. No global Docker prune is needed.
