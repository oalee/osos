---
timestamp: 2026-12-09T16:50:43
kind: follow-up
description: Opus review: fairer bake-off checklist
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Coordinator: a senior (Opus) review of the bake-off says it is fair enough but the checklist misses what decides it. Please incorporate:
1. Report IMPORT fidelity separately from what each editor can do once content is in (inputs differ: Overleaf gets .tex+.bib, Docmost/Nextcloud get Pandoc-flavoured Markdown they don't understand, Fidus gets DOCX). Do not judge an editor by a bad import.
2. Add for EVERY editor: typing Farsi right-to-left and a mixed Farsi/English paragraph (the author's core need) — screenshot it.
3. Add the supervisor workflow rows: suggestions/track changes with accept/reject; DOCX round trip with tracked changes; version history and restore; Zotero/BibTeX citations; export to a journal format (PDF/LaTeX/DOCX); learning curve for a non-technical supervisor (your honest estimate, labelled as such).
4. Be upfront on the comparison page that Nextcloud Text and Docmost are expected to lack suggestions and citations (verify), and check Overleaf CE 6.3.4's actual comments/track-changes availability in the installed instance (not assumed).
5. Report failures first. Keep everything bound to 127.0.0.1.
