---
timestamp: 2026-12-09T20:31:43
kind: task
description: W7b: map layout and UX polish
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

W7b polish for OSOS. Repo <repo>. READ docs/DESIGN.md (sections 6a, 9). ENGLISH ONLY. Build ./build-sites.sh; publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, docs/DESIGN.md, locales/. Docker via sg docker -c (node:22-slim builds; Playwright mcr.microsoft.com/playwright:v1.49.0-noble with --network host, launch chromium with args ['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']).

The coordinator (Opus) reviewed the live Explorer map (https://ososcience.duckdns.org/explore/#/map) at 1280px. Problems:
1. Projects are clumped in the middle with overlapping labels; records float in disconnected clusters; ~20 records sit as isolated dots in a grid with no meaning.
2. It does not answer "what belongs to what".
FIX (explorer/src: layout, GraphCanvas, MapView): every record has a scope (project). Draw an implicit, lighter "belongs to" edge from each record to its project (toggleable "Show project membership", on by default), so nothing is isolated. Layout: projects as large hubs placed apart (e.g. on a circle or by their depends-on/supports relations), each project's records arranged around their hub (ForceAtlas2 seeded from these positions with linLogMode/gravity tuned, then noverlap), typed record–record links drawn on top. Labels: always show project labels (no overlap — use noverlap with label-size-aware margins); record labels show ID + short title on hover/zoom. Initial camera fits all nodes with padding. Mobile 375px: hub labels readable; touch drag on a node moves the node (sigma touch events); bottom sheet ≤40% height with a drag handle/close.
Also wiki polish (site, assets/i18n.css, check-translations/postbuild where the elements come from):
 a. The "Testing phase" admonition: make it a compact one-line notice (small, muted, not an admonition box) so each page's first sentence is above the fold on a 375px phone.
 b. Home cards (site/index.md): card titles bold and slightly larger; "Start with the basics" visually primary (accent border or background).
 c. Duplicate "Next": keep the theme's prev/next footer; remove in-text "Next:" lines only where they point to the same page as the theme's next (check per Basics page; if the theme next differs, keep the in-text one and say so in the report).
 d. Provenance footer: one small line, muted, not italic block.
 e. The footer on /idea-map shows "prompt record pending" — fix the generator so the footer resolves the real prompt file.
ACCEPTANCE (paste): build passes; Playwright at 1280 and 375: /explore/#/map — screenshot; compute via sigma API or DOM that no project label boxes overlap and every record node has ≥1 edge when membership is on; search D-014 still opens its panel; /en/ and /en/what-is-science/ at 375px: first paragraph's top y < viewport height (900) — paste the number; pageerror empty. VIEW the screenshots and critique honestly; iterate until the map reads well. click-test --broken 0. Publish. Report with the final screenshot paths.
