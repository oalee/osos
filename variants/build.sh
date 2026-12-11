#!/bin/sh
# Builds the site variants into site/_build/staging/variants/ (static files, no dependencies).
# Called from the main build later. Usage: variants/build.sh [OUT_DIR]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
out=${1:-$root/site/_build/staging/variants}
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
# archive banner: these variants became the site (shell/ is the home of /en/)
banner='<div role="note" style="background:#fff3cd;color:#3d2e00;border-bottom:1px solid #d8b84a;padding:8px 14px;font:15px/1.4 system-ui,sans-serif;position:relative;z-index:50">This became the site — see <a href="/en/" style="color:#1f4f7a">/en/</a>. This copy is kept as an archive and no longer changes.</div>'
for f in "$out"/a/index.html "$out"/b/index.html "$out"/c/index.html "$out"/history/index.html "$out"/history/*/index.html; do
  [ -f "$f" ] && ! grep -q "This became the site" "$f" && python3 - "$f" "$banner" <<'PY'
import sys
p, b = sys.argv[1], sys.argv[2]
s = open(p, encoding="utf-8").read()
open(p, "w", encoding="utf-8").write(s.replace("<body>", "<body>" + b, 1))
PY
done
