#!/bin/bash
# Fresh, disposable Docker world; never use the operator's state or project.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MU_TEST_ROOT="$(mktemp -d)"
export MU_STATE_HOME="$MU_TEST_ROOT/state"
export MU_TEST_PROJECT="mu-smoke-$$"
cleanup() {
  if [[ -f "$MU_STATE_HOME/server/config.env" ]]; then
    docker compose --project-name "$MU_TEST_PROJECT" --env-file "$MU_STATE_HOME/server/config.env" \
      -f "$ROOT/server/compose.yaml" -f "$ROOT/server/compose.lan.yaml" down --volumes --remove-orphans
  fi
  rm -rf "$MU_TEST_ROOT"
}
trap cleanup EXIT
cd "$ROOT"
./mu server init --project "$MU_TEST_PROJECT" --admin-port 18089
./mu server start
./mu server doctor
./mu server backup
MU_TEST_BACKUP="$(find "$MU_STATE_HOME/server/backups" -mindepth 1 -maxdepth 1 -type d | head -1)"
./mu server verify-backup "$MU_TEST_BACKUP"
echo 'PASS: fresh isolated Docker deployment, LAN redirect, private panel, disabled test logins, backup and temporary restore.'
