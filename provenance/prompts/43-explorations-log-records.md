---
timestamp: 2026-12-09T22:44:36
kind: task
description: Explorations log records
worker_model: opus
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Write the OSOS explorations log. Repo <repo>. READ docs/DESIGN.md section 4 and 4a (binding), provenance/direction.md (the author's verbatim messages, with timestamps), provenance/index.md and provenance/prompts/ (what was tried and when), `git log --stat` of <repo> and <repo>-projects/wlf-propaganda, site/decisions.md (existing records and format), site/map/graph.yml. WRITE FILES ONLY: no build, no publish (other workers are running; the coordinator integrates). Don't touch provenance/, dashboard/, explorer/, trial/, docs/ (except you may not edit docs at all), site/myst.yml (list TOC needs instead).

AUTHOR (verbatim): "also yes custom read can be explored, so we explore ideas, and kinda wanna also record which ideas was explored, what came, and what was dropped"

DO:
1. Add record kind `exploration` (ID prefix E-, e.g. osos/E-001) to tools/idea_map.py validation and tools/api.py export (fields: hypothesis, tried, result, outcome kept|changed|dropped|in-progress, reason, decided_by, dates, commits, related records/features); add link types if needed (`tested` exploration→idea/feature/decision; `led-to` exploration→decision). Run python3 tools/idea_map.py --check.
2. Write site/explorations.md "Explorations: what we tried" — a readable log, newest first, each entry: one-line summary, hypothesis, what was tried (links to commits on https://ososcience.duckdns.org/git/osos/osos/commit/<sha> and prompts at https://ososcience.duckdns.org/provenance-files/prompts/<file>), result, outcome badge, reason (quote the author where they decided), decided by. FACTS ONLY from the sources; "Not recorded" where unknown. Cover at least: hand-copied Farsi site (site-fa) → dropped for gettext/po4a; level-tab explainers (dropped); Learn view (dropped); six-layer model → levels × artifacts grid → retired; static Graphviz idea maps (dropped → Explorer); project card grid (dropped → find by topic/search); project numbering (dropped → slugs); project sidebar (dropped); decorative images / silent videos (dropped); Fidus Writer as editor candidate (changed → bake-off of 4 editors, open); Overleaf CE (explored: no comments/track changes in free edition); MCP server (kept, not yet routed); PIAAC levels method (kept as writing rules); wiki seed from Wikipedia (kept as showcase, import queued); Explorer map global force layout (changed → hubs → semantic zoom); MediaWiki trial and custom reader trial (in progress). Also add matching graph nodes (kind exploration) with links, and a short "Explorations" section in site/decisions.md intro linking the page (don't restructure decisions.md).
3. Report: entries written with outcomes, check output, TOC entry needed, anything not recorded.
