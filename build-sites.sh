#!/bin/sh
# Build the English site and the Farsi site, merge them, restart the preview.
# English: http://127.0.0.1:8091/   Farsi: http://127.0.0.1:8091/fa/
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
build() { # dir [extra docker args]
  d="$1"; shift
  sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm $* -v $d:/site -w /site node:22-slim npx -y mystmd build --html"
}
# 1. translation status and provenance pages
# Project pages come from each project's own repository (single source of truth).
rsync -a --delete --exclude _build /home/al/claude/osos-projects/wlf-propaganda/paper/ "$ROOT/site/projects/wlf-propaganda/"
python3 "$ROOT/check-translations.py"
# 2. builds
build "$ROOT/site"
build "$ROOT/site-fa" "-e BASE_URL=/fa"
# 3. merge: Farsi under /fa, provenance prompts as static files
rm -rf "$ROOT/site/_build/html/fa" "$ROOT/site/_build/html/provenance"
cp -r "$ROOT/site-fa/_build/html" "$ROOT/site/_build/html/fa"
mkdir -p "$ROOT/site/_build/html/provenance"
cp -r "$ROOT/provenance/." "$ROOT/site/_build/html/provenance/"
# 4. restart preview
sg docker -c "docker restart osos-site"
