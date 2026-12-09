---
timestamp: 2026-12-09T21:53:36
kind: follow-up
description: Expand seed to top 100; multi-page proposals
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author update: (1) Import scope A now: the top ~100 scientific topics AND their categories (disciplines/branches), not just 14. Choose them systematically and say how (e.g. Wikipedia "Outline of academic disciplines" / "Branches of science" + Wikidata "academic discipline" (Q11862829) / the existing topics in graph.yml); categories = level 1–2 nodes with `broader`; each topic = a wiki page as specified (summary with CC BY-SA attribution + revision, "In plain words" AI draft, connections, go deeper). For the ~86 new ones keep "In plain words" short (≤60 words) to control cost; record the token cost actually used. Keep the existing graph topics and merge (no duplicates). Be polite to the API (sequential, small delay). (2) "a project proposal has pages, explanations, details": structure proposals (wiki-import, and say how to restructure the existing ones) as a small set of pages: Overview (plain summary, status, cost, deliverables at a glance) → Explanation (plain-language: the problem and idea for non-experts) → Details (method, evaluation, budget table, risks, open questions) → History/records. Do this for proposal/wiki-import now (site/proposals/wiki-import/{index,explanation,details}.md) and list the TOC entries; report a plan to apply the same to the other proposals and project pages.
