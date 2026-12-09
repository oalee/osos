---
timestamp: 2026-12-09T21:53:44
kind: follow-up
description: Top 100 topics; multi-page proposals with claims
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author update: (1) Import scope A now: the top ~100 scientific topics AND their categories (disciplines/branches), not just 14. Choose systematically and say how (e.g. Wikipedia "Outline of academic disciplines"/"Branches of science", Wikidata academic discipline Q11862829, plus the existing graph topics); categories = level 1–2 nodes with `broader`; each topic = a wiki page as specified (summary with CC BY-SA attribution + revision, short "In plain words" AI draft ≤60 words for the new ones, connections, go deeper). Merge with existing topics, no duplicates; be polite to the API (sequential, small delay); record the tokens/cost actually used. (2) A proposal has pages, explanations and details, SUPPORTED BY CLAIMS: structure proposal/wiki-import as site/proposals/wiki-import/{index.md (overview: plain summary, status, cost, deliverables at a glance), explanation.md (plain language: problem and idea for non-experts), details.md (method, evaluation, budget, risks, open questions)}; every key statement in explanation/details is a numbered claim (C1, C2…) with its source and counter-claims, and the claims are graph nodes (kind claim, `supports` → the proposal) so they show on the map. List TOC entries; report a plan to restructure the other proposals and project pages the same way.
