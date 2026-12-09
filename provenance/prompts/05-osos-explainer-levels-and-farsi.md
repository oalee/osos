---
timestamp: 2026-12-09T13:09:07
kind: task
description: OSOS explainer levels and Farsi
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

You are writing multi-level, bilingual (English + Farsi) explainers for project #0 (OSOS, an open-science platform) on a MyST site at <repo>/site/. Read first: <repo>/osos-project-0.md (the design doc), and the existing <repo>/site/projects/osos/osos-explainer.md and <repo>/site/index.md.

1. Rewrite <repo>/site/projects/osos/osos-explainer.md as ONE page with a MyST tab-set (```{tab-set} with ```{tab-item} children; use colon fences `::::{tab-set}` / `:::{tab-item} Title` if nesting is easier) with four levels of the SAME explanation:
   - "Age 10" (~150-250 words, very short sentences, everyday comparisons, no jargon)
   - "Teenager" (~400-600 words; reuse and tighten the current explainer text)
   - "Adult" (~500-700 words, plain but complete: problem, how it works, the six layers, public role, open science, why process transparency matters incl. the IPCC example exactly as in the design doc: AR5 2013 "extremely likely", AR6 2021 "unequivocal")
   - "Expert" (~400-600 words: positioning vs UNESCO open science pillars and FAIR, architecture in one paragraph, hypothesis and metrics, open questions)
   Keep the bold one-line summary above the tabs. Keep the "Want to go deeper?" links at the end.
2. Create <repo>/site/fa/osos-explainer-fa.md: the full Farsi version of the same four-level page (tab titles in Farsi: «۱۰ ساله», «نوجوان», «بزرگسال», «متخصص»). Natural, fluent modern Persian (not a word-by-word translation), Persian digits optional but be consistent, technical terms with English in parentheses on first use (e.g. علم باز (Open Science)). Wrap the whole body in `:::::{div}` with `:class: rtl` so it renders right-to-left.
3. Create <repo>/site/fa/index-fa.md: Farsi landing page equivalent of site/index.md (same structure, cards linking to the English project pages and to osos-explainer-fa.md), wrapped in the rtl div. First line under the title: a note in Farsi that Farsi pages are drafts awaiting human review.
4. Create <repo>/site/fa/osos-overview-fa.md: Farsi version of <repo>/site/projects/osos/osos-overview.md, rtl div.
5. Create <repo>/site/rtl.css with: `.rtl { direction: rtl; text-align: right; font-family: Vazirmatn, Tahoma, sans-serif; line-height: 1.9; }` plus sensible rtl fixes for lists, tables and tab labels, and an @import of the Vazirmatn web font from a CDN (https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css).

DO NOT edit myst.yml (the coordinator will add the new pages and the CSS to the table of contents after you finish; another worker is editing it). DO NOT touch projects/wlf-propaganda/*, projects/osos/media/*, or any other page. Do not run Docker builds (myst.yml won't list your pages yet). Instead validate your MyST syntax by eye: balanced fences, colon-fence counts for nesting (outer fence must have more colons than inner).

RULES: content strictly from the design doc and existing pages; no invented facts, numbers, dates, people, URLs; no personal names; no emoji; plain language.

REPORT BACK concisely: files written with word counts per level (EN), any terms you were unsure how to render in Farsi (list them with your choice) so a native speaker can review.
