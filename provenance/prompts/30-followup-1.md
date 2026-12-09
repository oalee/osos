---
timestamp: 2026-12-09T19:40:55
kind: follow-up
description: Fold levels page into Q-001/D-001 record
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Coordinator addition (author): "how it works, how we chose levels shouldn't be an item in the list; this is like Wikipedia, that would be a link to a RQ and answer pair." So: (1) move the content of site/levels.md into the records as the question–answer pair Q-001 (question) and D-001 (answer: the full method, sources, validation plan, limits, written in the D format); (2) delete site/levels.md and remove it from site/myst.yml TOC (you may edit myst.yml for this only); (3) replace every link to levels.md across site/ (grep) with decisions.md#d-001 (mcp/server.py and tools/check-levels.py read site/levels.yml, which stays — keep them working); (4) click-test --broken must stay 0. Same principle for anything else in the TOC that is really "how/why we chose X" (e.g. translations method) — list candidates in your report but do not move them.
