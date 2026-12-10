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
  [ "$name" = history ] && continue
  [ -f "$d/index.html" ] || continue
  rm -rf "${out:?}/${name:?}"
  cp -R "$d" "$out/$name"
  echo "variant $name -> $out/$name"
done
# poster frame for the explainer video (the mp4 itself is copied by build-sites.sh)
mp4="$root/video/out/p4-best-en.mp4"
if [ -f "$mp4" ] && command -v ffmpeg >/dev/null 2>&1; then
  mkdir -p "$out/video"
  ffmpeg -v error -y -ss 12 -i "$mp4" -frames:v 1 -vf scale=960:-1 "$out/video/p4-best-en.jpg" || true
fi
[ -x "$here/history/build.sh" ] && "$here/history/build.sh" "$out/history"
