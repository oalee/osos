---
timestamp: 2026-12-09T16:34:29
kind: task
description: Roadmap page and shareable intro
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

The OSOS author wants to send a message to someone about the idea (what it is, the roadmap), and the roadmap should live on the public site. Build it.

READ: <repo>/osos-project-0.md (design doc: MVP and test plan, vision and extensions, open questions), <repo>/dashboard/plan.csv (current real progress: Done / In progress / To do), <repo>/provenance/initial-plan.md, <repo>/site/index.md, site/how-it-works.md, site/projects.md, site/myst.yml.

1. site/roadmap.md (English): "Roadmap". Short intro (one paragraph: where OSOS is now — early MVP, built in the open). Then phases as sections with a status badge each (Done / In progress / Next / Later), derived ONLY from plan.csv and the design doc:
   - Now (MVP): what is done (from plan.csv Done rows, grouped in plain words), what is in progress (e.g. choosing the writing editor through a hands-on comparison; Learn view; translations under review), what is next (editor → Git link, first outside reviewers, public hosting).
   - Then: project #1 paper revision in the open (the planned revisions from site/projects/wlf-propaganda/wlf-method.md), first real readers testing the Learn view (incl. a non-technical reader).
   - Later (vision, from the design doc's Vision and extensions; clearly marked as direction, not promise): linked knowledge / history of what we know with certainty levels (IPCC-style), deliberative decisions (Pol.is-style), transparent funding, more projects and languages.
   - "How to help now" (3-4 bullets: review, translate, test with a non-technical reader, propose a project) linking to contribute/start-a-project.
   Use a simple table or MyST cards; keep it scannable, plain English, no jargon, no dates that aren't in the sources. Provenance frontmatter under `options:` like other pages (made_by AI claude-sonnet-5-5 coordinated by claude-opus-5-5; prompt: provenance/prompts/PENDING.md; human_reviewed: false) and the standard footer line used on other pages (copy the pattern from site/index.md, pointing to PENDING.md and to the history URL http://127.0.0.1:3001/osos/osos/commits/branch/main/site/roadmap.md).
   Add roadmap.md to site/myst.yml TOC right after projects.md (or after how-it-works — wherever reads best), and link it from index.md's entry section with one line.
2. site-fa/roadmap.md: Farsi translation (natural Persian, rtl handled site-wide), with translation frontmatter exactly like the other site-fa pages (source: site/roadmap.md, source_hash computed with the h() function in <repo>/check-translations.py — import it with stdout suppressed, it runs main() on import — status machine-draft, translated_by "AI draft", reviewed_by ""), Farsi status note at top like other site-fa pages, add to site-fa/myst.yml TOC.
3. <repo>/share/intro-message.md: two ready-to-send message drafts the author can copy: (a) short (~80-120 words, for chat/Telegram/WhatsApp), (b) longer email (~250-350 words) with subject line. Warm, plain, honest: what OSOS is (ideals first: open science — transparent, accessible, shared, collaborative), why, what exists now (MVP, project #0 the platform itself, project #1 the propaganda study as a paper revised in the open), the roadmap in three lines, and a concrete, small ask (e.g. "would you look at it and tell me what is unclear" / "would you review one section"). Leave placeholders [NAME], [LINK TO SITE], [YOUR SIGNATURE / PSEUDONYM]. Do not use the author's real name. Also an English and a Farsi version of the short message.
   Also produce share/osos-roadmap-onepager.md: a one-page summary (ideals, what exists, roadmap, how to help) suitable to attach.

Then run <repo>/build-sites.sh; confirm 0 warnings and curl 200 for http://127.0.0.1:8091/roadmap/ and /fa/roadmap/. Do NOT run git. Do not touch bakeoff/, dashboard/, provenance/, osos-projects/. No invented facts, names, URLs or dates; no emoji.
REPORT BACK concisely: files, TOC placement, build result, and paste the short English message draft in your report.
