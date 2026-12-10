#!/bin/sh
# Builds the site variants into site/_build/variants/ (static files, no dependencies).
# Called from the main build later. Usage: variants/build.sh [OUT_DIR]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
out=${1:-$root/site/_build/variants}
mkdir -p "$out"
python3 "$root/tools/variant_data.py" --check "$out/content.json"
for d in "$here"/*/; do
  name=$(basename "$d")
  [ -f "$d/index.html" ] || continue
  rm -rf "${out:?}/${name:?}"
  cp -R "$d" "$out/$name"
  echo "variant $name -> $out/$name"
done
