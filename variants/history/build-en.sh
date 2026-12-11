#!/bin/sh
# The history of ideas inside the site: /en/history/ (hub), /en/history/propaganda/ (the story), /en/history/river/, /en/history/tree/.
# Same files as the archive in /variants/history/, with the story renamed and links pointing into /en/. Usage: build-en.sh OUT_DIR
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$(dirname "$here")")
out=${1:?output dir}
rm -rf "${out:?}"; mkdir -p "$out"
cp -R "$here"/story "$out"/propaganda
cp -R "$here"/river "$here"/tree "$here"/common.css "$here"/common.js "$out"/
python3 "$here/build_data.py" "$out/data.json"
cp "$here/index.html" "$out/index.html"
sed -i 's|\["story", "story", "Story"\]|["propaganda", "story", "Story"]|; s|https://ososcience.duckdns.org/en/wiki-propaganda/|/en/wiki-propaganda/|; s|"current site"|"plain page on propaganda"|; s|href: "../"}, "OSOS · History of ideas"|href: "../"}, "OSOS · History of ideas"|' "$out/common.js"
sed -i 's|H.chrome("story"|H.chrome("propaganda"|' "$out/propaganda/story.js"
sed -i 's|href="story/"|href="propaganda/"|; s|<title>How ideas about propaganda developed (OSOS history variants)</title>|<title>How ideas about propaganda developed (OSOS)</title>|' "$out/index.html"
sed -i 's|https://ososcience.duckdns.org/en/|/en/|g' "$out"/*/index.html "$out/index.html"
sed -i "s#<meta name=\"robots\" content=\"noindex, nofollow\">##" "$out"/index.html "$out"/*/index.html
# "Part of: <Project>" in the top bar of every history page (the history belongs to the WLF project; its home is /en/projects/<slug>/)
sed -i 's|<script src="\(\.\./\)\?common.js"></script>|<script>window.OSOS_PART_OF={href:"/en/projects/wlf-propaganda/",title:"WLF propaganda"}</script>&|' "$out"/index.html "$out"/*/index.html
# the family tree is not part of the public chain (it stays in the archive /variants/history/)
sed -i 's|var NAV = \[\["story", "story", "Story"\], \["river", "river", "river"\], \["tree", "family tree", "family tree"\]\];|var NAV = [["story", "story", "Story"], ["river", "river", "river"]];|' "$out/common.js"
sed -i 's| <a class="btn" href="tree/">Family tree of works</a>||' "$out/index.html"
rm -rf "$out/tree"
echo "history (site) -> $out"
