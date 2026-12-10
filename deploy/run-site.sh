#!/bin/sh
# (Re)start the OSOS site server: a Caddy container (host network, listens only on 127.0.0.1:8091) with read-only mounts (deploy/site.Caddyfile).
# An existing container is renamed aside and STOPPED, never removed. TEST_PORT=8092 starts a trial container
# named osos-site-new instead, without touching the live one.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D() { sg docker -c "$*"; }
mkdir -p "$ROOT/site/_build/snapshots"
if [ -n "$TEST_PORT" ]; then NAME=osos-site-new; PORTENV="-e SITE_PORT=$TEST_PORT"; D "docker rm -f osos-site-new" >/dev/null 2>&1 || true
else NAME=osos-site; PORTENV=""; fi
if [ -z "$TEST_PORT" ] && D "docker inspect --type container osos-site" >/dev/null 2>&1; then
  if [ "$(D "docker inspect -f '{{.Config.Image}}' osos-site")" != "caddy:2-alpine" ]; then
    OLD="osos-site-old-$(date +%s)"; D "docker stop osos-site" >/dev/null; D "docker rename osos-site $OLD"; echo "old container kept stopped as $OLD"
  else D "docker rm -f osos-site" >/dev/null; fi
fi
D "docker run -d --name $NAME --restart unless-stopped --network host $PORTENV \
  -v $ROOT/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro -v $ROOT/site/_build:/srv/_build:ro caddy:2-alpine"
