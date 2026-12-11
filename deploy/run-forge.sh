#!/bin/sh
# (Re)start the OSOS Git host: Forgejo in the container osos-forge, on 127.0.0.1:3001 only, data in the named volume
# osos-forge-data (repositories, SQLite database, settings, custom templates). Public only as /git/ behind Caddy (deploy/go-live.sh).
# The image tag is pinned here; never "latest" and never a bare major tag. To upgrade: read docs/FORGEJO-UPGRADE-2026-12-11.md
# (backup first, rollback steps), then   FORGE_TAG=<new exact version> deploy/run-forge.sh   and, when the checks pass, change
# the default below and commit. Forgejo migrates the database on start and refuses to start on a database newer than itself,
# so going back to an older tag needs the volume restored from the copy made before the upgrade.
# An existing container with another image is stopped and renamed aside (osos-forge-old-<its version>), never removed here.
set -e
TAG="${FORGE_TAG:-15.0.13}"
IMAGE="codeberg.org/forgejo/forgejo:$TAG"
NAME=osos-forge
case "$TAG" in latest|""|[0-9]|[0-9][0-9]) echo "pin an exact version (for example 15.0.13), not '$TAG'" >&2; exit 1;; esac
docker pull -q "$IMAGE" >/dev/null
if docker inspect --type container "$NAME" >/dev/null 2>&1; then
  if [ "$(docker inspect -f '{{.Config.Image}}' "$NAME")" = "$IMAGE" ]; then docker start "$NAME" >/dev/null; echo "$NAME already runs $IMAGE"; exit 0; fi
  # queues hold serialized data that is not guaranteed to be readable by another version: empty them first
  docker exec -u git "$NAME" forgejo manager flush-queues >/dev/null 2>&1 || true
  OLDV="$(docker inspect -f '{{index .Config.Labels "org.opencontainers.image.version"}}' "$NAME" 2>/dev/null || date +%s)"
  docker stop -t 60 "$NAME" >/dev/null
  docker rm -f "$NAME-old-$OLDV" >/dev/null 2>&1 || true
  docker rename "$NAME" "$NAME-old-$OLDV"; docker update --restart no "$NAME-old-$OLDV" >/dev/null
  echo "old container kept stopped as $NAME-old-$OLDV"
fi
docker run -d --name "$NAME" --restart unless-stopped -p 127.0.0.1:3001:3000 -v osos-forge-data:/data \
  -e USER_UID=1000 -e USER_GID=1000 \
  -e FORGEJO__database__DB_TYPE=sqlite3 \
  -e FORGEJO__security__INSTALL_LOCK=true \
  -e FORGEJO__server__ROOT_URL=https://ososcience.duckdns.org/git/ \
  -e FORGEJO__server__DISABLE_SSH=true -e FORGEJO__server__START_SSH_SERVER=false \
  -e FORGEJO__service__DISABLE_REGISTRATION=true -e FORGEJO__service__REQUIRE_SIGNIN_VIEW=false \
  "$IMAGE" >/dev/null
i=0; until curl -sf http://127.0.0.1:3001/api/v1/version; do i=$((i+1)); [ $i -lt 120 ] || { echo "Forgejo did not answer in 120 s: docker logs $NAME" >&2; exit 1; }; sleep 1; done; echo
