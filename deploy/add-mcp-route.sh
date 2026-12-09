#!/bin/sh
# Route https://ososcience.duckdns.org/mcp to the osos-mcp container (127.0.0.1:${MCP_PORT:-8093}).
# Run once with sudo:  sudo sh deploy/add-mcp-route.sh
# Inserts `handle /mcp* { reverse_proxy 127.0.0.1:PORT }` in the ososcience.duckdns.org block BEFORE the catch-all
# `handle { ... }`, validates, reloads Caddy. Idempotent. A timestamped backup is restored if validation fails.
# Env: CADDYFILE (default /etc/caddy/Caddyfile), MCP_PORT (default 8093), DRY_RUN=1 (print the result only).
set -eu
CADDYFILE="${CADDYFILE:-/etc/caddy/Caddyfile}"
PORT="${MCP_PORT:-8093}"
SITE_HOST="ososcience.duckdns.org"

[ -f "$CADDYFILE" ] || { echo "no $CADDYFILE" >&2; exit 1; }
NEW="$(mktemp)"
trap 'rm -f "$NEW"' EXIT

# Edit a copy; exit 3 = already routed, 4 = site block or catch-all handle not found.
set +e
python3 - "$CADDYFILE" "$NEW" "$SITE_HOST" "$PORT" <<'PY'
import re, sys
src, dst, host, port = sys.argv[1:5]
lines = open(src).read().split("\n")
start = next((i for i, l in enumerate(lines) if re.match(r"^\s*(https://)?%s\s*\{\s*$" % re.escape(host), l)), None)
if start is None:
    sys.exit(4)
depth, end = 0, None
for i in range(start, len(lines)):
    depth += lines[i].count("{") - lines[i].count("}")
    if depth == 0:
        end = i
        break
if end is None:
    sys.exit(4)
block = lines[start:end + 1]
if any(re.match(r"^\s*handle\s+/mcp\*?\s*\{", l) for l in block):
    sys.exit(3)
# the catch-all is the bare `handle {` at block level (depth 1)
d, idx = 0, None
for i in range(start, end + 1):
    if d == 1 and re.match(r"^\s*handle\s*\{\s*$", lines[i]):
        idx = i
    d += lines[i].count("{") - lines[i].count("}")
if idx is None:
    sys.exit(4)
# keep a leading comment line of the catch-all attached to it
ins = idx - 1 if idx > 0 and lines[idx - 1].strip().startswith("#") else idx
ind = re.match(r"^\s*", lines[idx]).group(0)
new = ["%s# MCP server (read-only, osos-mcp container)" % ind,
       "%shandle /mcp* {" % ind, "%s\treverse_proxy 127.0.0.1:%s" % (ind, port), "%s}" % ind]
lines[ins:ins] = new
open(dst, "w").write("\n".join(lines))
PY
rc=$?
set -e
[ "$rc" -eq 3 ] && { echo "already routed: /mcp* handle exists in $SITE_HOST block; nothing to do"; exit 0; }
[ "$rc" -eq 4 ] && { echo "could not find the $SITE_HOST block with a catch-all handle in $CADDYFILE" >&2; exit 1; }
[ "$rc" -eq 0 ] || exit "$rc"

if [ "${DRY_RUN:-0}" = 1 ]; then cat "$NEW"; exit 0; fi

BAK="$CADDYFILE.bak.$(date +%Y%m%d-%H%M%S)"
cp -p "$CADDYFILE" "$BAK"
cat "$NEW" > "$CADDYFILE"
if caddy validate --config "$CADDYFILE" --adapter caddyfile; then
  systemctl reload caddy
  echo "OK: /mcp now proxied to 127.0.0.1:$PORT (backup: $BAK)"
else
  cp -p "$BAK" "$CADDYFILE"
  echo "caddy validate failed; restored $BAK" >&2
  exit 1
fi
