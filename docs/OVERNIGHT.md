# Overnight work queue (2026-12-09 → 2026-12-10)

The author is asleep. The coordinator (claude-opus-5-5) keeps working, publishes verified steps, and records anything that needs the author below. Process: Opus plans and reviews, Sonnet builds, Fable only for the highest-level checks. English first.

## Done since
- Q&A and FAQ first slice live (/en/faq/, /en/questions/, /en/ask/) — 794693e
- Farsi wiki leads reused from Farsi Wikipedia: 89 of 96 topics; language lists for all 96

- Propaganda topic: idea timeline (17 events, 1922–2023), argument trees, comparison of three models — live on /en/wiki-propaganda/
- To check: 5 Open Library book links in site/timelines/propaganda.yml could not be verified tonight (Open Library unreachable from this machine). (Done: reader/package.json now declares js-yaml.)

## Running
- MediaWiki trial — DONE: adopt for the wiki layer only, conditionally (docs/trials/mediawiki-report.md)
- New reader is the public site — DONE (cc269fa): all old URLs 200, 0 broken, Pagefind search, light/dark, mobile menu; MediaWiki would sit behind it for editing
- Custom reader trial — DONE: Astro static reader at http://127.0.0.1:8102 (local). 240 real pages build in ~1 s; 100k synthetic pages in 63 s (1.6 GB); search index must move to Pagefind at scale. Reading only (no browser editing). Report: trial/reader/REPORT.md
- Explorations log — DONE, live at https://ososcience.duckdns.org/en/explorations/ (17 explorations)
- M1 clean-up + light/dark audit — DONE (ac7c76d, 942c98d)

## Morning summary (for the author)

Live at https://ososcience.duckdns.org (not indexed by search engines; 0 broken links):
- **New site** (the reader you liked) replaced the old one; all old links work. Light/dark everywhere.
- **Questions and answers + FAQ**: /en/questions/, /en/faq/, /en/ask/ (asking itself not open yet).
- **Records**: one page per record; /en/decisions/ is a short index. **Explorations log**: /en/explorations/.
- **Proposals**: six restructured into overview → explanation → details, with sourced claims.
- **Propaganda topic**: idea timeline 1922–2023, argument trees, comparison of three models.
- **Goal view**: /en/goal/ — accessible knowledge → 10 ways → proposals → 24 deliverables.
- **Farsi**: frame translated; 4,484 strings (AI draft) incl. all 96 wiki topics (+ Farsi Wikipedia leads); the WLF paper kept English until your supervisor review.
- **Trials (local)**: MediaWiki (docs/trials/mediawiki-report.md), Pol.is (trial/polis/REPORT.md), reader (trial/reader/REPORT.md).
- **Review**: docs/NIGHT-REVIEW.md (Fable) — read first.

## Principle
Reuse first, then fork and extend, then build new (author, 2026-12-09). If there is nothing else to do, translate.

## Queue (in order)
1. Integrate and publish the explorations log; record both trials as explorations when their reports arrive.
2. Opus review of both trial reports against docs/UX.md and docs/platform-options.md → recommendation for the author (no adoption without the author).
3. UX migration M1 (clean-up from docs/UX.md section 12): remove stale and contradicting content (old project numbering and levels grid on the projects page and project overviews, garbled cost figures, dead links), keep everything in history.
4. Translations: for wiki topics, first reuse Wikipedia's own language versions (interlanguage links; e.g. Farsi Wikipedia leads, attributed, CC BY-SA). Then the auto-translation pipeline (DESIGN §11): AI translation of PO catalogues for any language, with provenance (model, prompt), English first. Build and test it on Farsi at the end of the night, after English pages stop changing.
5. Restructure the remaining proposals into overview / explanation / details with claims (plan in the wiki-import report).
6. Fable check of the night's work against the author's direction before the author wakes; summary at the top of this file.

## Added by the author (2026-12-10)
- Q&A and FAQ design — DONE (docs/QA.md); next: build its first slice (local) after the new site is live. Pol.is trial — DONE (trial/polis/REPORT.md): self-hosted 2.53.2, simulated conversation with 3 opinion groups, connector export/embed prototype; local until the author approves a public write path.
- Light and dark themes, always both (DESIGN rule 13): audit every surface (wiki, Explorer, reader trial, SVGs) and fix after M1.

## For the author
**Start with docs/NIGHT-REVIEW.md** (Fable's review of the night). Decisions in priority order:
1. Public verbatim instruction log (provenance/direction.md): keep as is, or publish a typo-corrected version? (Writing style can identify a person; relevant for Iran-related research.)
2. A moderated message form (anyone can send a question/idea, a person approves) before any public wiki editing? Recommended: yes, first.
3. MediaWiki public editing: defer until the message form works? Recommended: defer.
4. Who checks AI drafts (osos/Q-011); please review the 5 FAQ answers and 5 showcase articles.
5. Editor pick (http://127.0.0.1:8099).
Already done without asking (reversible): search engines told not to index the site (robots.txt + noindex), since it is shared with a few people only.
- Q&A open questions (docs/QA.md §10): question numbering scope, who may check AI drafts (osos/Q-011), hosted pol.is vs self-hosted only.
- MediaWiki for public editing: accept wiki DB as the record for articles (mirrored to Git), open sign-up, who patrols spam.
- Pick the editor (comparison at http://127.0.0.1:8099) — it unblocks the supervisor review of the WLF paper.
- Approve the UX direction (docs/UX.md: landing page, one page per item, five places) and the migration order.
- MCP route: `sudo sh /home/al/claude/osos/deploy/add-mcp-route.sh` when convenient.
- Hourly rate and currency for the finance ledger (blank until given).

## Proposed (author's idea, 2026-12-10) — awaiting author
- MyST as the documentation platform (design, technical docs, papers); the reader is the public site.
- Work tracking ("like Jira"): reuse Forgejo issues + project boards + milestones (already running, Git-linked); ideas stay in the graph, tasks are issues that cite idea/proposal IDs; boards per project. Compare briefly with Taiga, OpenProject, Plane before deciding.
