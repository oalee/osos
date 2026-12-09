---
timestamp: 2026-12-09T16:46:41
kind: task
description: Design a visual roadmap graphic
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

The OSOS roadmap page (site/roadmap.md) reads as lists and cards; the author says "the roadmap doesn't look like a roadmap". Design a real, visual roadmap.

READ: <repo>/site/roadmap.md (current content = the facts to use), <repo>/site/vision.md, <repo>/dashboard/plan.csv (real status), <repo>/site/projects/osos/media/README.md and src/build.py (the existing SVG→PNG pipeline: hand-written SVG via Python, rendered with the local Docker image osos-rsvg; Vazirmatn + Inter fonts in media/fonts; ALL docker via `sg docker -c "..."`).

MAKE (in <repo>/site/projects/osos/media/, extend build.py with a roadmap() function so it is reproducible):
1. roadmap-en.svg/.png and roadmap-fa.svg/.png (Farsi mirrored right-to-left, Vazirmatn). A classic product-roadmap visual, ~1600x900 (PNG at 2x): horizontal time axis with three columns NOW (testing, MVP) → NEXT → LATER (vision); 4 swimlanes: "Platform", "Research projects", "Community & reach", "Governance & funding". Milestones as rounded pills placed in lane×column, each with a status marker: filled = done, half = in progress, outline = planned, dashed = vision/direction. A clear "You are here" marker on the NOW column. Legend at the bottom. Neutral palette with one accent colour (match the existing diagrams' style). Labels short (max ~5 words). Content ONLY from the sources above (no dates unless in sources). Examples of what goes where (verify against sources): Platform/NOW done: public site, Farsi/English, public Git record, AI provenance; in progress: choosing the writing editor (hands-on comparison), proper localization; NEXT: editor → Git link, open contribution; LATER: linked knowledge, history of what we know (certainty levels). Research/NOW: project #0 platform; project #1 thesis → paper draft; NEXT: paper revisions in the open (from wlf-method planned revisions), first outside reviewers; LATER: more projects, proposal: digital democracy under authoritarian rule (Iran case study) — ONLY if it appears in site sources; otherwise omit. Community/NOW: explainers at 5 levels, Learn view; NEXT: test with a non-technical reader, translators; LATER: many languages. Governance/NOW: transparent process, code of conduct draft; NEXT: authorship rule decided; LATER: idea bank & open proposals, deliberation (Pol.is-style), transparent funding.
   View each PNG yourself; fix clipping, overlaps, Farsi shaping. Keep text ≥ 14px equivalent at 1600 wide.
2. A vertical, phone-friendly variant roadmap-mobile-en.png / roadmap-mobile-fa.png (~900x1800): the three phases stacked top→bottom with the same milestones and markers.
3. Write a proposed new page body to <repo>/site/roadmap.new.md (DO NOT overwrite roadmap.md — another worker is editing it; the coordinator will merge): title "Roadmap"; one-line "where we are" statement; the visual (figure with the wide PNG, and the mobile PNG in a {figure} with :class: only-mobile if MyST supports it, else just below with a caption "Phone version"); then compact sections NOW / NEXT / LATER, each a short table: Milestone | Lane | Status — matching the graphic exactly; then "How to help" (current honest wording: "OSOS is in its testing phase; ways to contribute will open soon"). Keep provenance frontmatter like roadmap.md with prompt provenance/prompts/PENDING.md.
4. Add the new items to media/manifest.yml (provenance, status machine-draft).
Do NOT edit roadmap.md, myst.yml, locales/, site-fa/, vision.md; no git; no builds of the site (just the media rendering). No emoji, no invented facts.
REPORT BACK: files, what you viewed, the milestone list per lane×column, anything you omitted for lack of a source.
