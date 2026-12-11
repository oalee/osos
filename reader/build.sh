#!/bin/sh
# Build the OSOS reader (Astro) from the MyST output in $DIST and write it to $OUT, then index it with Pagefind.
#   reader/build.sh [DIST] [OUT]      default DIST=site/_build/staging/html, OUT=site/_build/reader-out
# Called by build-sites.sh after the MyST builds and tools/api.py. Needs docker (node:22-slim); network for npm.
set -e
R="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$R")"
DIST="${1:-$ROOT/site/_build/staging/html}"; OUT="${2:-$ROOT/site/_build/reader-out}"
rel() { python3 -c "import os,sys;print(os.path.relpath(sys.argv[1],sys.argv[2]))" "$1" "$ROOT"; }
mkdir -p /tmp/osos-npm-cache; rm -rf "$OUT"
sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm \
  -e OSOS_DIST=/osos/$(rel "$DIST") -e OSOS_OUT=/osos/$(rel "$OUT") -e SITE_URL=${SITE_URL:-https://ososcience.duckdns.org} -e FORGE_BASE=${FORGE_BASE:-https://ososcience.duckdns.org/git} \
  -v /tmp/osos-npm-cache:/tmp/.npm -v $ROOT:/osos -w /osos/reader node:22-slim sh -c 'npm ci --no-audit --no-fund >/dev/null && npx astro build 2>&1 | tail -25 && npx pagefind --site /osos/$(rel "$OUT") --glob \"{en,fa}/**/*.html\" 2>&1 | tail -8'"
