# Second review of today's builds: problems, history, knowledge, education, the Raise menu

By claude-fable-5-2 (AI), UX designer, 2026-12-16. **AI draft, not reviewed by a person.** Follows `REVIEW-2026-12-16-FABLE.md` and
`REVIEW-2026-12-16-EDUCATION.md`.

Looked at: the live site (`ososcience.duckdns.org`, build `008e131`) with Playwright (docker `osos-pw`) at 375 and 1366, English and
Farsi: the problems list and all 7 problem pages, `/what-is-science/` (a card opened, "Doubt" chosen), 4 of the 17 new wiki pages
(Bernays, publication bias, sanctions and science, vTaiwan), `/learn/` with one subject and one level page, and the editor as a guest
(`POST /edit/try`, the shared sandbox, one "needs evidence" thread raised at each width). Shots, page texts and measures are in
`dev/shots/2026-12-16/fable-review-2/`.
Measured on 56 page loads (14 pages, 2 languages, 2 widths): status 200, no sideways scroll, no script error, `rtl` on every Farsi page. All passed.
Not done: 13 of the 17 wiki pages, dark theme, screen reader, the sources behind facts, the Farsi text itself (the image has no
Persian font and I am not a native reader: layout and direction only), the editor in Farsi, the editor's Raise flow as a signed-in
reviewer (guest only), `tools/raise.py`.

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | Problems by area, 7 pages, "In simple words", Knowledge links | **Pass.** The first review's fixes I looked for are live (positions not "views", marks that differ, short summary on the list, answer words as a sentence, no builder notes); the cost bar and "Needs: your view" were not re-checked. Plain first, deeper second, counts honest. Links go one way only (ticket C1) |
| 2 | What is science as a history timeline | **Needs fixes.** Cards, folds and marking work in both languages. Every era is told twice, and the labels are explained only at the end |
| 3 | New wiki pages (4 of 17) | **Pass as pages, fails as connection.** Plain version reads well. No page links back to the problem that cites it; the bar marks them as Education |
| 4 | `/learn/` after R1 to R7 | **Pass.** All seven tickets are live. Two leftovers |
| 5 | Editor: Raise menu | **Pass, small fixes.** Works live for a guest at both widths. One thing has three names; phone sheet marks two items |

Against the author's asks:

| Ask | Finding |
|---|---|
| Plain for laymen, deep for experts | Met on problems (story, then the technical paragraph, then facts with sources and "More detail") and on wiki pages (plain version first, Wikipedia quote behind "Reading"). On the history page the plain layer is there twice |
| Everything connected | **Not yet.** Problem → Knowledge exists (10 to 14 links each). Nothing links Knowledge → Problem, Problem → Education, Education → Problem, or Problem → Ideas. Checked in the live HTML: 0 such links |
| Honest counts | Good on problems and learn. Two false counts on the history page, both corrected in data (below) |
| No internal ids or leaked notes | Four left: `T18` (fixed in data), `osos/Q-011` on every wiki page, "from prompt 55" in the page foot, `[no check yet]` |
| Farsi direction | Right everywhere checked. Wiki pages in Farsi keep English breadcrumbs and English names under "Connections" |

## What I changed (data only; not live until the next publish)

- `site/problems/*.yml` (6 files): the Knowledge list now starts with the topics closest to the problem (for "never published":
  Publication bias, Preregistration, Meta-analysis, Effect size first; before, they were places 10 to 13 after Peer review and Evidence).
  Same topics, new order.
- `site/problems-words.yml`: the spoken text of the station marks said "Problem: closed", which reads as "the problem is closed".
  Now "complete" and "started, not complete" (Farsi drafted by me, AI draft).
- `site/learn/history-of-science.yml`: Popper's card carried the label "Doubt", but choosing "Doubt" said "5 steps" and left him
  unmarked; Semmelweis carried "Evidence" and was not marked for it. Popper keeps "Test" only; Semmelweis is added to the Evidence list.
  The cards and the definition now agree for all six parts.
- `site/learn/paths.yml`: "Three questions on what you just read" stood above four questions. Now "A few questions" (en, fa).
- `site/learn/education.yml`: "Test T18 with real people" is now "A test with real newcomers: 4 of 5 can do it" (en, fa).

`learn_pages.py --check`: 0 faults. `tests/test_problems.py`: 19 of 21 pass; the two failures (`area-education` is drawn; 1 statement
where 6 are expected) assert things my edits do not touch, and look like tests older than today's data. Not run: the Playwright tests.

## Top tickets for the builder

| # | Size | What | Done when |
|---|---|---|---|
| C1 | M | **Close the loop.** (a) Wiki page: under "Connections", a group "Problems that rest on this" from the `knowledge` lists of `site/problems/*.yml`. (b) Problem page: a row "Learn it" with the courses or subject of the same area (personal teacher → Learning and teaching; propaganda → Media and propaganda; the three science problems → How science works), and "Ideas" with the ideas of the same category. (c) Subject page in Education: "Problems in this field" | Publication bias links to two problems; each problem page has at least one link to Education and one to Ideas, or says there is none yet |
| H1 | S | History: each era has a paragraph and then cards that say the same again (al-Razi and "Doubts about Galen" twice within one screen). The page is 12,000 px on a phone. Keep one sentence per era above its cards, or fold the paragraph | Phone page under 8,000 px; no fact told twice in one era |
| H2 | S | History: the label buttons (Claim, Evidence, Doubt...) sit on the first card with no word on what they are; the explanation is at the bottom. Put the six parts in one line above the first era ("Science has six parts; each step below added some") and move "Sixteen moments in about 2,400 years" above the first era's text, where it now stands below it | A reader knows what a label is before the first card |
| H3 | S | History: the cards' `adds` and the definition's `from` are two lists of the same thing and had drifted. Build one from the other, or make the check fail when they differ | One source; the check covers it |
| H4 | S | History references: the second entry is "(2015). Science, 349(6251)" with no author and no title | Open Science Collaboration and the title show |
| K1 | S | Wiki pages light up "Education" in the bar and show the basics row ("What is science? ..."). They are Knowledge | Knowledge is marked on `/wiki-*` |
| K2 | S | `(osos/Q-011)` shows in the plain-version note on every wiki page in full reading and in Farsi. Say it in words ("how AI drafts get checked") or drop it. Same for "from prompt 55" in the page foot | No record id as visible text on a reader page |
| K3 | S | Farsi wiki pages: breadcrumb and "Connections" names are English ("Iranian studies") while the same topics are Farsi a few lines above; the credit line is English | One language per page, except quoted Wikipedia text |
| K4 | S | Wiki pages: "Timeline" and "Discuss" are empty sections on every new page, and "Next" is a full-width button to the parent topic. Hide empty sections; make "Next" a plain "Up: Peer review" | No heading with nothing under it |
| L1 | S | Education subject page: `[no check yet]` after every objective; and each objective appears twice (under Objectives and under "In each level"). Say "no check yet" once for the list; keep the per-level lines in one place | Physics shows each objective once |
| E1 | S | Editor: one kind has three names: "This needs evidence" (menu), "Needs evidence" (card), "Claims" (filter), "new claim" (box). Use "Needs evidence" in all four | Same word in menu, card, filter |
| E2 | S | Editor phone sheet: "Ask a question" and "Propose an idea" are both highlighted on open (in the builder's shot and live) | One or no item marked |
| E3 | S | Editor phone: a new box opens below the existing threads in the sheet, under the keyboard. Open it on top, scrolled into view | The box being written is visible at 375 x 667 |
| E4 | S | Sandbox: the box says "Kept in the project's record. Not public." beside "deleted within a day"; the practice text does not mention Raise; the first list item was "s" (another guest's typing) when I arrived. Sandbox wording for the note, a "Raise" line in the practice text, and a reset of `try-me.md` when no one is in it | A guest sees a clean document that names Raise |
| P1 | S | Problem pages: "Owner: The maintainer of OSOS (not confirmed by the author yet)" on all seven. The bracket is a note to the author. Ask the author, then drop it | No open note to the author on the page |
| T1 | S | `tests/test_problems.py`: two stale assertions (above) | 21 of 21 |

## Notes

- Smaller things seen: every highlight in the editor is yellow whatever its type (the cards are coloured); the phone hint says
  "Select a sentence, then tap Comment" and does not name Raise; on `/learn/` "Today: 4 of 20 lessons of ours have a check" repeats its own measure.
- The first review's phone bar fix is live: the fifth platform is cut in half at 375, so the row reads as scrolling.
- My guest test left two "needs evidence" threads in the shared sandbox; they go with the daily clean-up.
- For the author: the area order on `/problems/` is Education, Open science, The platform, Digital democracy, Computational
  propaganda. Propaganda, the only problem with a study, positions and proposals, is now last. Fine if intended.
