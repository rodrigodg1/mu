# Host lifecycle and recovery

All commands run from the repository root. The CLI uses a named Docker Compose project and project-labeled volumes. It never runs a global Docker prune or removes unrelated projects.

`./mu build-host` builds a universal **MU Host.app** with an explicit list of public helpers and Compose files inside its resources. The app can be copied from `dist/` to `~/Applications`; it does not need to read scripts from the original checkout. It still requires Docker Desktop and Python 3 on the host, and reads the same external private configuration as the CLI. Building or moving that app does not transfer the database to another Mac; use the backup/restore procedure below for that transfer.

The `mu` entry point disables Python bytecode writes. Running the bundled helper therefore leaves the signed app contents unchanged; private configuration, logs and backups remain outside the app.

## Start, stop and change the address

Normal starts include the [visual item editor](VISUAL_EDITOR.md), built as a Docker overlay with only a replacement Shared panel assembly. Its source archive and SDK image are pinned; generated contexts remain outside Git. `MU_VISUAL_EDITOR=0 ./mu server start` selects the original pinned panel for that start.

`./mu server init --mode local` creates a local-only world without requiring a LAN address. For LAN play, use `./mu server init --mode lan --address HOST_LAN_IP`. Initialization starts only the database and loopback panel while OpenMU initializes, stops the world, disables the upstream test accounts, then records successful preparation. Existing installations default to LAN mode. Run `./mu server configure --mode local` followed by `./mu server start` to bind and advertise only `127.0.0.1`. Run `./mu server configure --mode lan --address HOST_LAN_IP` followed by `./mu server start` to bind and advertise the private LAN address. Both modes use the same database and switching modes restarts the world.

`./mu server stop` stops the world and database while retaining data. `./mu server down` removes containers and the private bridge but retains the database/key/log volumes. Docker Desktop can later recreate the containers from this checkout and the external config.

For a changed DHCP address:

```sh
./mu server configure --address NEW_HOST_LAN_IP
./mu server start
./mu server doctor
```

In LAN mode the world advertises the LAN address in its game-server redirect. Players, including the host, use that address in MU Player. In local mode use `127.0.0.1`. A fixed DHCP reservation avoids repeated LAN address changes. An incorrect address can cause a Docker bind error or a disconnect after server selection.

Default private state is `~/Library/Application Support/MU LAN/`. `server/config.env` contains the project name, address, unused Docker subnet, panel port and two random credentials. Only its owner can read the file. The database password in that file must continue to match PostgreSQL's existing `postgres` role. Recreating the config file is not a database-password reset.

## Backups and migration

`./mu server backup` briefly stops a running world so it saves online players, then creates a private directory under `server/backups/` with:

- `database.dump`: PostgreSQL custom-format dump of all OpenMU schemas, including accounts, character data, game configuration and administration records.
- `panel-keys.tar.gz`: the panel's data-protection key ring.
- `data-counts.json`: account/character/item/attribute counts at backup time.
- `access.env`: private credentials and host configuration for recovery.
- `versions.json` and `SHA256SUMS`: dependency pins and integrity checks.

The command resumes a previously running world. A `.partial` directory indicates an incomplete backup. Never publish a backup or send it to an ordinary player.

`./mu server verify-backup BACKUP_DIRECTORY` restores into a new temporary database, checks the recorded counts and removes only that temporary database. It needs the database service running and the roles created by initialization.

To move to another Mac, first initialize the destination from this repository so the same pinned server creates its database roles. Transfer the private backup separately, keep it outside the checkout, and run `./mu server restore BACKUP_DIRECTORY --replace-world`. The restore checks hashes, makes a recovery copy of the destination world, stops it, restores the database/key ring, disables the reserved upstream test logins and starts it again. The destination's credentials and LAN address remain in effect. Old credentials are available in the private backup for recovery; they are not automatically written over the destination configuration.

The previous MU Local backup format is accepted if it includes `database.dump`, `panel-keys.tar.gz` and its `SHA256SUMS`. Neither a raw Docker volume copy nor a copy of the public Git checkout is a database backup.

## Erase only this world

```sh
./mu server erase --confirm-project mu-lan
```

The project name must exactly match the configured name. This command creates a recovery backup before removing the project's containers, network and named volumes. It retains private backups/configuration, allowing recovery or a new initialization. To remove all local traces, explicitly delete the external state/cache folders and player app/preferences after deciding whether their contents are still needed. Removing the repository folder alone does not remove Docker data.

## Diagnose

- `./mu server info`: non-password connection/project information and state location.
- `./mu server status`: whether the world container is running.
- `./mu server doctor`: game listeners, actual connect-server redirect, panel authentication, network bindings and test-account state.
- `./mu server logs`: writes the latest server log outside Git; opens it in TextEdit on macOS.

If the Docker default address pools are full, initialization selects a non-overlapping private `/24` for this project from existing network information. It does not delete existing networks. Use a separate external `MU_STATE_HOME` and project name for an isolated test deployment; two worlds cannot bind the same game ports on the same host address simultaneously.

The host's operating-system account, Docker daemon and operator are trusted. Docker administrators can inspect container configuration and world data; the loopback panel binding does not isolate the operator from privileged users of the host.

The setup is for a trusted LAN. Internet hosting, router port forwarding, external admin access, HTTPS/game-transport encryption and protection against hostile network peers are outside this deployment's validation.
