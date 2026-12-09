#!/bin/sh
sg docker -c "docker rm -f osos-trial-reader >/dev/null 2>&1; docker run -d --name osos-trial-reader --restart unless-stopped -p 127.0.0.1:8102:8000 -v /home/al/claude/osos/trial/reader/dist:/srv:ro -w /srv python:3.12-slim python -m http.server 8000 --bind 0.0.0.0"
