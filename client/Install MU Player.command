#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
"$ROOT/mu" client install
open "$HOME/Applications/MU Player.app"
