#!/bin/sh
# (Re)start the OSOS site server: a Caddy container (host network, listens only on 127.0.0.1:8091) with read-only mounts (deploy/site.Caddyfile).
# An existing container is renamed aside and STOPPED, never removed. TEST_PORT=8092 starts a trial container
# named osos-site-new instead, without touching the live one. PREVIEW=1 starts osos-site-preview: the same routes on
# 127.0.0.1:${PREVIEW_PORT:-8094}, serving site/_build/staging (what build-sites.sh just built); local only, never public.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D() { sg docker -c "$*"; }
mkdir -p "$ROOT/site/_build/snapshots" "$ROOT/site/_build/staging/html"
if [ -n "$PREVIEW" ]; then NAME=osos-site-preview; PORTENV="-e SITE_PORT=${PREVIEW_PORT:-8094} -e SITE_HTML=staging/html -e SITE_VARIANTS=staging/variants"; D "docker rm -f osos-site-preview" >/dev/null 2>&1 || true
elif [ -n "$TEST_PORT" ]; then NAME=osos-site-new; PORTENV="-e SITE_PORT=$TEST_PORT"; D "docker rm -f osos-site-new" >/dev/null 2>&1 || true
else NAME=osos-site; PORTENV=""; fi
if [ -z "$TEST_PORT" ] && [ -z "$PREVIEW" ] && D "docker inspect --type container osos-site" >/dev/null 2>&1; then
  if [ "$(D "docker inspect -f '{{.Config.Image}}' osos-site")" != "caddy:2-alpine" ]; then
    OLD="osos-site-old-$(date +%s)"; D "docker stop osos-site" >/dev/null; D "docker rename osos-site $OLD"; echo "old container kept stopped as $OLD"
  else D "docker rm -f osos-site" >/dev/null; fi
fi
D "docker run -d --name $NAME --restart unless-stopped --network host $PORTENV \
  -v $ROOT/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro -v $ROOT/site/_build:/srv/_build:ro caddy:2-alpine"
