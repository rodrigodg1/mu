#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PATH="$HOME/.docker/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Python 3 is required. On macOS install Command Line Tools with: xcode-select --install' >&2
  exit 1
fi
exec python3 "$ROOT/tools/mu.py" "$@"
