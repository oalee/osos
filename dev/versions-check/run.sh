#!/bin/sh
# usage: run.sh script.js   (runs it with Playwright in a container on the host network; screenshots go to dev/shots/2026-12-13/versions)
D="$(cd "$(dirname "$0")" && pwd)"; OUT="$D/../shots/2026-12-13/versions"; mkdir -p "$OUT"
sg docker -c "docker run --rm --network host -v $D:/w -v $OUT:/out -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /w/$1 x.js && node x.js'"
