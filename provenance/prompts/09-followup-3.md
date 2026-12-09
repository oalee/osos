---
timestamp: 2026-12-09T13:21:30
kind: follow-up
description: Git forge URL patterns for history links
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Git is ready. Public forge (no login needed to read) base: http://127.0.0.1:3001/osos/osos . Repo root = <repo>, so page paths are like site/projects/osos/osos-paper.md and site-fa/... . Patterns: history of a file = /commits/branch/main/<path>; view source = /src/branch/main/<path>; all changes = /commits/branch/main. Use these for the per-page "history" link in the provenance line, and link "Every page has a public history of changes." on How it works to the all-changes URL. Do NOT run git yourself; the coordinator commits via publish.sh after you finish.
