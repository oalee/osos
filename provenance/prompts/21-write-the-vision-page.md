---
timestamp: 2026-12-09T16:41:40
kind: task
description: Write the Vision page
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Write the VISION page of the OSOS public site: <repo>/site/vision.md (English MyST). The author asked "where is the vision?" — it is currently buried inside the project #0 paper. It must be a first-class, inspiring but honest page.

SOURCES (only these; no invented facts, numbers, dates, names or URLs):
- <repo>/osos-project-0.md, sections "Summary", "OSOS as open science", "Vision and extensions" (Linked knowledge; The history of what we know; Deliberative democracy; Funding and delivering ideas; Trust and safety at scale; Civic tech: Openroot; Reach; Where it could go; Sustainability).
- The author's own words in <repo>/provenance/direction.md (e.g. scientific progress visible and transparent; seeing when humanity has new arguments and criticism, when they were accepted, what the consensus is and how many agree, like climate change; knowledge is subject to change, a metric of how certain we are; the public face is an education platform; idea bank and proposals; deliberative democracy like Pol.is; transparent funding with deliverables).
- <repo>/site/index.md and site/what-is-open-science.md and site/roadmap.md for tone, the four pillars (Transparent, Accessible, Shared, Collaborative) and what already exists.

STRUCTURE (plain English, short paragraphs, scannable; no jargon without a one-line explanation; no emoji):
1. A one-sentence vision statement at the top (bold), then 2-3 sentences: the world OSOS is aiming for.
2. "The problem": why knowledge-making is closed today and why that matters (only points from the sources).
3. "What we want to make possible", 5-7 short sections, each: the idea in one line, what it would look like for an ordinary reader, and an honest status line ("Exists now" / "Being built" / "Direction"):
   - Research anyone can follow and join (open process, every level and language) — exists now in early form.
   - A living history of what we know (claims, arguments and criticism over time, when they were accepted, how certain we are, IPCC-style calibrated language; the climate example from the design doc: AR5 2013 "extremely likely", AR6 2021 "unequivocal").
   - Linked knowledge.
   - An idea bank and open proposals (anyone proposes research questions; discussed openly; transparent funding tied to public deliverables).
   - Deliberation that finds common ground (Pol.is-style, the decision cycle from the design doc), including for people living under censorship — stated carefully, as the design doc does.
   - Civic tech (Openroot) as a later direction.
   - Reach: education at every level, many languages.
4. "Principles we won't trade away": the four pillars + safety/pseudonymity + independence/sustainability, from the sources.
5. "How we get there": 3 lines linking to roadmap.md, projects.md, start-a-project.md, contribute.md.
Embed existing images where they help (only existing files): <repo>/site/projects/osos/media/decision-cycle-en.png in the deliberation section, grid-en.png or card-pillars-en.png where suitable (paths relative to site/). Cite sources already in site/references-openscience.bib where relevant (MyST citation syntax used elsewhere on the site).
Frontmatter like other pages, under `options:` provenance (made_by "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5", prompt: provenance/prompts/PENDING.md, human_reviewed: false) and the standard footer line pattern copied from site/roadmap.md.

Do NOT edit myst.yml, any other page, site-fa/ or locales/ (another worker is restructuring localization and will add this page to the navigation and translation flow). Do not run builds or git. Validate MyST syntax by eye.
REPORT BACK: word count, sections, images used, and any vision item from the design doc you left out and why.
