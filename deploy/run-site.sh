#!/bin/sh
# (Re)start the OSOS site server: a Caddy container (host network, listens only on 127.0.0.1:8091) with read-only mounts (deploy/site.Caddyfile).
# An existing container is renamed aside and STOPPED, never removed. TEST_PORT=8092 starts a trial container
# named osos-site-new instead, without touching the live one. PREVIEW=1 requires OSOS_ISOLATED_PREVIEW=1.
# Its only upstream is the scratch Unix socket. Mount staging and scratch read-only.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D() { sg docker -c "$*"; }
if [ -n "${PREVIEW:-}" ]; then
  [ "${OSOS_ISOLATED_PREVIEW:-}" = 1 ] || exit 1
  "$ROOT/deploy/run-preview-say.sh"
  D "docker rm -f osos-site-preview" >/dev/null 2>&1 || true
  D "docker run -d --name osos-site-preview --network host --read-only --tmpfs /config --tmpfs /data \
    -v $ROOT/deploy/preview.Caddyfile:/etc/caddy/Caddyfile:ro \
    -v $ROOT/site/_build/say-preview-private:/scratch:ro \
    -v $ROOT/site/_build/staging:/staging:ro caddy:2-alpine"
  exit 0
fi
mkdir -p "$ROOT/site/_build/snapshots" "$ROOT/site/_build/staging/html"
if [ -n "$TEST_PORT" ]; then NAME=osos-site-new; PORTENV="-e SITE_PORT=$TEST_PORT"; D "docker rm -f osos-site-new" >/dev/null 2>&1 || true
else NAME=osos-site; PORTENV=""; fi
if [ -z "$TEST_PORT" ] && [ -z "$PREVIEW" ] && D "docker inspect --type container osos-site" >/dev/null 2>&1; then
  if [ "$(D "docker inspect -f '{{.Config.Image}}' osos-site")" != "caddy:2-alpine" ]; then
    OLD="osos-site-old-$(date +%s)"; D "docker stop osos-site" >/dev/null; D "docker rename osos-site $OLD"; echo "old container kept stopped as $OLD"
  else D "docker rm -f osos-site" >/dev/null; fi
fi
EXTRA=""; [ -n "$STAGING_DIR" ] && EXTRA="-v $STAGING_DIR:/srv/_build/staging:ro"
if [ "${OSOS_VISITS:-0}" = 1 ]; then
  EXTRA="$EXTRA -e SITE_VISITS=visits.caddy -v $ROOT/deploy/visits.caddy:/etc/caddy/visits.caddy:ro --tmpfs /visits:rw,noexec,nosuid,nodev,size=32m,mode=0700"
fi
D "docker run -d --name $NAME --restart unless-stopped --network host $PORTENV \
  -v $ROOT/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro -v $ROOT/site/_build:/srv/_build:ro $EXTRA caddy:2-alpine"
