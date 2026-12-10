# Night review, 2026-12-10

Review by claude-fable-5-2, AI, unreviewed. Written 01:35 CET against build `aacd2dd`, from the direction log, the design and trial documents, the Git log, the live HTML of 16 pages and 375 px screenshots of 7. Not checked: dark theme, search, anything with people.

## 1. Did the work follow the author's direction?

Requests since "yes i want public editing in browser" (22:43 UTC):

| Request | Result | Evidence |
|---|---|---|
| Public editing in the browser | **Partly.** Local MediaWiki trial only; correctly held for approval | `docs/trials/mediawiki-report.md`; `/en/ask/` says "not open yet" |
| Explore a custom reader; record what was explored, kept, dropped | **Done** | `/en/explorations/`, 4e1582d. E-017 still says "in-progress" although the reader is now the public site |
| Commit periodically, work until morning | **Mostly.** 10 commits since 23:45 CET; 54 files uncommitted now (51 are date-only `.po` changes) | `git status` |
| All languages; English first, then automatic translation | **Partly.** Design updated (0d65442); pipeline not built | DESIGN §11 |
| If idle, translate; reuse Wikipedia's translations | **Partly.** Farsi Wikipedia leads for 89 of 96 topics (339e805); the rest of each page is English | `/fa/wiki-propaganda/` |
| Reuse first, then fork, then build | **Recorded, then strained.** Own code (Astro reader) became the public site; the reuse option (MediaWiki) stayed local | cc269fa |
| "When can I see your plans?" Proposal pages, user story and flow | **Partly.** Six proposals restructured with claims (b1f9eaf). No flow to *make* a proposal. Plans are in `docs/OVERNIGHT.md`, not on the site | `/en/video-explanations/` |
| Start with Q&A and a pol.is connector | **Partly.** Static Q&A live (794693e); pol.is local, simulated votes, linked from no page | `trial/polis/REPORT.md` |
| Questions, answers and FAQ | **Done as AI drafts.** 10 questions, 5 FAQ entries, none checked by a person | `/en/faq/`, `/en/questions/` |
| Light and dark theme, always | **Done, not verified here** | 942c98d |
| "New version much better, replace the old one" | **Done** | cc269fa |
| MyST as documentation platform; something like Jira | **Not done**; recorded as proposals, which fits a "maybe" | OVERNIGHT |

Nothing was contradicted outright. DESIGN line 49 says public editing is wanted "within a year"; that phrase is not in `direction.md`.

## 2. The five most serious problems now

1. **Farsi pages are mixed again**, the author's complaint of 18:25. `/fa/` is mostly English with a different layout from `/en/`. `/fa/wiki-propaganda/` has an English title, breadcrumb, menu and setting labels. *Fix:* hide the Farsi switch until the page frame and titles are translated, or translate those first.
2. **Taking part ends in "not open yet" everywhere.** "Search or ask" and "Ask a question" lead to a page saying you cannot. Every page says "ways to contribute will open soon", against DESIGN rule 11. Tasks T10 and T13 (P-3, P-6) cannot be completed. *Fix:* rename the link "How asking will work", remove "soon", open one working channel (decision 2).
3. **Nothing has been checked by a person, and the pages say so three to five times per screen.** *Fix:* one status line per page; the author checks the 5 FAQ answers and 5 showcase articles so that something is reviewed.
4. **Visible bugs.** Proposal detail pages print the heading "Claims {#claims}". On `/en/video-explanations/` the "details" link under "What this rests on" goes to `/en/idea-map/#claims`. `/en/ask/` links to `/en//`. The Versions menu shows internal commit messages ("W8: …"). The propaganda topic shows "Arguments (0)" while the graph holds 41 claims. *Fix:* one bug pass; plain summaries in Versions.
5. **Insider language and length.** `/en/decisions/` is about 134 phone screens tall (108,876 px). The landing page says "Its bug:" and "In the graph: 6 projects · 25 questions…". The Explorer opens on eight identical circles with cut-off labels. *Fix:* UX step M2 (decisions becomes an index); move counts to Progress; say "weakness" before "bug".

## 3. Scope creep and risks

- **Not asked for:** a 100,000-page synthetic benchmark; a full pol.is stack of ten containers (the first build filled the disk to 0 free).
- **Three systems for one maintainer:** MyST compiles, Astro renders, MediaWiki is proposed for editing.
- **Indexing:** `robots.txt` allows everything and no page has `noindex`, though the author said the site is shared with a few known people. Unreviewed AI text on Iran can be indexed.
- **Author identity:** the verbatim instruction log is public, typos kept. Names are redacted, but writing style can identify a person, which matters for Iran-related research.
- **Iran proposal:** it puts safety first (no participants inside Iran, ethics approval before data) but is an unreviewed AI draft.
- **Public write paths:** none found. Forgejo sign-up is disabled, `/mcp` returns 404, the trials listen on 127.0.0.1 only.

## 4. Decisions for the author, in priority order

1. Search engines: add `noindex` until a person has reviewed the site (recommended: yes, today).
2. First write path: a moderated message form with no account, before any wiki editing (recommended: yes; UX step M4).
3. Verbatim instruction log: keep public, or publish a typo-corrected version (recommended: corrected version while the Iran work is public).
4. MediaWiki for public editing, with the wiki database as the record for articles (recommended: defer until three people have tested the reader).
5. Who may check AI drafts, `osos/Q-011` (recommended: the author alone for now, under a pseudonym).
6. Farsi now or later (recommended: hide the switch for now).
7. Editor choice for the supervisor review (recommended: decide this week; it blocks the supervisor review).

## 5. Plan for the next day

1. Add `noindex`; stop the date-only `.po` changes; commit the rest.
2. Bug pass on problem 4; remove "will open soon".
3. The author reviews 5 FAQ answers and 5 showcase articles; mark them checked.
4. Fix or hide Farsi (decision 6).
5. Split `/en/decisions/` into an index plus item pages (M2).
6. Run the baseline test (M0: T1, T2, T3, T5, T7) with three friends on their phones.
7. Build the message form (M4) if decision 2 is yes.
