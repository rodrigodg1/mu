#!/bin/bash
# Adapter used by the native host window; state stays outside this checkout.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.docker/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
case "${1:-status}" in
  play) "$ROOT/mu" server start; exec "$ROOT/mu" client play ;;
  start|stop|status|backup|logs|admin) exec "$ROOT/mu" server "$1" ;;
  *) echo 'Unknown host action.' >&2; exit 2 ;;
esac
