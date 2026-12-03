# Host administration

Only the host needs these procedures. The panel listens on loopback; players use their separate game accounts. The initial administrator login is `admin`; its random password is stored outside the checkout. Run `./mu server credentials` on the host or choose **Seu acesso** in the host app to see it.

## Create accounts and characters

1. Start the world and open `http://127.0.0.1:8089/` on the host.
2. Under **Accounts → Create**, create a login and password for one player. Use **Normal** for friends who should not have Game Master commands.
3. Choose **Edit** for that account. Under **Characters**, choose **Create**, enter a name of up to 10 characters, select a class, submit and save. The panel can create class forms which ordinary in-game creation locks.
4. The player can instead create a normal available character in the game after signing in.

The deployment disables the upstream reserved test logins (`test0`–`test9`, `test300`, `test400`, `testgm`, `testgm2`, `testunlock`, `quest1`–`quest3`, `ancient`, `socket`). Their public credentials must not provide normal or GM access on the LAN. Initialization and restoration set these accounts to Banned while retaining their records. Do not assign these names to friends or re-enable them.

## Levels and items

For image cards, complete armor bundles and option lists, use the [visual editor workflow](VISUAL_EDITOR.md). It is available beside both inventory and vault grids. Additions remain pending until the page's **Save** button is used.

Log the account out before saving edits. OpenMU keeps an online account in memory and may overwrite a stored change when that account is saved.

The account and character forms group general data, storage, characters or skills, and advanced settings into separate sections. Use the section links to move between them. Open **Configurações avançadas** to edit the remaining fields; searching the form also opens that section. The bottom **Save** button saves the whole form.

- **Quick character editor:** open a character and use **Edição rápida** at the top to change class, level, resets, base attributes, experience and points together. Choose **Salvar personagem** and wait for the saved confirmation. Log the account out first. Existing attributes are editable; if an attribute is missing, the editor marks it unavailable. Enter whole numbers from 0 to 65535 for base attributes and resets, and 1 to 65535 for level. Open **Attributes** below for other values.
- **Experience/points:** the character editor has separate **Experience**, **Level Up Points** and master-level fields. Setting a level does not automatically recalculate them or complete quests. For levels below 256, the upstream initializer's starting experience is `10 × (level + 8) × (level − 1)²`; above that it adds `1000 × (level − 247) × (level − 256)²`. This describes that initializer, not a promise that arbitrary class changes remain consistent.
- **Inventory:** use the character's grid. Select an existing item to edit it, or **+ / Create** to make one. Select the definition and the properties it supports, place it in free grid space and save the character.
- **Wings:** additions from the visual catalog go into the backpack, not an equipment slot. After saving and logging in, move the wing to the character's wing slot in the game. The class, advancement, level and attributes must satisfy its requirements. The vault is separate storage and its items are not worn.
- **Vault:** use **Vault** in the account editor. It belongs to the account and is shared by its characters. Create/edit items there, then save the account. A new account may need to open a warehouse NPC once before this storage exists.
- **Skills and class advancement:** these are separate from level/stat edits. The generic panel does not automatically complete the required quests or satisfy equipment requirements.

If an editor is empty immediately after creating an object, save the parent account, refresh its saved data and reopen the object. A world restart also clears cached editor data. Avoid saving two simultaneous editor tabs for the same account.

Use the upstream [account guide](https://openmu-docs.munique.net/admin-panel/accounts/) for field details and [game configuration guide](https://openmu-docs.munique.net/admin-panel/game-configuration/) for maps, monsters, drops and rules. Back up before changing the world configuration. Keep credentials and database exports in the private host state directory rather than copying them into issue reports or this public repository.
