---
timestamp: 2026-12-09T21:45:14
kind: task
description: Fable: analysis of direction vs plans
worker_model: fable
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

You are the highest-level reviewer for OSOS (Open Source Open Science). Analysis only: do not edit any files, do not publish. Be concise and decision-ready; the author dislikes wasted tokens and has been frustrated by bad UX and by plans that miss their intent.

READ:
- <repo>/provenance/direction.md — every message the author has written, verbatim, in order (the primary source of intent; read all of it).
- <repo>/docs/DESIGN.md — the current design document.
- <repo>/dashboard/plan.csv — the plan/status list.
- <repo>/site/decisions.md (skim structure + records), site/map/graph.yml (skim), site/vision.md, site/index.md.
- <home>/.claude/projects/-home-al-claude/memory/*.md (the coordinator's notes about the author's preferences).
- The live site: https://ososcience.duckdns.org/en/ , /en/decisions/ , /explore/ (note: the Explorer is being fixed right now after the knowledge-graph data change; judge its design, not the transient crash), /api/graph.json.

PRODUCE (≤1500 words):
1. **What the author is building, in their terms** — a faithful synthesis of the intent across all messages (the system, its layers, the five schools, living knowledge, everyone understands, democratic/deliberative, transparency/provenance/finances, projects/proposals for everyone, scale). Quote the author briefly where it matters.
2. **Where the current design/plans/site match, and where they miss** — concrete gaps, contradictions, things said once and dropped, things built that the author did not ask for or rejected. Include intent that evolved (e.g. levels/tabs → reader setting; numbering → slugs; projects sidebar → found via topics) and check the latest version is what's implemented.
3. **Risks** — UX, AI-slop/verification, safety (Iran, pseudonymity, home hosting), scope creep, sustainability/cost, single-person bottleneck, Farsi deferred.
4. **Priorities** — a short ordered list for the next cycles (what to do next, what to stop, what to defer), each with a one-line reason tied to the author's words.
5. **Questions for the author** — max 5, only ones that block real decisions, each with a recommended default.
