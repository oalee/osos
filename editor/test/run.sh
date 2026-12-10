#!/bin/sh
# usage: test/run.sh roundtrip.js   (runs a Playwright script from this folder in the Playwright image; shots go to dev/shots)
D="$(cd "$(dirname "$0")" && pwd)"; SH="$(cd "$D/../../dev/shots" && pwd)"
sg docker -c "docker run --rm --network host -v $D:/out -v $SH:/shots -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /out/$1 . && node $1'"
