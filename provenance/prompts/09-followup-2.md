---
timestamp: 2026-12-09T13:20:27
kind: follow-up
description: Add AI model and prompt provenance
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Further addition from the user ("MAXIMUM TRANSPARENCY"): every AI-made or AI-translated item must say which model made it and with which prompt. The coordinator has created <repo>/provenance/ with index.md (table of every AI task) and prompts/NN-*.md (verbatim prompts, with frontmatter: timestamp, worker_model, coordinator_model). Do NOT edit those files. Extend your scheme:
- In each page's frontmatter (English pages too, not only Farsi) add a `provenance:` block: made_by (e.g. "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5" or "human"), prompt (relative path to the provenance prompt file that produced it — map pages to prompts by task: 01 site skeleton, 02 contribute/explainer content, 03 OSOS project #0 pages, 04+05 thesis pages, 06+08 explainer levels and Farsi, 07+08 media (07 is media; check index.md for the exact numbering), 11+12 your restructure/translation work), source (for derived items), human_reviewed: false.
- Same fields in media/manifest.yml and in translation entries.
- Show readers: one small line at the bottom (or top) of every page: "Made with AI (model X) from prompt N · not yet reviewed by a person · history" (Farsi equivalent on the Farsi site), linking to the prompt. Since the prompt files live outside site/, copy provenance/ into site/provenance/ during build-sites.sh (and site-fa uses links to /provenance/...) and add a public "AI provenance" page (site/provenance.md, includes the table from provenance/index.md) linked from How it works. The thesis-derived paper chapters: made_by "human author (2023 thesis), converted to MyST by AI: claude-sonnet-5-5".
- Extend check-translations.py / the translations page to also list provenance per item.
