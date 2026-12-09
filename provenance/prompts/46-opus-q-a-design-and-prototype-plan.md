---
timestamp: 2026-12-09T23:01:25
kind: task
description: Opus: Q&A design and prototype plan
worker_model: opus
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Design the OSOS questions-and-answers (Q&A) feature. Repo <repo>. Analysis and design only: write ONE file docs/QA.md; do not edit anything else, do not build or publish. READ docs/DESIGN.md (0 goal, 1a layers, 2 reuse-first, 4 records & claims, 4a, 5a), docs/UX.md (personas, stories mentioning questions/asking/answers, journeys, M2/M4), site/decisions.md (questions Q-…, how answers are decisions made of claims), site/map/graph.yml (claims, bugs, topics), the live https://ososcience.duckdns.org/explore/ and /en/decisions/.

AUTHOR: "maybe we can start with QA, and pol.is connector" (earlier: "how we chose X … would be a link to a RQ and Answer pair"; "answer has claims"; everyone must be heard; accessible knowledge for everyone).

docs/QA.md must cover, concisely:
1. What a question and an answer are in OSOS: a question (asked by anyone, plain words, about a topic/item), answers built from claims (each with source and counter-claims), answer status (unanswered, draft by AI, answered by a person, accepted by the asker/community, contested), certainty (link to IPCC-style language in the vision), and how a question can turn into a research question, a proposal, or a Pol.is discussion (connector) when it is about values rather than facts.
2. Reuse first: evaluate existing open tools for Q&A (e.g. Discourse with Q&A plugin, Apache Answer, Question2Answer, Stack Exchange model, MediaWiki talk pages/Flow, Forgejo issues, Wikidata/Scholia-style claims) against OSOS needs (Git as record, claims with sources, pseudonymity, moderation, RTL, scale, one maintainer), with sources; recommend reuse / fork / build.
3. User stories (IDs continuing UX.md's US- numbering in a reserved range, e.g. US-120…) with acceptance criteria, for personas P-1 grandma, P-6 citizen, P-3 social scientist, P-5 supervisor, P-9 AI assistant: ask a question in 1 minute without an account; find existing answers first (dedupe); read an answer at my level; see the claims and sources behind it; challenge a claim; get notified; an AI assistant drafts an answer with sources that a person must check (verification, osos/Q-011).
4. Flow diagrams (text) for: ask → match existing → draft answer → human check → publish → challenge → revise; and question → Pol.is discussion (connector) → results become claims/records.
5. Data model additions (kinds, fields, link types) consistent with graph.yml/api.py, and where it appears in the UI (item pages "Questions about this", landing search "Ask", map).
6. Safety and moderation for a public write path (author approval needed), spam, privacy.
7. A small first slice to build (local prototype) and its acceptance tests.
Report a 10-line summary.
