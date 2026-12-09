#!/bin/sh
# run a command in node:22-slim with the reader dir mounted (ROOT = osos repo, read-only)
exec sg docker -c "docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -e SYNTH=\${SYNTH:-0} -e OSOS_ROOT=/osos -v /home/al/claude/osos:/osos:ro -v /home/al/claude/osos/trial/reader:/app -w /app node:22-slim $*"
