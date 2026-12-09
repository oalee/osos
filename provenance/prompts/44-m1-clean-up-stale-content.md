---
timestamp: 2026-12-09T22:57:22
kind: task
description: M1: clean up stale content
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

UX migration step M1 (clean-up) for OSOS. Repo <repo>. READ docs/UX.md sections 11 (re-evaluation table) and 12 (migration; M1 definition) and docs/DESIGN.md (binding; esp. 0, 2 principle "reuse first", 3, 4a, 5a retired items leave the current view, 7, 9). ENGLISH ONLY (don't touch locales/). Build ./build-sites.sh; publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, docs/, trial/, explorer/, site/map/graph.yml, site/decisions.md, site/explorations.md. Project #1 pages live in <repo>-projects/wlf-propaganda/paper/ (edit there, run its ./privacy-check.sh, commit, push with the credentialed-URL pattern used in publish.sh, password read from <repo>/test-accounts.txt without printing).

DO exactly M1 as defined in docs/UX.md §12, and at minimum:
- site/projects.md: remove the card grid, "Project #0/#1" numbering, the levels × artifacts grid text and "curious teen"/levels counts; make it a short page: what projects are, how to find them (Explorer "Find projects" link https://ososcience.duckdns.org/explore/#/projects — check the real route), and the list of current projects as one-line links by slug title (no numbers). 
- Project overview/explainer pages (osos-overview, osos-explainer, wlf-overview, wlf-explainer, osos-method etc.): remove numbering ("#0", "#1", "Project #1"), the levels grid, retired level labels; no decorative content.
- site/myst.yml TOC titles: remove "#0 …", "#1 …" from titles (keep files/slugs; keep hidden flags).
- Fix garbled cost figures flagged in docs/UX.md (find them; correct formatting only, don't invent numbers).
- Any other "retired from view" items UX.md §11 marks remove/merge that are low-risk text edits (list what you did and what you left for later steps).
- Keep everything in Git history; no file deletions unless UX.md says remove AND nothing links to it (grep).
ACCEPTANCE (public URL; paste): build passes; `curl -s https://ososcience.duckdns.org/en/projects/ | grep -cE '#0|#1|Project #|curious|levels ×'` → 0; same grep over all built /en/*.html (excluding provenance-files and explorations/decisions where history is described) → report counts; python3 tools/click-test.py https://ososcience.duckdns.org/en/ --broken → 0 broken; python3 tools/idea_map.py --check passes; Playwright screenshot of /en/projects/ at 1280 and 375 (mcr.microsoft.com/playwright:v1.49.0-noble, --network host) — view it. Then publish. Report files changed and what M1 items remain.
