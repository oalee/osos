#!/bin/sh
# Build the multilingual OSOS site: /en/... and /fa/... with identical paths, / chooses a language.
#
#   English MyST pages in site/  --(po4a + locales/fa PO files)-->  Farsi MyST project  --> mystmd
#
# Steps: 1 refresh generated pages and PO files   2 write English + Farsi work trees
#        3 mystmd build of each (BASE_URL=/en, /fa)   4 merge + post-build (lang/dir/hreflang, switcher)
#        5 provenance, assets, /learn/ redirect   6 version bar + /versions/ in staging, start the staging preview.
# Building does NOT publish: everything is written to site/_build/staging (html/ and variants/), previewed at
# http://127.0.0.1:8094 (local only). The live site changes only when ./publish.sh runs tools/promote_staging.sh
# (privacy gate, commit and push first). A failing build hook makes this script exit 1 and no staging marker is written,
# so a broken staging is never promoted.
#
#   ./build-sites.sh                full build. It is written to staging.new and swapped over staging at the very end (one atomic
#                                   exchange), so the preview is never empty or half-built; a failed build leaves staging as it was.
#   ./build-sites.sh --only shell   fast path (about 30 s): only steps 5b-5d, the build hooks (case, problem, project, doors parts),
#                                   the top bar and the version bar, in place on the existing staging. Refuses when staging has no
#                                   complete base build (.base-ok, written by every full build). A failed hook removes .build-ok.
# OSOS_STAGING=<folder inside this repository, e.g. site/_build/n4-test>: build into/swap that folder instead of site/_build/staging
#   (for tests; the reader step mounts only the repository; no containers are started).
# FORGE_BASE: public base of the read-only Git record used in "history" links (default below).
set -e
# one build at a time: tools/build_version.sh takes the same lock (waits until the other one is done)
OSOS_BUILD_LOCK="${OSOS_BUILD_LOCK:-$(cd "$(dirname "$0")" && pwd)/site/_build/build.lock}"
if [ -z "$OSOS_LOCKED" ]; then mkdir -p "$(dirname "$OSOS_BUILD_LOCK")"; OSOS_LOCKED=1 exec flock -o "$OSOS_BUILD_LOCK" "$0" "$@"; fi
ROOT="$(cd "$(dirname "$0")" && pwd)"
ONLY=""
case "${1:-}" in
  "") ;;
  --only) ONLY="${2:-}"; [ "$ONLY" = shell ] || { echo "usage: build-sites.sh [--only shell]" >&2; exit 2; } ;;
  *) echo "usage: build-sites.sh [--only shell]" >&2; exit 2 ;;
esac
export FORGE_BASE="${FORGE_BASE:-https://ososcience.duckdns.org/git}"
export SITE_URL="${SITE_URL:-https://ososcience.duckdns.org}"   # public origin (hreflang, sitemaps, cross-language links)
FINAL="${OSOS_STAGING:-$ROOT/site/_build/staging}"   # what the preview serves
if [ -n "$ONLY" ]; then STAGE="$FINAL"; else STAGE="$FINAL.new"; fi   # a full build never touches FINAL until the swap at the end
DIST="$STAGE/html"                 # build target (never the live folder site/_build/html, which is a symlink managed by tools/promote_staging.sh)
export OSOS_DIST="$DIST"           # tools/variant_data.py and tools/check_case.py read the api/ files of THIS build (not the previous staging)
VARIANTS="$STAGE/variants"
WORK="$ROOT/site/_build/work"

i18n() { # run a python script in the translation tooling image (po4a, gettext, polib)
  sg docker -c "docker run --rm --user 1000:1000 -e HOME=/tmp -e FORGE_BASE=$FORGE_BASE -e SITE_URL=$SITE_URL -v $ROOT:/osos -w /osos osos-i18n python3 $*"
}
myst() { # work-tree base-url
  sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -e BASE_URL=$2 -v $1:/site -w /site node:22-slim npx -y mystmd build --html"
}

if [ -n "$ONLY" ]; then
  # fast path: needs a complete base build in staging
  [ -f "$STAGE/.base-ok" ] && [ -f "$DIST/en/about-osos/index.html" ] && [ -f "$DIST/en/_app/content.json" ] && [ -f "$DIST/explore/index.html" ] && [ -d "$DIST/_reader" ] || {
    echo "build-sites --only shell: $STAGE has no complete base build (.base-ok); run ./build-sites.sh once without --only." >&2; exit 1; }
  rm -f "$STAGE/.build-ok" "$STAGE/.build-run"      # until this run has finished, staging must not be promoted
  rsync -a --delete --exclude _build /home/al/claude/osos-projects/wlf-propaganda/paper/ "$ROOT/site/projects/wlf-propaganda/"   # case.yml etc. (step 1)
  rsync -a --delete /home/al/claude/osos-projects/wlf-propaganda/study/ "$ROOT/site/projects/wlf-propaganda/study/"   # the study data the project page draws (P5)
else
# 0. tooling image (cached after the first run)
sg docker -c "docker build -q -t osos-i18n $ROOT/i18n" >/dev/null

python3 "$ROOT/tools/ux-lint.py"   # UX rules: no tab-sets, figures with alt+caption, Basics pages short and plain
python3 "$ROOT/tools/check_hardcoding.py" || echo "WARNING: hard-coding ratchet failed (non-fatal for now, see tools/check_hardcoding.py)"   # M0: instance literals in code may only fall

# 0b. idea map: validate site/map/graph.yml against site/decisions.md (exit 1 stops the build), then generate
#     graph.json and the short text page site/idea-map.md (the interactive map is OSOS Explorer, built in step 4c)
python3 "$ROOT/tools/idea_map.py" --check
python3 "$ROOT/tools/idea_map.py"

# 0c. proposals written as records (site/proposals/*.yml): check them and draw their pages before the translation step reads the pages
python3 "$ROOT/tools/proposals.py" check
python3 "$ROOT/tools/proposals.py" render

# 1. project pages come from each project's own repository; PO files follow the English pages
rsync -a --delete --exclude _build /home/al/claude/osos-projects/wlf-propaganda/paper/ "$ROOT/site/projects/wlf-propaganda/"
rsync -a --delete /home/al/claude/osos-projects/wlf-propaganda/study/ "$ROOT/site/projects/wlf-propaganda/study/"   # the study data the project page draws (P5)
i18n i18n/i18n.py update            # new/changed English sentences become untranslated/fuzzy in locales/*
i18n check-translations.py          # statistics page site/translations.md and site/provenance.md
i18n i18n/i18n.py lint              # English -> PO -> English must be lossless

# 2. work trees: English as is, Farsi = English + PO (fallback to English where untranslated or fuzzy)
rm -rf "$WORK"
i18n i18n/i18n.py build
# 2b. review markup (CriticMarkup comments and suggestions from the editor) never reaches public pages: comments removed, pending suggestions rejected
python3 "$ROOT/tools/strip_critic.py" "$WORK/en" "$WORK/fa"

# 3. builds
myst "$WORK/en" /en
myst "$WORK/fa" /fa

# 4. merge under /en and /fa, then fix lang/dir/hreflang and add the language switcher
rm -rf "$STAGE"
mkdir -p "$DIST" "$VARIANTS"
cp -r "$WORK/en/_build/html" "$DIST/en"
cp -r "$WORK/fa/_build/html" "$DIST/fa"
python3 "$ROOT/postbuild.py" "$DIST"

# 4b. machine-readable page data: Git versions of every page, page tree/tabs/records for the page bar, llms.txt
python3 "$ROOT/tools/versions.py" "$DIST"
python3 "$ROOT/tools/nav_json.py" "$DIST"
python3 "$ROOT/tools/llms_txt.py" "$DIST"
# sources read by the MCP server (the container mounts only the built folder, read-only)
mkdir -p "$DIST/mcp-src"
cp "$ROOT/site/decisions.md" "$ROOT/site/levels.yml" "$ROOT/site/idea-map/graph.json" "$DIST/mcp-src/"

# 4c. OSOS Explorer (docs/DESIGN.md section 6a): read-only JSON API from Git, then the Vite + Preact app at /explore/
python3 "$ROOT/tools/api.py" "$DIST"          # api/{graph,projects,records,status}.json; stops the build if a plan step fails the privacy filter
python3 "$ROOT/tools/finances.py" hours || echo "hours estimate failed (non-fatal)"   # K9: one source for hours (head, home, case panel, session list)
python3 "$ROOT/tools/finances.py" tokens || echo "token usage scan failed (non-fatal)"
python3 "$ROOT/tools/finances.py" tasks || echo "per-task costs failed (non-fatal)"
python3 "$ROOT/tools/finances.py" "$DIST"
python3 "$ROOT/tools/people.py" "$DIST"          # after api.py and finances.py
python3 "$ROOT/tools/ideas.py" "$DIST"           # api/graph-views.json: one graph of typed records for the Explorer views (stops the build on an idea without area or sentence)
python3 "$ROOT/tools/discussions.py" --json "$DIST"   # api/discussions.json: the discussion behind each idea, public words only, and the readable log page its steps link to
mkdir -p /tmp/osos-npm-cache
sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v /tmp/osos-npm-cache:/tmp/.npm -v $ROOT/explorer:/app -w /app node:22-slim sh -c 'npm ci --no-audit --no-fund && npm run build'"
rm -rf "$DIST/explore"
cp -r "$ROOT/explorer/dist" "$DIST/explore"

# 4d. OSOS reader (Astro, reader/): the public UI. Renders the MyST JSON of every page (MyST stays the content compiler)
#     plus item pages for graph nodes, into the same /en/<slug>/ URLs; Pagefind indexes it. Pages it overwrites keep
#     their MyST JSON; the MyST HTML theme remains only for pages the reader does not build.
"$ROOT/reader/build.sh" "$DIST" "$ROOT/site/_build/reader-out"
cp -r "$ROOT/site/_build/reader-out/en/." "$DIST/en/"
cp -r "$ROOT/site/_build/reader-out/fa/." "$DIST/fa/"
cp "$ROOT/site/_build/reader-out/404.html" "$DIST/404.html"       # the "not found" page, served by the site server for unknown addresses
python3 "$ROOT/tools/project_pages.py" "$DIST"                   # /en/<project-slug>/ -> that project's page
rm -rf "$DIST/_reader" "$DIST/pagefind"
cp -r "$ROOT/site/_build/reader-out/_reader" "$DIST/_reader"
cp -r "$ROOT/site/_build/reader-out/pagefind" "$DIST/pagefind"
python3 -c "import sys; sys.path.insert(0,'$ROOT'); import postbuild; postbuild.sitemaps('$DIST')"   # sitemaps now include the item pages

# 5. shared static files: assets (font, i18n.js/css), AI provenance prompts, the /learn/ redirect page
# provenance/ is copied verbatim (never rewritten) to /provenance-files/; /provenance/ is only a redirect to the Provenance page
mkdir -p "$DIST/provenance-files" "$DIST/learn"
cp -r "$ROOT/assets" "$DIST/assets"
cp -r "$ROOT/provenance/." "$DIST/provenance-files/"
cp -r "$ROOT/learn/." "$DIST/learn/"
fi   # end of the base build (skipped by --only shell)

# 5b. UX variants for side-by-side comparison (/variants/a|b|c/ and /variants/history/...)
"$ROOT/variants/build.sh" "$VARIANTS"   # fatal (set -e): a failed shell-data check must not ship its content.json (BUGHUNT-01 item 9)

# 5c. explainer videos (rendered locally by video/*/run.sh; media is git-ignored) served at /variants/video/
# only the stems listed in video/publish.txt are copied (an allow-list: Farsi samples and drafts stay off the live site)
mkdir -p "$VARIANTS/video"
grep -vE '^\s*(#|$)' "$ROOT/video/publish.txt" | while read -r stem; do
  for ext in mp4 vtt jpg; do [ -f "$ROOT/video/out/$stem.$ext" ] && cp "$ROOT/video/out/$stem.$ext" "$VARIANTS/video/"; done
done || true

# 5d. the site shell (shell/, was variant A) is the home of /en/: the old reader home moves to /en/about-osos/ (/en/about/ stays the governance page);
#     the shell app lives in /en/_app/ with its content (variants/build.sh wrote content.json + src/); history of ideas under /en/history/
mkdir -p "$DIST/en/about-osos" "$DIST/en/_app"
if [ -z "$ONLY" ]; then   # (on the fast path the move was done by the base build)
mv "$DIST/en/index.html" "$DIST/en/about-osos/index.html"
sed -i "s|rel=\"canonical\" href=\"$SITE_URL/en/\"|rel=\"canonical\" href=\"$SITE_URL/en/about-osos/\"|" "$DIST/en/about-osos/index.html"
fi
cp "$ROOT/shell/index.html" "$DIST/en/index.html"
python3 "$ROOT/tools/home_plots.py" "$DIST/en/index.html" "$DIST/api/finances.json"   # three small plots on the home, from Git, the decisions log and finances.json
python3 "$ROOT/tools/school_anchors.py" "$DIST"   # an id for each of the five schools on the Why-both page
cp "$ROOT/shell/shell.js" "$ROOT/shell/shell.css" "$ROOT/shell/case.js" "$ROOT/shell/say.js" "$DIST/en/_app/"
# the case page (docs/CORE-EXPERIENCE.md T2): story from site/projects/wlf-propaganda/case.yml via content.json
cp "$ROOT/shell/topbar.js" "$DIST/assets/osos-topbar.js"; cat "$ROOT/shell/topbar.css" "$ROOT/shell/look.css" > "$DIST/assets/osos-topbar.css"   # the one top bar of every page
cp "$VARIANTS/content.json" "$DIST/en/_app/content.json"
python3 "$ROOT/tools/variant_data.py" --case-pages "$DIST"   # /en/case/ (list), /en/case/<project>/ for every site/projects/*/case.yml, /fa/case/<project>/ where case.fa.yml exists
rm -rf "$DIST/en/_app/src"; cp -r "$VARIANTS/src" "$DIST/en/_app/src"
"$ROOT/variants/history/build-en.sh" "$DIST/en/history"
# the paper chapters as HTML (math, tables, figures, references) for the shell: reader/src/lib/mdast.mjs on the MyST JSON; figures and KaTeX files go to /en/_app/
PAPER_COMMIT=$(git -C /home/al/claude/osos-projects/wlf-propaganda rev-parse --short HEAD 2>/dev/null || echo unknown)
OSOS_COMMIT=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)
sg docker -c "docker run --rm --user 1000:1000 -e HOME=/tmp -e PAPER_COMMIT=$PAPER_COMMIT -e OSOS_COMMIT=$OSOS_COMMIT -v $ROOT:/osos -v $DIST:/dist -w /osos node:22-slim node tools/shell_docs.mjs /dist /dist/en/_app"
python3 "$ROOT/tools/paper_blocks.py" /home/al/claude/osos-projects/wlf-propaganda/paper "$DIST/en/_app/doc" "$DIST/en/_app"   # paragraph number -> block number for the "Comment in the editor" links
# paper.css / paper.js (stream F) are loaded by the case page; empty files when absent so the page never 404s
for f in paper.css paper.js; do if [ -f "$ROOT/shell/$f" ]; then cp "$ROOT/shell/$f" "$DIST/en/_app/$f"; else : > "$DIST/en/_app/$f"; fi; done
# build hooks: every tools/build_hooks/*.sh runs here with ROOT and DIST exported (after the shell and paper files exist, before the top bar is injected)
export ROOT DIST
HOOK_FAILS=""
for h in "$ROOT"/tools/build_hooks/*.sh; do [ -f "$h" ] || continue; echo "build hook: $h"; sh "$h" || { echo "BUILD HOOK FAILED: $h" >&2; HOOK_FAILS="$HOOK_FAILS $h"; }; done
python3 "$ROOT/tools/site_search.py" "$DIST"
python3 "$ROOT/tools/inject_topbar.py" "$DIST"

# 6. version bar and the /versions/ page in staging (so the preview looks like live); the snapshot itself is taken by
#    tools/promote_staging.sh from what goes live
SNAP_PREVIEW=1 "$ROOT/tools/snapshot.sh" "$DIST"
python3 "$ROOT/tools/dashboard_export.py" "$DIST" || echo "WARNING: dashboard export failed (non-fatal)"   # read-only view of what waits for the steward (V5); live only with dashboard_live in site/versions.yml

# 7. a failed hook means a broken staging: say so, write no marker, exit 1 (publish.sh stops here)
if [ -n "$HOOK_FAILS" ]; then
  echo "BUILD FAILED: these build hooks failed:" >&2; for h in $HOOK_FAILS; do echo "  $h" >&2; done
  echo "staging is incomplete and will not be promoted; fix the hook and build again." >&2
  exit 1
fi
date -u +%Y-%m-%dT%H:%M:%SZ > "$STAGE/.build-ok"   # tools/promote_staging.sh refuses a staging without this marker
# the run this build belongs to (set by publish.sh): promote refuses a staging that another run built (BUGHUNT-01 item 5)
if [ -n "$OSOS_RUN_ID" ]; then printf '%s\n' "$OSOS_RUN_ID" > "$STAGE/.build-run"; else rm -f "$STAGE/.build-run"; fi
if [ -z "$ONLY" ]; then
  date -u +%Y-%m-%dT%H:%M:%SZ > "$STAGE/.base-ok"  # a complete base build: --only shell may reuse it
  # swap: staging.new and staging change places in one atomic exchange (renameat2 RENAME_EXCHANGE); the old build is deleted afterwards
  if [ -d "$FINAL" ]; then
    python3 - "$STAGE" "$FINAL" <<'PY'
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
if libc.renameat2(-100, sys.argv[1].encode(), -100, sys.argv[2].encode(), 2) != 0:   # AT_FDCWD, RENAME_EXCHANGE
    e = ctypes.get_errno(); sys.exit("build: swap failed: " + os.strerror(e))
PY
    rm -rf "$STAGE"
  else mv "$STAGE" "$FINAL"; fi
fi

# 8. site servers: make sure the live one runs (it is NOT restarted or changed here) and start the local staging preview
if [ -n "$OSOS_STAGING" ]; then echo "Built into $FINAL (OSOS_STAGING set: no containers started)"; exit 0; fi
sg docker -c "docker start osos-site" >/dev/null 2>&1 || "$ROOT/deploy/run-site.sh"
# osos-site-preview: (re)created when missing or when it was made before the scratch message box existed (no SAY_PREVIEW=1 in its environment)
if sg docker -c "docker inspect -f '{{.Config.Env}}' osos-site-preview" 2>/dev/null | grep -q "SAY_PREVIEW=1"; then sg docker -c "docker start osos-site-preview" >/dev/null 2>&1 || true
else PREVIEW=1 "$ROOT/deploy/run-site.sh" >/dev/null; fi
"$ROOT/deploy/run-preview-say.sh" >/dev/null || echo "preview message box not started (non-fatal)"   # scratch /say for the preview only
sg docker -c "docker start osos-mcp" >/dev/null 2>&1 || true   # MCP server (deploy/run-mcp.sh); reads the live folder
echo "Staging built: preview at http://127.0.0.1:8094  (the live site is unchanged; only ./publish.sh goes live)"
