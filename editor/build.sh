#!/bin/sh
# Bundle the browser code (CodeMirror 6 + Tiptap) into static/app.js. Needs Node; uses the Playwright image when `node` is missing.
# static/app.js is NOT committed (it is in .gitignore): run this script after every checkout and before every deploy; the server itself then needs only Python 3 and git.
cd "$(dirname "$0")"
if command -v npm >/dev/null 2>&1; then npm install --no-audit --no-fund && npm run build
else
  sg docker -c "docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/w -w /w mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm install --no-audit --no-fund && npm run build'"
fi
