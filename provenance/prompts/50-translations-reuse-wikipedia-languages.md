---
timestamp: 2026-12-10T00:05:06
kind: task
description: Translations: reuse Wikipedia languages
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Translations step 1 for OSOS: reuse Wikipedia's own language versions for the 96 wiki topics (reuse first; no AI translation in this step). Repo <repo>. READ docs/DESIGN.md §11 (Languages: all languages; English first; reuse existing translations first; Farsi first after English; never silently mixed) and §2 principle 0, tools/wiki_seed.py, data/wiki/*.json, site/wiki/*.md, reader/ (public site; how /fa pages render wiki topics and fallback), i18n/i18n.py. You are the ONLY worker: you may run ./build-sites.sh. Publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, trial/, docs/.

Note: the first thing staged will include site/qa/qa/*.yml prompt fixes made by the coordinator — keep them.

DO:
1. Extend tools/wiki_seed.py (or a new tools/wiki_langs.py) to fetch, for each topic's English Wikipedia article (pinned revision), its interlanguage links (MediaWiki API action=query&prop=langlinks, polite: User-Agent "OSOS-wiki-seed/0.1 (open science platform; +https://ososcience.duckdns.org)", ≤1 req/s, maxlag) and, for Farsi (fa) only now, the Farsi article's REST summary (lead) with its revision id. Store in data/wiki/<topic>.json under langs.fa {title, url, revision, extract, fetched}. Record for every topic which languages exist (codes list, count) so other languages can follow later without code changes.
2. Reader: on /fa/wiki-<topic>/ pages, when a Farsi Wikipedia lead exists, show it as the Farsi lead (dir=rtl, lang=fa) with CC BY-SA 4.0 attribution to Farsi Wikipedia (title, revision link, licence), clearly labelled "From Farsi Wikipedia" (in Farsi + English), above the English OSOS text that stays marked lang="en" dir="ltr" with a notice "This part is not translated yet". Where no Farsi article exists, say so. On English pages, add a small "In other languages on Wikipedia: N" line linking the langlinks (collapsed list).
3. Do NOT change English content. Do NOT add AI translation.
ACCEPTANCE (public URL; paste): build passes; count of topics with Farsi Wikipedia leads; idea_map --check OK; click-test --broken 0; Playwright 375 and 1280 of /fa/wiki-propaganda/ and /fa/wiki-democracy/ and one topic without a Farsi article — VIEW them: Farsi lead renders RTL, attribution visible, no mixed-direction garbling; /en/wiki-propaganda/ shows the languages line. Then publish; report files changed, counts, and gaps.
