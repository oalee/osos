# Custom reader trial (Astro, static, local only)

Status: trial prototype, 2026-12-09. Written by AI (Claude). Not reviewed by a person. Served at http://127.0.0.1:8102 (container `osos-trial-reader`, a plain static file server over `dist/`). Nothing published; `site/`, `explorer/`, `provenance/`, `dashboard/`, Caddy and `trial/mediawiki/` untouched.

## Why Astro
1. Static output with zero JavaScript by default: item pages are plain HTML (good for P-1 on an old phone, for the no-JS rule in UX 5.4 and for Git-as-source), with small scripts only for search and the reader setting.
2. Data loading is ordinary Node code over the existing JSON and Markdown; one `[...id].astro` route generates every item kind from one template.
3. SvelteKit prerender would do the same but ships a client router by default; Astro measured at about 0.6 ms per page.

## What was built (`trial/reader/`)
- **Landing** (`src/pages/index.astro`): goal sentence, large search, example searches, AI-testing status line, four need tiles, "Follow one idea" (democracy, bug, what addresses it, vTaiwan) with a build-time SVG mini map whose nodes link to `/explore/#/map?focus=...`, research-in-the-open (WLF), goal and progress strip (from `status.json`).
- **One item template** (`src/components/ItemPage.astro`, `[...id].astro`) for topic, bug, claim, case study, proposal, project, record (question, problem, idea, decision) and work. 238 real pages.
  - Reader setting button "Reading: Plain" with a panel (Difficulty, Length, Reset). All versions are in the HTML; JS only toggles `hidden`. Remembered in localStorage, shareable as `?reading=standard&length=short` (shows "Shown at Standard, short because the link asked for it. use my setting (...)" and does not overwrite the visitor's setting), Escape closes, only existing versions are offered, fallback to the nearest simpler with a notice, no-JS shows the plain version (and all versions via `<noscript>`).
  - Topics: plain draft / Wikipedia lead / full links plus works about the topic. Records: summary / full (fields and claims). Proposals: summary / section 1 / full text from `site/proposals/*.md`. Others: summary / sources where they exist.
  - Ways-in bar: Read, Map (Explorer focus link), Timeline (dated works and record dates, else placeholder), Arguments (supporting and contradicting claims, else greyed "(0)"), History (Forgejo commits link on the item's source file), Discuss (placeholder "not open yet"). Connections grouped by link type (14 types, 10 rows and a "N more" line). Provenance label on every item, breadcrumb from `broader`, one "Next:" step.
- **Search** (`Search.astro`): MiniSearch over `/search-index.json`, grouped by kind in the UX order, each row with Read / Map / History. Header search on item pages.
- **RTL**: `/fa/topic/propaganda/` is dir=rtl with Farsi chrome and an AI-written Farsi plain version (no existing Farsi item strings exist: the PO files for wiki and proposals are empty, and Farsi is paused under D-021). Labelled "AI draft, not reviewed".

## Build numbers (node:22-slim, this machine, includes `npm`-free `astro build`)
| Items (pages) | Build wall time | `dist` size | `search-index.json` |
|---|---|---|---|
| 238 real (240 pages) | about 1 s build, 2.4 s with container start | 3.9 MB | 63 KB |
| +10,000 synthetic | 7.4 s (8.9 s wall) | 165 MB | 3.8 MB |
| +50,000 | 31 s | 808 MB | |
| +100,000 (measured, not extrapolated) | 62.6 s (67.9 s wall) | 1.6 GB | 37.8 MB |

Linear at about 0.62 ms per page. Synthetic pages are simpler than real ones (about 2 paragraphs, 4 links), so real 100k pages could take 2 to 3 times longer (a few minutes) still. A full rebuild on every change is fine at this size; for incremental publishing, rebuild only changed items or just their lists. Memory was not measured inside the container.

Scale caveats: the single-file MiniSearch index (38 MB at 100k) does not work; use Pagefind (chunked static index) or a search service. Directory count (100k folders, 1.6 GB) needs a CDN or compression; the Explorer map needs the API, not HTML.

## Code size
About 730 lines (data module 235, item template 157, layout and CSS 129, landing 86, search 49, rest small) plus 3 scripts. Dependencies: astro, marked, minisearch, js-yaml.

## Screenshots (`trial/reader/shots/`, 1280 and 375 px, Playwright 1.49 noble)
`landing-*`, `landing-search-*`, `topic-plain-*`, `topic-panel-*`, `topic-expert-*` (plain switched to expert), `topic-link-standard-short-*`, `bug-*`, `proposal-*`, `proposal-standard-*`, `record-*`, `farsi-*`, `farsi-panel-*`. Script: `scripts/shots.mjs`. No horizontal overflow at 375 px on any page; no console errors; the setting survived a reload; `?reading=` link behaved as specified.

## Critique against UX.md acceptance checks (honest)
Works:
- Item page first screen: title, setting, then plain text immediately, with one status line after it (US-01 mostly; the pill sits below the text, not directly under the first sentence). Phone layout reads well (P-1 test untested with people).
- One search with results grouped by kind and ways-in per row (US-02..04). Landing section order follows 10.2.
- Reader setting rules 1 to 5, 7 (degrades to plain), 8 partly (button with aria-expanded, Escape; focus-return and a live region are present for the notice only; not audited), 9 (caption per version), 10 (one item, all versions).

Weak or missing:
- Landing is longer than "five phone screens"? It is about five; but the header hides Start here / Explore / Progress / Records at 375 px with no menu button (only Take part), a real gap.
- "Reading" panel opens as an absolute box; at 375 px it works but was only visually checked for Farsi/topic, not with a screen reader. "More detail on this" in-text control (rule 6) not built. "Version" button just links to Forgejo history (no version picker).
- Nav targets (Start here, Progress, Records, Take part) point at the live site; `/explore/` is relative and 404s locally (the Explorer is not part of this trial). Records have no list or search-facet page; search has no results page or facets; no `<noscript>` search.
- Farsi: layout mirrors correctly (header, button, ways-in, timeline border, bidi inside mixed lines). English-only parts (connections, status pill, "Next" button) are inside `lang=en dir=ltr` islands, which is honest but looks mixed. Farsi text is my draft, unreviewed.
- The "follow one idea" chain is hard-coded; vTaiwan summary is cut at 150 characters. Mini map labels overlap a little. Search snippets cut mid-sentence. Bug and claim pages show only one version (the data has only a summary) so the setting there is nearly empty, which is correct per "only what exists" but shows how thin the plain/expert content is outside topics.
- Markdown proposals pass through `marked` with regex link rewriting; MyST directives and cross-references are not supported (the current three proposals happen to be plain Markdown).

## Editing and pairing
This option has no browser editing at all. Every change is a Git commit to Markdown, YAML or JSON followed by a rebuild. Pairings:
- **With MediaWiki:** MediaWiki owns text editing of topic and proposal bodies; a job exports pages to Markdown/JSON in Git (or the reader reads MediaWiki's API at build time), and the reader renders the read side, the setting, the map and the arguments. Needs a defined mapping (page title to item id, plain/standard/expert as sections or subpages) and a one-way flow to avoid two sources of truth.
- **With the collaborative editor (Fidus Writer):** editor saves to Git as Markdown/HTML (US-31), the reader builds from Git. This fits "Git is the record" best. The reader would also host the "Report an error" form endpoint (not built).

## Maintenance burden
Everything is ours: template, setting widget, search, link rewriting, RTL, accessibility, the upgrade path of Astro and Vite. It is small (700 lines) now, but the item kinds, difficulties and views in UX.md are a product's worth of work (Explorer views as components, timeline, arguments, i18n, no-JS variants as server-built links, results page, moderation). One maintainer can carry it only if it replaces some existing glue (the MyST item generation) rather than adding to it.

## Recommendation
Use a custom reader as the read side (item pages, setting, landing, views), because the setting-in-place, connections by link type, ways-in bar and Git-as-record fit directly and the build scales linearly to 100k pages in about one to three minutes. Do not use it alone for editing: pair it with whichever editing layer wins (collaborative editor into Git first, MediaWiki only if browser editing by many strangers is needed). Before committing: replace MiniSearch with Pagefind, add a mobile menu, build the in-text "More detail" control and server-built difficulty variants for no-JS, and test the reader setting with P-1 and P-2 (T3 and the 20-second switch test).

## Run
`scripts/dk.sh npm install`; `scripts/bench.sh 0` builds (use `SYNTH=N` for fake items); `scripts/serve.sh` serves on 127.0.0.1:8102 (restart after each build, since the build replaces `dist/`); `scripts/shots.mjs` is run in the Playwright image with `--network host`.

## Update 2026-12-10: promoted to the public site
The author chose this reader over the MyST book theme. The production version lives in `/reader/` (copied from this trial, not moved; this folder stays as the historical trial). It renders the MyST JSON of every page, adds Pagefind search, a mobile menu, light/dark, a language switch beside the title and a Versions menu. See `reader/README` section in `docs` once documented, and `build-sites.sh` step 4d.
