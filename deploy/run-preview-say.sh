#!/bin/sh
# Scratch message service for the PREVIEW (127.0.0.1:8094) only: say/server.py on 127.0.0.1:${SAY_PREVIEW_PORT:-8141}
# with its OWN queue file (default site/_build/say-scratch/pending.jsonl, git-ignored), never the real queue
# /home/al/claude/osos-say/pending.jsonl. Does nothing when it already answers. The preview Caddy forwards /say to it
# (deploy/site.Caddyfile, SAY_PREVIEW=1); the live site does not. Env: SAY_PREVIEW_PORT, SAY_SCRATCH_QUEUE.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${SAY_PREVIEW_PORT:-8141}"
Q="${SAY_SCRATCH_QUEUE:-$ROOT/site/_build/say-scratch/pending.jsonl}"
case "$Q" in /home/al/claude/osos-say/*) echo "run-preview-say: refusing the real queue" >&2; exit 1;; esac
if curl -fs "http://127.0.0.1:$PORT/say" >/dev/null 2>&1; then echo "preview say already on $PORT (queue $Q)"; exit 0; fi
mkdir -p "$(dirname "$Q")"
setsid nohup python3 "$ROOT/say/server.py" --port "$PORT" --pending "$Q" --site preview >"$(dirname "$Q")/server.log" 2>&1 </dev/null &
sleep 1
curl -fs "http://127.0.0.1:$PORT/say" >/dev/null && echo "preview say on 127.0.0.1:$PORT, queue $Q"
