---
timestamp: 2026-12-09T23:50:49
kind: task
description: Q&A and FAQ first slice
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Build the first slice of OSOS questions-and-answers and FAQ — STATIC/READ-ONLY parts only (no public sending, no form endpoint, no inbox). Repo <repo>. READ docs/QA.md (binding design; esp. data model §5/6, first slice §7/8, FAQ, acceptance tests), docs/DESIGN.md (binding), reader/ (the public site: Astro over MyST JSON + api; see build-sites.sh step 4d), tools/idea_map.py, tools/api.py, site/map/graph.yml, site/decisions.md. You are the ONLY worker: you may run ./build-sites.sh. Publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, trial/, docs/ (except you may append a "Built" note to docs/QA.md). ENGLISH only.

Open author decisions you must NOT pre-empt: question ID scheme (use slugs in a `qa` scope, e.g. qa/how-is-osos-reviewed, not running numbers, and note it), who may check AI drafts (mark everything ai-draft, checked_by empty), Pol.is hosting (link only to the concept; no live Pol.is).

DO:
1. Schema + validation: question/answer/FAQ data per docs/QA.md (YAML under site/qa/), new kinds/links/fields in idea_map.py + api.py (qa.json, faq.json), checks pass.
2. Seed: ~8 questions on the showcase chain (propaganda → manipulation bug → digital democracy → vTaiwan) and about OSOS itself, each answer = short answer (≤50 plain words) + full answer + claims with real sources (URLs you verify by fetching; no invented sources; certainty "not rated"); show existing osos/Q-001→D-001 as a question/answer pair. Status ai-draft, labelled clearly.
3. Seed FAQ for OSOS (5 entries: what is OSOS, is it reviewed, who pays, how to take part, how AI is used) drafted ONLY from existing pages, each linking its source page and the full answer; "picked by: AI draft, awaiting author".
4. Reader: question page template (short answer first, reading setting short/full, claims with sources and counter-claims, status badge, "Challenge this claim" → /en/contribute/ for now, related item links); "Common questions" section on item pages that have questions; /en/faq/ page; FAQ + questions in Pagefind search; header Records place gets "Questions" sub-link; landing search placeholder "Search or ask" with an "Ask a question" link to an explanatory page "Asking is not open yet — here is how it will work" (from QA.md flow, plain words).
5. Graph nodes so questions appear on the map (audience general), linked asks-about to their items.
ACCEPTANCE (public URL; paste): build passes; idea_map --check OK; click-test --broken 0 and /en/faq/ ≤2 clicks from /en/; search "propaganda" includes a question; Playwright 1280/375 light+dark of /en/faq/, one question page, the propaganda topic page showing Common questions — VIEW them; every source URL returns 200 (paste a list). Then publish and report files changed and gaps.
