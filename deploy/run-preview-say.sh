#!/bin/sh
# The isolated preview uses a private Unix socket, never a configurable TCP upstream.
set -eu
[ "${OSOS_ISOLATED_PREVIEW:-}" = 1 ] || exit 0
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
socket="$ROOT/site/_build/say-preview-private/preview.sock"
[ "$(realpath -m "$socket")" = "$socket" ] || exit 1
health() { curl --noproxy '*' --max-time 2 --unix-socket "$socket" -fs http://localhost/say >/dev/null 2>&1; }
health && exit 0
setsid nohup python3 -B "$ROOT/say/preview.py" >/dev/null 2>&1 </dev/null &
sleep 1
health
