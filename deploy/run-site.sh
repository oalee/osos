#!/bin/sh
# (Re)start the OSOS site server: a Caddy container (host network, listens only on 127.0.0.1:8091) with read-only mounts (deploy/site.Caddyfile).
# An existing container is renamed aside and STOPPED, never removed. TEST_PORT=8092 starts a trial container
# named osos-site-new instead, without touching the live one. PREVIEW=1 starts osos-site-preview: the same routes on
# 127.0.0.1:${PREVIEW_PORT:-8094}, serving site/_build/staging (what build-sites.sh just built); local only, never public.
# The preview (and only the preview) forwards /say to a scratch message service with its own queue (deploy/run-preview-say.sh,
# 127.0.0.1:${SAY_PREVIEW_PORT:-8141}); the live site's /say stays closed. STAGING_DIR=<folder> serves another build folder
# (html/ and variants/ inside) as /srv/_build/staging, for tests.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D() { sg docker -c "$*"; }
mkdir -p "$ROOT/site/_build/snapshots" "$ROOT/site/_build/staging/html"
if [ -n "$PREVIEW" ]; then NAME=${PREVIEW_NAME:-osos-site-preview}; PORTENV="-e SITE_PORT=${PREVIEW_PORT:-8094} -e SAY_PREVIEW=1 -e SAY_PORT=${SAY_PREVIEW_PORT:-8141} -e SITE_HTML=staging/html -e SITE_VARIANTS=staging/variants"; D "docker rm -f $NAME" >/dev/null 2>&1 || true
elif [ -n "$TEST_PORT" ]; then NAME=osos-site-new; PORTENV="-e SITE_PORT=$TEST_PORT"; D "docker rm -f osos-site-new" >/dev/null 2>&1 || true
else NAME=osos-site; PORTENV=""; fi
if [ -z "$TEST_PORT" ] && [ -z "$PREVIEW" ] && D "docker inspect --type container osos-site" >/dev/null 2>&1; then
  if [ "$(D "docker inspect -f '{{.Config.Image}}' osos-site")" != "caddy:2-alpine" ]; then
    OLD="osos-site-old-$(date +%s)"; D "docker stop osos-site" >/dev/null; D "docker rename osos-site $OLD"; echo "old container kept stopped as $OLD"
  else D "docker rm -f osos-site" >/dev/null; fi
fi
EXTRA=""; [ -n "$STAGING_DIR" ] && EXTRA="-v $STAGING_DIR:/srv/_build/staging:ro"
D "docker run -d --name $NAME --restart unless-stopped --network host $PORTENV \
  -v $ROOT/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro -v $ROOT/site/_build:/srv/_build:ro $EXTRA caddy:2-alpine"
