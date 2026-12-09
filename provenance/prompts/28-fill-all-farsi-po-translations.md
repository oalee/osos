---
timestamp: 2026-12-09T18:26:20
kind: task
description: Fill all Farsi PO translations
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Fix mixed-language Farsi pages on the OSOS site. Be token-efficient: script it, don't read whole files into context needlessly.

CONTEXT: Repo <repo>. English MyST in site/; Farsi via gettext PO files locales/fa/LC_MESSAGES/*.po (po4a pipeline in i18n/; read docs/TRANSLATING.md first, including the AI-draft translator-comment convention and locales/fa/glossary.csv). Untranslated/fuzzy entries fall back to English, so /fa/ pages are now mixed English and Farsi. Before the gettext switch, the Farsi site was fully translated by hand-curated AI drafts: the old Farsi pages are at git history (`git show 5730181:site-fa/<file>` and the folder <scratch path>

TASK:
1. First run the PO update step from build-sites.sh (or `./build-sites.sh` once) so the PO files match current English sources (index.md and vision.md were just edited by the coordinator).
2. For EVERY untranslated or fuzzy entry in every locales/fa/LC_MESSAGES/*.po (including _site.po, decisions, levels, how-it-works, vision, projects, the wlf-propaganda pages): write a Farsi translation. Prefer reusing the old site-fa wording where the English meaning is unchanged; otherwise translate fresh. Natural, plain modern Farsi (not literal), consistent with glossary.csv. Keep MyST/markdown syntax, links, labels, roles/directives, citations [@key], code, URLs, IDs (D-001 etc.), numbers and placeholders exactly intact. Clear the fuzzy flag. Add the AI-draft translator comment (model claude-sonnet-5-5) per convention. Do it in batches per file (e.g. use polib or a small python script to dump untranslated msgids to a JSON, you translate, write back).
3. Validate: `msgfmt -c --check-format` on every PO (or the repo's lint gate), then ./build-sites.sh (the lint gate must pass). Report final statistics: untranslated + fuzzy should be 0 (or list the exact few left and why).
4. Check live: for /fa/ index, vision, decisions, levels, how-it-works, projects, wlf-paper: count Latin-letter words in the main article text (exclude code, URLs, citations, proper nouns like OSOS/MyST/Git) — report counts; spot-check with a Playwright screenshot of /fa/ and /fa/vision/ (mcr.microsoft.com/playwright:v1.49.0-noble, --network host, npm i playwright@1.49.0 in /tmp, via sg docker -c; don't use --rm or docker rm) and view them.
5. Publish: ./publish.sh "Farsi: translate all pending PO entries (AI draft)\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" — privacy gate must pass; fix content on hits, never weaken it.
Do not touch provenance/, dashboard/, bakeoff/, share/, or any English source in site/. Report: stats before/after, Latin-word counts, anything left.
