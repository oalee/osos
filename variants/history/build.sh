#!/bin/sh
# Builds variants/history/{story,river,tree} into site/_build/variants/history/. Usage: variants/history/build.sh [OUT_DIR]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$(dirname "$here")")
out=${1:-$root/site/_build/variants/history}
rm -rf "${out:?}"; mkdir -p "$out"
cp -R "$here"/story "$here"/river "$here"/tree "$here"/common.css "$here"/common.js "$out"/
python3 "$here/build_data.py" "$out/data.json"
cp "$here/index.html" "$out/index.html"
echo "history -> $out"
