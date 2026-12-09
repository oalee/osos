---
timestamp: 2026-12-09T23:02:54
kind: task
description: M1 finish + light/dark audit
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Finish UX migration M1 and do the light/dark theme audit for OSOS. Repo <repo>. READ docs/UX.md §12 (M1) and docs/DESIGN.md (binding; rule 13 "Light and dark, always both", rule 9 list). ENGLISH ONLY (don't touch locales/). Build ./build-sites.sh; publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, docs/, trial/, site/map/graph.yml, site/decisions.md, site/explorations.md. Playwright: mcr.microsoft.com/playwright:v1.49.0-noble, --network host; for the Explorer add chromium args ['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']; emulate colorScheme 'light' and 'dark'.

M1 remainder:
1. Testing notice: one short status line placed AFTER the first sentence/paragraph of each page (not above it), small and muted — change where it is injected (i18n/i18n.py or postbuild/assets), keep the Farsi msgid unchanged if possible.
2. Header labels as UX.md §10/§12 M1 specify (if it says rename now; otherwise leave and say so).
3. Regenerate llms.txt (tools/llms_txt.py) so it lists current pages (wiki index, explorations, proposals) and no removed ones.
4. Verify /learn/ redirects (meta refresh target 200); fix any 404 links (click-test --broken must be 0).
THEMES (DESIGN rule 13):
5. Explorer: add a visible light/dark toggle (System / Light / Dark), remembered in localStorage, default System; make sure sigma canvas colours (labels, edges, background) adapt — test both.
6. Wiki (MyST): confirm the theme toggle works and our custom CSS (assets/i18n.css: page bar, testing line, cards, footer) reads well in dark; fix contrast.
7. SVG/PNG figures used on pages (site/projects/osos/media: how-it-works, decision-cycle, roadmap; wiki/idea-map assets if any): ensure they read in dark mode (transparent background with light-safe colours, or a light panel behind them via CSS `img` background in dark mode) — pick the least effort that passes; list each.
8. Check contrast WCAG AA for body text, links and muted text in both themes (compute contrast ratios from computed styles in Playwright for 5 representative elements per theme) and paste the numbers.
ACCEPTANCE (public URL; paste): build passes; click-test --broken 0; screenshots light+dark at 1280 and 375 of /en/, /en/what-is-science/, /en/decisions/, /explore/#/map — VIEW them; contrast numbers ≥4.5 for text; Explorer toggle persists after reload; first paragraph appears above the testing line on /en/what-is-science/. Then publish. Report files changed and anything left.
