---
timestamp: 2026-12-09T20:53:58
kind: follow-up
description: Retired hidden by default; features visible
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author added (verbatim): "When things get deleted (like retire) we keep in history, but remove from view (unless selected to view, default best UX but also customizable). Technical decision should be in technical filter auto filter. but like feature should be in view." So: (1) add a node field `lifecycle`: current | retired | superseded (derive from record status where possible: superseded/retired/resolved-and-replaced → retired or superseded; e.g. D-007 levels grid, D-010 Fidus candidate, the retired Learn view/level tabs if they exist as nodes); export it in api.py; retired/superseded nodes stay in the data (history) and get `retired_by` link where known. (2) Split audience three ways: `feature` (something a user sees or does: e.g. version history on every page, idea map/Explorer, MCP for AI assistants, language switch, proposals form) → visible by default; `technical` (how it's built: libraries, hosting, build tools, file formats, e.g. D-005 MyST, D-008 gettext/po4a, D-009 hosting, P-003 forge assets) → hidden by default; `general` (ideas, questions, principles) → visible. Re-classify all existing records accordingly and report the list. The Explorer worker will implement the default filters (hide retired + technical, show features) with toggles saved in the URL and localStorage.
