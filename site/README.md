# OSOS education site

English MyST Markdown (mystmd) pages are the source. Farsi is generated from them plus gettext PO files in
`../locales/fa/` (see `../docs/TRANSLATING.md`). Build everything with `../build-sites.sh` (Docker only):
it writes `_build/staging/html/en/...` and `_build/staging/html/fa/...` with identical paths, and `/` chooses a language.

Building does not publish. Staging is previewed at http://127.0.0.1:8094 (container `osos-site-preview`, local only, same routes
as the live site; `deploy/run-site.sh` with `PREVIEW=1`). The live site (`osos-site`, `127.0.0.1:8091`, served from `_build/html`, a
symlink to `_build/live/html`) changes only when `../publish.sh` runs `../tools/promote_staging.sh`: it copies staging to
`_build/releases/<time>/`, takes the snapshot of exactly that, and flips the `live` symlink atomically (no downtime). A failing build
hook makes the build exit 1 and no marker is written, so a broken staging cannot be promoted.
