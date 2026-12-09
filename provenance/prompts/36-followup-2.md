---
timestamp: 2026-12-09T20:54:14
kind: follow-up
description: Retired removed; versions show past graph
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author refined: "the retired dead ones are removed, but in Version selection can show previous." So the current graph contains only current items (retired/superseded nodes are removed from graph.yml's current view — keep them only in Git history; records in decisions.md keep their text with status, but are excluded from graph.json's current data). Instead of a "show retired" switch, the past is reached by VERSION: tools/api.py also writes /api/versions/index.json (list of commits that changed site/map/graph.yml or site/decisions.md: sha, date, subject) and /api/versions/<short-sha>/graph.json (the graph as it was at that commit, generated with `git show <sha>:<path>` through the same parser; skip commits before graph.yml existed, or reconstruct from decisions.md only — say which). Cap at the latest 50 versions. Keep `lifecycle` out of the current graph; the diff between versions shows what was retired. Report the format for the Explorer worker (who will add a Version selector).
