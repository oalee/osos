---
timestamp: 2026-12-10T00:19:24
kind: task
description: Restructure proposals with claims
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Restructure the remaining OSOS proposals into overview → explanation → details, supported by claims (the author asked: "a project proposal has pages, explanations, details" and "supported by claims"). Repo <repo>. READ docs/DESIGN.md §3 ("Proposals are for everyone", "A proposal is a small set of pages, supported by claims") and §4, docs/UX.md US-101 (first screen ≤60 plain words with status + cost line; then explanation; then details as sections; outline), docs/proposal-template.md, and the model to copy: site/proposals/wiki-import/{wiki-import,wiki-import-explanation,wiki-import-details}.md and its myst.yml TOC entries. The public site is the reader (reader/; MyST compiles content). You are the ONLY worker: you may run ./build-sites.sh. Publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, trial/, docs/, locales/. ENGLISH only.

APPLY to: site/projects/video-explanations/, site/projects/collaborative-editor/, site/projects/explaining-propaganda/ (their proposal pages), site/proposals/wlf-labelling.md, site/proposals/wlf-research-methodology.md, site/proposals/digital-democracy-iran.md.
- Keep every existing URL working: the existing file keeps its slug and becomes the OVERVIEW (≤60 plain words first screen: what is wanted and why; one status + cost line; then the 3–5 deliverables in one line each; links to Explanation and Details; claims summary). New pages <slug>-explanation and <slug>-details (hidden TOC children like wiki-import).
- Move, don't rewrite, existing content: explanation = background, why, how; details = deliverables with measures, costs (keep exact figures; escape $ as \$), risks, timeline, sources, open questions.
- Claims: each proposal lists 3–6 key claims it rests on (C1…), each with a real source (verify the URL returns 200 by fetching; reuse sources already in the page or graph; never invent) and counter-claims where known; mark ai-draft. Add claim nodes to site/map/graph.yml linked `supports` to the proposal if not already there.
- Provenance frontmatter/footers like the existing pages (prompt: provenance/prompts/PENDING.md is acceptable; the coordinator fixes it).
ACCEPTANCE (public URL; paste): build passes; idea_map --check OK; click-test --broken 0; every old proposal URL 200; for each overview: first paragraph word count ≤60 (paste counts); every claim URL 200 (paste list); Playwright 375 + 1280 of two overviews — VIEW them. Publish; report files changed and gaps.
