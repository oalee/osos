#!/bin/sh
# the video pages (docs/DESIGN-2026-12-12-VIDEO-PAGE.md): /en/video/, /en/video/<id>/ and /fa/video/<id>/ from
# site/projects/video-explanations/videos.yml and the script files. A video that cannot be read is left out and named; it never stops the build.
# ROOT and DIST come from build-sites.sh.
cp "$ROOT/shell/video.css" "$ROOT/shell/video.js" "$DIST/en/_app/"
python3 "$ROOT/tools/video_pages.py" "$DIST" || echo "video pages: some were left out (non-fatal)"
