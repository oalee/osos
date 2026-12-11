#!/bin/sh
# Build the osos-mcp image and (re)start the read-only MCP container on 127.0.0.1:${MCP_PORT:-8093}.
# An existing container is renamed aside and stopped (no rm), then the new one starts.
set -e
PORT="${MCP_PORT:-8093}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D() { sg docker -c "$*"; }

D "docker build -q -t osos-mcp $ROOT/mcp" >/dev/null
# the docker bridge gateway is the peer address Caddy appears as through the port mapping; trust its X-Forwarded-For
GW="$(D "docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}'" 2>/dev/null || echo 172.17.0.1)"

if D "docker inspect --type container osos-mcp" >/dev/null 2>&1; then
  OLD="osos-mcp-old-$(date +%s)"
  D "docker stop osos-mcp" >/dev/null || true
  D "docker rename osos-mcp $OLD"
fi

# html is a symlink to the live release (tools/promote_staging.sh): mount the parent folder so a swap is seen
D "docker run -d --name osos-mcp --restart unless-stopped \
  -p 127.0.0.1:$PORT:8000 \
  --read-only --tmpfs /tmp:size=8m --cap-drop ALL --security-opt no-new-privileges --user 10001:10001 \
  --memory 256m --pids-limit 64 \
  -e TRUSTED_PROXIES=127.0.0.1,::1,$GW \
  -e DATA_DIR=/build/html -v $ROOT/site/_build:/build:ro \
  osos-mcp"
echo "osos-mcp running on http://127.0.0.1:$PORT/mcp"
