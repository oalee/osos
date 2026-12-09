---
timestamp: 2026-12-09T22:44:25
kind: task
description: Custom reader trial
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Trial: a custom reader for the OSOS wiki layer (local only), in parallel with a MediaWiki trial run by another worker (don't touch trial/mediawiki/ or port 8101). Repo <repo>. READ docs/platform-options.md (custom reader option), docs/UX.md (item page with "ways in" bar, reader setting "Reading: Plain ▾" with difficulty + length, landing wireframe; personas P-1, P-3), docs/DESIGN.md (sections 0, 1a, 4a, 5a, 5b, 6a, 9), and the data: site/_build/html/api/*.json, site/map/graph.yml, site/wiki/*.md, site/decisions.md. Put everything in <repo>/trial/reader/. Docker via sg docker -c (node:22-slim); serve on <local service> only (container osos-trial-reader). Do NOT publish, do NOT touch site/, explorer/, provenance/, dashboard/, Caddy.

BUILD a minimal but polished prototype (Astro or SvelteKit static build — pick one and justify in 3 lines) over the existing JSON/Git data:
1. Landing page per the UX wireframe: goal sentence, big global search across all items (client-side index, e.g. MiniSearch/Pagefind), four entry-by-need tiles, "follow one idea" linear path (democracy → bug → what addresses it → Taiwan), live small map preview linking to /explore/, research-in-the-open (WLF paper), goal & progress strip.
2. ONE item page template for every item kind (topic, bug, claim, case study, proposal, project, record, work): title, plain summary, the reader setting (difficulty: plain / standard / expert; length: short / full) switching content IN PLACE (for topics use: plain draft / Wikipedia lead / full links; for records: summary / full), remembered (localStorage) and shareable (?reading=...), never a gate; a "ways in" bar: Read · Map (Explorer focus link) · Timeline (placeholder if no data) · Arguments (claims supporting/contradicting) · History (Forgejo history link) · Discuss (placeholder "not open yet"); connections grouped by link type; provenance label (AI draft / reviewed).
3. Generate pages for all graph nodes (~240) to test build time; measure build time and extrapolate to 100k with a synthetic run (e.g. 10k fake items) — report numbers.
4. RTL check: one Farsi item page (use existing Farsi strings if any; else AI-draft labelled) rendering right-to-left correctly.
5. Screenshots (Playwright mcr.microsoft.com/playwright:v1.49.0-noble, --network host) at 1280 and 375 px: landing, a topic page (propaganda) with reader setting switched plain → expert, a bug page, a proposal page, Farsi page. View them and critique honestly against UX.md acceptance checks.
6. Write trial/reader/REPORT.md: what worked, build times, code size, what editing would need (this option has no browser editing — how it would pair with MediaWiki or the collaborative editor), maintenance burden, recommendation. Report back a short summary with screenshot paths.
