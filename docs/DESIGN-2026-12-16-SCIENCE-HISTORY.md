# "What is science?" as history: the page, the data, the timeline

By claude-fable-5-2 (AI), designer and writer, 2026-12-16. **AI draft, not reviewed by a person.** Written today: the page text,
the data file and the check questions. Not built: the timeline component (section 4).

The author (2026-12-16, in plain English): "The definition and idea of what science is should be told chronologically,
historically. Many people before that had ideas that contributed to this evolution of understanding what science is."

## 1. The decision

- **The page is the thread, the data is the timeline.** `site/what-is-science.md` stays a Basics page within the 600-word limit
  of `tools/ux-lint.py` (586 words, average sentence 7.8). It tells the history in five eras and ends with the definition.
  The sixteen people and moments, each with a plain sentence, a fold of detail, quotations and sources, live in
  `site/learn/history-of-science.yml` in English and Farsi (about 1,900 English words). A builder draws them as a timeline.
- **Why not raise the limit.** The limit protects the first page a newcomer reads. A timeline in the text would need about
  2,500 words. As data it can be drawn, filtered, translated per field and reused. The limit is unchanged.
- **Why this is the first slice of I-053.** The author's refinement of 2026-12-16 asks for people "in the flow of history:
  pick a year, such as 1400, and see which scientists brought what". The file has exactly that shape for one question (what
  science is): `year`, `who`, `idea`, `sources`, and a `person` field waiting for profile pages. Other timelines (a field, a
  century) can use the same schema and the same component. `site/timelines/propaganda.yml` is the older cousin: one topic,
  events citing works, English only. The two should meet in one schema later (ticket H7); not now.
- **Page map.** The author named this page, so the text went here. The step records are knowledge about the world; when
  Knowledge gets claims with sources (`subject: world`), each step is a candidate record. Nothing was added to the landing.

## 2. What the reader sees

Order on the page, top to bottom: the step line, the lead, five era headings each with a short paragraph and (once built) the
cards of that era under it, the definition in six numbered parts, the bridge to open science, sources, the questions.

| Era (heading, id) | Steps |
|---|---|
| Reason and observation, about 350 BCE | Aristotle |
| Doubt the old books, 900 to 1300 | al-Razi, Ibn al-Haytham, al-Biruni (with Ibn Sina), Roger Bacon (with Grosseteste) |
| Test it and show it, 1600 to 1730 | Galileo, Francis Bacon, the Royal Society and its journal, Newton |
| No final proof, 1730 to 1900 | Hume, Whewell (the word "scientist"), Semmelweis (a case) |
| Science checks itself, 1900 to today | Popper, Merton, Kuhn, the replication crisis |

One card, closed: the year or years, the name, the place, one or two plain sentences (`idea`), and small labels for the parts
of the definition it fed (`adds`: Claim, Evidence, Doubt, Test, Others check, Correction). Open ("More"): the detail text, the
quotation if there is one with its work and translator, links to topic pages (`wiki`), the sources. The layman never has to
open anything; the expert finds dates, quotations and sources one tap away. No level tabs (retired, D-011): one fold.

The definition at the end is the same six labels in order. Choosing a label there (or on a card) marks the cards that fed
it, so the reader sees that "doubt" came from Rayy, Cairo and London, not from one place.

### 2.1 At 1366

A vertical line down the left of the text column (the right in Farsi), not a horizontal strip: sixteen cards do not fit
sideways and sideways scroll is banned by the tests. Years sit on the line in a narrow column (about 96px); cards fill the
rest of the 720px column. The line is drawn to scale only between eras (a visible gap with "about 1,200 years" between
Aristotle and al-Razi and "about 350 years" between Roger Bacon and Galileo): the gaps are part of the story.

### 2.2 At 375

The same vertical line at the edge, years above each card instead of beside it, cards full width. Touch targets at least
44px. The fold is a native `details` element so it works without JavaScript and with a keyboard.

### 2.3 Farsi and right to left

The line and the year column move to the right; everything uses logical properties (`inset-inline-start`,
`padding-inline`). Years in Persian digits, Gregorian, with "پیش از میلاد" for BCE; no Hijri or Solar Hijri conversion in
this slice (a wrong conversion is worse than none; ticket H6 asks a person). Latin strings ("Nullius in verba",
"Hypotheses non fingo") are wrapped in `bdi` with `lang="la"`. A Farsi quotation shows the line "translated from the English
translation, not from the original" (`words.fa.fa_quote`) whenever `quote.fa_note` is true. The card carries the same
"AI draft, no native speaker has checked" mark as the rest of the Farsi site.

## 3. People pages

No step has a person page today: `site/people/` holds one living member, and the wiki has topic pages. Every step has
`person: null` and shows no dead link. Missing, in order of use on this page: Aristotle, al-Razi, Ibn al-Haytham,
al-Biruni, Ibn Sina, Roger Bacon, Robert Grosseteste, Francis Bacon, Galileo, Henry Oldenburg, Newton, Hume, Whewell,
Semmelweis, Popper, Merton, Kuhn. (A wiki page on Edward Bernays was being added by another task today; he is not on this
timeline.) Under I-053 such a profile is "written by others from sources", and an idea is linked as "first proposed or
recorded by", never "owned by". Until then the cards link to topic pages that exist (logic, scientific method, evidence,
peer review, replication, philosophy of science and others, checked against `site/wiki/`).

## 4. Tickets for a builder

Sizes: **S** up to half a day, **M** one to two days. Order: H1, H2, H3, H4, H5. H6 and H7 wait for a person.

| # | Size | What | Done when |
|---|---|---|---|
| H1 | S | `tools/learn_pages.py --check` reads `site/learn/history-of-science.yml`: every step has `id`, `era` that exists, integer `year`, `who`, `when`, `idea`, `more` in en and fa, at least one source with an `https` address, `adds` keys from `parts`, `wiki` pages that exist, `person` null or a file in `site/people/`; every `eras[].anchor` is a heading of the page; every `arrives.parts[].from` names a step; `idea.en` is at most 40 words | A missing `fa`, a step with no source, a wiki page that does not exist or an era heading renamed in the `.md` stops the build with the step id in the message |
| H2 | M | The component: `learn_pages.py` injects, on `/en/what-is-science/` and `/fa/what-is-science/`, the cards of each era after the paragraph(s) under its heading (found by `anchor`), sorted by `year`; the six labels under the definition list. Server-rendered HTML, `details` for the fold, no words in the code: all from `words` in the data file. Idempotent like the strip. Styles in `shell/learn.css` with the `--ob-*` variables, logical properties only | With JavaScript off both pages show 16 cards in order under 5 headings; each opens; the page text is unchanged; a second build gives the same HTML |
| H3 | S | The line and the scale: the vertical line, the year column at 1366, the year above the card at 375, the two era gaps with their "about N years" text (computed from `year`, words from the data file), light and dark | Shots at 375 and 1366, en and fa, light and dark, in `dev/shots/`; no sideways scroll; contrast of year and label text at least 4.5 to 1 |
| H4 | S | The labels: choosing a part of the definition marks the cards in its `from` list and dims the rest; choosing it again clears; state is announced (`aria-pressed`), works by keyboard. Enhancement only (`shell/learn.js`) | Choosing "Doubt" marks al-Razi, Ibn al-Haytham, the Royal Society, Hume and Merton; with JavaScript off the labels are plain text |
| H5 | S | Farsi and tests: `bdi` for Latin and English strings, Persian digits, the quotation note, the AI-draft mark; `tests/pw_learn.py` covers both pages at 375 and 1366: 16 cards, direction, no English sentence inside a Farsi card, every source and wiki link answers 200 or is listed as outside; a Fable UX pass on the shots before publishing | The test passes; the shots go to the steward as a preview before the first publish (a redesign of a main page is shown first) |
| H6 | S | **A person who reads Farsi** checks the 16 Farsi steps, the names (رازی, ابن هیثم, بیرونی) and the three translated quotations; decides whether Hijri or Solar Hijri years are shown beside the Gregorian ones; a person with access checks the items of `left_out` against a library copy (Britannica and Iranica refused the fetch) | `fa_checked: true` with the name of the checker; each `left_out` item is either sourced and added, or stays out |
| H7 | M | Later, with I-053: person records for the 17 names of section 3 from sources; one timeline schema for this file and `site/timelines/propaganda.yml`; the same component on a "pick a year" page | Not started; needs the author's word, since I-053 is saved as an idea and not to be built |

## 5. What I changed from the brief, and why

- **The quotation of Ibn al-Haytham is not from the Book of Optics.** Sabra, who translated it, gives it as from the later
  "Aporias (Doubts) against Ptolemy". The page and the data say so. No date for the Optics is given: no source read today has one.
- **1665 was open publication, not peer review.** The Royal Society's own history dates refereeing to 1832. Saying that peer
  review is younger than the journal is more useful to the reader than the myth.
- **Popper is dated 1935**, as the Stanford entry dates the German book.
- **Al-Razi is in; Ibn Sina and Descartes are not steps.** Al-Razi's doubt of the greatest authority, from Rayy, is
  confirmed by the Stanford entry and is exactly the idea of this page. For Ibn Sina the famous claim (rules for testing
  drugs) could not be confirmed today, so he appears with confirmed facts inside the al-Biruni step, including his Persian
  book. Putting him on the line for his fame alone would be the myth-making the brief warns against.
- **Whewell is added**: the word "scientist" dates from 1833. It tells the reader that everyone before did science without
  the name.
- **Semmelweis is three sentences** and marked as a case, not as a new idea. The ulcer story left the page.
- **Four questions, not three**, one per idea tested (doubt of authority, publication, falsifiability, replication).

## 6. Not done, not checked

- No page was built, no shot taken, no person asked. The Farsi page falls back to English for 23 of 30 segments until
  `locales/fa/LC_MESSAGES/what-is-science.po` is translated (4 more are fuzzy).
- The video script that follows the old Semmelweis page was not touched.
- Several statements rest on one secondary source: al-Biruni on MacTutor, Merton on the Berkeley summary, al-Razi's control
  group on one historian as reported by the Stanford entry. Each is worded as that source's statement.
- The selection is one AI's reading of one day. It is thin on China and India, on women, and on the 1800s (statistics,
  the controlled trial). A historian of science should review it before it is called more than a draft.
