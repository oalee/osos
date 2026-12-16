# Education as a full platform: levels, subjects, courses, lessons

By claude-fable-5-2 (AI), UX and system designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.
It replaces section 4 of `docs/DESIGN-2026-12-16-PLATFORMS.md` (three paths) as the plan for `/en/learn/` and `/fa/learn/`.

The author (2026-12-16, in plain English): "Education needs to be full educational content: categories, videos; imagine a
university's educational content, but also for high school and middle school. The idea is big. So under each part, write what the
idea is, then show the implementation and the objectives."

Read for this: PAGE-MAP, the Platforms design (4), I-017, I-049, I-053, I-058, I-059, the ways W-1 to W-3, the knowledge tree
project, `videos.yml`, `vision.yml`, the Data and API design (2.3), and what the builder shipped: `site/learn/paths.yml` (3 paths,
18 steps, words in en and fa), `site/learn/checks/` (4 pages, 3 questions each), `tools/learn_pages.py`, `shell/learn.js/css`,
`tests/pw_learn.py`, the outside-video card (E8). Licence pages were fetched today; what did not load is said in section 3.
Not done: no page was built, no outside lesson was picked, no person was asked. Sizes: **S** up to half a day, **M** one to two days.

## 0. The answer on one page

- **Four tiers:** level, subject, course, lesson. Today's "path" becomes a course and today's "step" a lesson; nothing built is
  thrown away. Four levels: Middle school, High school, University, For everyone. Fifteen subjects, each tied to a UNESCO field.
- **Every part carries three things:** the idea, the objectives, the implementation. The implementation is counted from the data,
  never typed, so it cannot flatter. An empty part shows its idea and objectives and says "Not started". There is no dead link.
- **We do not write a university. We curate one.** Our own lessons cover what nobody else covers in our way: how science works,
  open science, propaganda, our own studies (I-059). For mathematics, physics and the rest, a lesson points to an open course
  somewhere else, chosen by a person (I-058). Most of those licences allow a link and a player, and forbid copying, AI rewriting
  or both.
- **Farsi is the gap and the reason.** No open Farsi school content could be confirmed today. Our own Farsi lessons are worth more
  than our English ones.
- **Slice 1 (one to two days):** the structure and the three-part pattern for the platform, all four levels and all fifteen
  subjects; filled for two subjects from the three paths that exist, plus one course on the WLF study. No outside content yet.

## 1. Structure

### 1.1 Levels

| Id | Shown as | Standard (ISCED 2011, names read today on Eurostat's ISCED page) | Meaning here |
|---|---|---|---|
| `everyone` | For everyone | none: no schooling assumed | The default. Adults and anyone curious. Today's three paths |
| `middle-school` | Middle school | Level 2, "Lower secondary education" | Roughly ages 12 to 14 (ages differ by country; not checked for Iran today) |
| `high-school` | High school | Level 3, "Upper secondary education" | Roughly ages 15 to 17 |
| `university` | University | Levels 6 and 7, "Bachelor's or equivalent level", "Master's or equivalent" | First-year courses first |

A level is a label on a course, not a separate site and not a version of a text. One course may carry two levels. The reader
setting "For everyone / Academic" (D-025, W-1) stays what it is: two depths of one text. It is not multiplied by four.

### 1.2 Subjects

Standard: **ISCED-F 2013** (UNESCO Institute for Statistics): 11 broad fields, 29 narrow, about 80 detailed. The broad names below
were read today on Eurostat's page; the UNESCO PDF address returned 404. ISCED-F classifies fields of study, mainly after school.
**No international standard list of school subjects was found**, and national curricula differ, so one subject list serves all
levels, in everyday names, each with its broad code. The builder adds the narrow code from the UNESCO manual, not from memory.

| ISCED-F broad field (code) | Subjects here (id) |
|---|---|
| 00 Generic programmes and qualifications | **How science works** (`science`): our own cross-field subject; nearest code |
| 01 Education | Learning and teaching (`education`) |
| 02 Arts and humanities | Language and literature (`language`); History, philosophy and arts (`humanities`) |
| 03 Social sciences, journalism and information | Society and politics (`society`); **Media and propaganda** (`media`) |
| 04 Business, administration and law | Economy and law (`economy-law`) |
| 05 Natural sciences, mathematics and statistics | Mathematics and statistics (`mathematics`); Physics (`physics`); Chemistry (`chemistry`); Biology (`biology`); Earth and space (`earth-space`) |
| 06 Information and Communication Technologies | Computing (`computing`) |
| 07 Engineering, manufacturing and construction | Engineering (`engineering`) |
| 09 Health and welfare | Health and medicine (`health`) |
| 08 Agriculture..., 10 Services | No subject yet; added when someone brings a course |

In data the field is called `field`, not `subject`: `subject: world | platform` already exists on records (ticket KI1).

### 1.3 Courses, lessons, and how a learner moves

- **Course:** an ordered list of lessons with a start and an end, in one subject, for one or two levels. Three exist (the paths).
- **Lesson:** one sitting. One of three kinds: **ours** (a page or video of ours, with the strip, the check and the tick that
  exist), **link** (a section of an open course elsewhere; we show a card, the learner reads it there), **embed** (a video by
  someone else, in its maker's player, loaded on a tap: the E8 card). A link or embed lesson has its own small page.
- **No "unit" tier.** A long course is split into two courses. Four tiers are already one more than today.
- **Three ways in,** all on the home page: **by question** (the search box that exists; it now also finds subjects and courses),
  **by subject**, **by level**. Level and subject cross on the subject page, as stacked sections, not tabs (level tabs were
  rejected, E-004). The home page remembers nothing about the learner; a level is chosen by walking into it.
- **Check:** unchanged. Three questions per own lesson, answers in the browser, never sent. Outside lessons get no questions
  from us until a person has read or watched them in full; a course objective without a check is marked "no check yet".
- **Farsi:** every title, idea and objective in `en` and `fa`. A lesson shows the language of what it opens ("English", "فارسی").
  The Farsi home lists Farsi lessons first and never hides that the rest is English.

Addresses: `/en/learn/` · `/en/learn/level/<id>/` · `/en/learn/subject/<id>/` (sections `#everyone`, `#high-school`...) ·
`/en/learn/<course>/` (exists) · own lesson: the page itself with the strip (exists) · outside lesson: `/en/learn/<course>/<n>/`.

## 2. The three-part pattern

One block, the same on the platform, a level, a subject and a course. It is what a university course page already has
(description, learning outcomes, syllabus), so it is not meta text in the learner's way.

```
THE IDEA            one or two sentences: what this part should be when it is whole. Typed, en and fa.
OBJECTIVES          "After this you can:" 2 to 5 lines, each starting with a verb that can be checked
                    (name, explain, tell apart, calculate, find the fault in). Each line ends with how it is
                    checked: [3 questions] or [no check yet]. Typed, en and fa.
IMPLEMENTATION      a state word and counts, computed by the builder from the data:
  ● Not started       no lesson. The line says so. Nothing to click except "Suggest a course".
  ◐ Started           n courses · n lessons (n ours, n elsewhere) · n videos · n in Farsi · n reviewed by a person
  What comes next:    one typed line, optional, with no date.
```

Rules: the state word and every number come from the build; a typed "started" is a build error. "Reviewed by a person" is counted
too and is 0 today almost everywhere: the block shows it. Colour is never the only sign (word plus mark). The idea is the end
state; "how we get there" stays out of it (the author's split on the vision page, 2026-12-16). Order on a page: for a part with
lessons, the idea is the lead, the lessons come next, objectives and implementation follow. For an empty part the three blocks
are the page.

**Objectives for the platform itself** (measurable, each with today's value on the page):
1. A newcomer finishes a course unaided and can retell its last step: 4 of 5 people (W-3, task T18). Today: not tested.
2. Every subject at every level has at least one course a person has reviewed. Today: 0 of 60.
3. Every own lesson has a check and a Farsi version a native speaker has read. Today: 4 checks of 18; 0 Farsi checked.
4. Every outside lesson was read or watched in full by a named person, with its licence recorded. Today: none exist.

## 3. Content strategy

### 3.1 What each source allows (fetched 2026-12-16; our own text is CC BY, so NC and SA text cannot be merged into it)

| Source | Read today | Link | Embed | Copy or adapt | Use with an AI |
|---|---|---|---|---|---|
| **OpenStax** (books *Physics*, *College Physics 2e*: preface and footer; `openstax.org/tos`) | "Creative Commons Attribution-NonCommercial-ShareAlike 4.0"; the terms: each work under its own CC licence. The licence page showed only the title "An update on OpenStax licensing" | Yes | Text only, no player | Only as NC-SA, credited, apart from our text. Not planned | **No.** "This book may not be used in the training of large language models"; generative AI use needs written permission. So no AI summary or AI translation of it |
| **MIT OpenCourseWare** (`ocw.mit.edu/pages/privacy-and-terms-of-use/`) | CC BY-NC-SA 4.0 | Yes | Its lecture videos, in the host's player | Only as NC-SA, credited | Allowed with conditions: attribution; "AI models trained on OCW content shall be used for non-commercial purposes"; same licence |
| **Khan Academy** | Its terms and help pages did not load (script error, 403). From search results of its help pages only: CC BY-NC-SA for videos and exercises, embedding allowed with a link back, no use to "train, test, or develop AI models". One library guide says the CC notice was removed | Yes | Probably; **a person reads the terms in a browser first** | No, until confirmed | No |
| **CK-12** (`info.ck12.org/terms-of-use`) | No CC licence named in the terms; a separate "Curriculum Materials License" (not read). No commercial use; "strictly prohibited from scraping"; no automated access; no use "to build or train artificial intelligence" | Yes, by hand | No | No | No |
| **Wikiversity** (`Wikiversity:Copyrights`) | CC BY-SA and GFDL; reuse and change allowed, also commercially, with credit and the same licence | Yes | n/a | Yes, on a page marked BY-SA, never mixed into CC BY text | Nothing stated on the page read |
| **Kolibri** library | Its library and catalogue pages did not load. From memory: each channel carries its own licence. A forum thread says a Khan Academy Farsi channel was discussed, not made | n/a | n/a | Per channel, unread | Unread |
| **Video sites** | Read by the builder for E8 (note in `paths.yml`): the embedded player only, no download, no overlay | Yes | Yes, on a tap | No | No |
| **Farsi Wikibooks** (`fa.wikibooks.org`, copyright page) | CC BY-SA 4.0 | Yes | n/a | As for Wikiversity | Nothing stated on the page read |

**What Farsi has.** Confirmed today: Farsi Wikibooks (BY-SA), and our own 4 Basics pages and 96 wiki pages in Farsi, all AI
translations no native speaker has checked. Found by search only, not confirmed: Khan Academy in Persian (the site did not load; a
volunteer project is named KelaseDars); MIT BLOSSOMS school videos in Farsi (a Canadian OER directory says CC BY-NC-SA; BLOSSOMS'
own page states no licence). Not looked at: Iran's national textbooks and the large Iranian course sites; I know of no open licence
on either. Also: the big video sites are blocked or slow for many readers in Iran, so an embed is never the only form of a lesson.

### 3.2 Who fills what

| Subjects | Middle and high school | University | For everyone | Farsi |
|---|---|---|---|---|
| Mathematics, physics, chemistry, biology, earth and space | **Link** (OpenStax, CK-12, Khan Academy) and **embed** (I-058) | **Link** (OpenStax), **embed** (MIT OCW lectures) | Our 6 wiki overviews as reading, plus embeds | Nearly nothing open confirmed. A person checks Khan Academy Persian and BLOSSOMS first |
| Computing, engineering, economy and law, health | Link and embed | Link (MIT OCW, OpenStax) | Wiki overviews | Not started |
| Language, humanities, society | Link (Wikiversity, OpenStax) | Link | Wiki overviews | Farsi literature and history: needs Farsi sources and Farsi people. Not started |
| **How science works** | **Ours:** a simpler course written for schools, reviewed by a teacher | **Ours:** research methods, replication, peer review, with our papers (I-059) | **Ours, exists:** 2 courses, 11 lessons | **Ours, exists** as AI translation |
| **Media and propaganda** | **Ours:** media literacy for schools, after review | **Ours:** computational propaganda; the WLF study as a worked example (I-059) | **Ours, exists:** 1 course, 7 lessons, 1 video; 4 series videos in draft | **Ours;** the first Farsi video is the next one worth making |
| Learning and teaching | n/a | Ours: 5 sourced topics of the knowledge tree, on preview until a person approves | Wiki overviews | Not started |

So of 60 subject-level cells, about 6 are ours to write. The other 54 are a catalogue: honest work, but a person's hours, one
lesson at a time. The tree of science through time (I-017) and past scientists (I-053) stay ideas; a course may later be one walk
through that tree.

## 4. Screens

Words come from `site/learn/*.yml`. RTL: every mockup mirrors; marks sit at the inline start; Previous and Next swap sides with
their arrows; numbers stay Western in `en`, Persian in `fa`; `·` lists keep logical order. No pictures for decoration, no points.

### 4.1 Education home, 375

```
Education
Learn about a topic, step by step, from where you are.
[ What do you want to learn?                     ]
Start here
  How science works · 4 lessons · For everyone   ›
By subject
  ◐ How science works        2 courses          ›
  ◐ Media and propaganda     2 courses          ›
  Not started yet (13)                          ⌄
     Mathematics and statistics  ·  Physics  ·  ...     (each opens its idea and objectives)
By level
  For everyone ◐   Middle school ○   High school ○   University ◐
About Education                                   (the three-part block)
  The idea        One open school for every subject, from middle school to university, in your language.
  Objectives      1. A newcomer finishes a course unaided · today: not tested          2. ... 3. ... 4. ...
  Implementation  ◐ Started · 4 courses · 21 lessons, all ours · 2 videos · 0 reviewed by a person
                  2 of 15 subjects have a course. Farsi: AI translation, not checked.
                  Next: lessons from open courses elsewhere, each chosen by a person.
```

### 4.2 Education home, 1366

```
Education                                              [ What do you want to learn?            ]
Learn about a topic, step by step, from where you are.
┌ Start here ──────────────────────────┐  ┌ By level ─────────────────────────────────────────┐
│ How science works                    │  │ For everyone ◐ 3 courses    Middle school ○ not started │
│ 4 lessons · Read · For everyone    › │  │ University ◐ 1 course       High school ○ not started   │
└──────────────────────────────────────┘  └───────────────────────────────────────────────────┘
By subject
 ◐ How science works  2 courses  ›     ◐ Media and propaganda  2 courses  ›
 Not started yet:  Mathematics and statistics · Physics · Chemistry · Biology · Earth and space · Computing · ...
About Education     The idea │ Objectives (4, each with today's value) │ Implementation ◐ Started · counts · Next
```

### 4.3 A level (High school), 375 and 1366: an empty part

```
Education › High school
THE IDEA         What a high school teaches, open to anyone: every subject as short courses, each lesson with a
                 video, a text and a check, in Farsi and English.
OBJECTIVES       After this level you can:
                 · follow a first-year university course in the subject you chose          [no check yet]
                 · tell a claim with evidence from one without                             [no check yet]
IMPLEMENTATION   ○ Not started. No course is written or chosen for this level.
                 Next: links to open high school courses, each read by a person first.
                 Until then: courses for everyone ›          Suggest a course ›
```
At 1366 the three blocks stand in three columns under the title; below them, when courses exist, the subjects of this level
with their courses. A level with courses (For everyone) lists subjects, each with its courses, before objectives.

### 4.4 A subject (Media and propaganda), 375

```
Education › Media and propaganda
How people are persuaded in public, and how to see it happening.              (the idea, as the lead)
For everyone
  How propaganda works       7 lessons · Read, Watch · 1 video        ›
University
  A study of propaganda on Persian Twitter   4 lessons · Read, Watch  ›
Middle school · High school
  ○ Not started. A course for schools needs a teacher's review first.
OBJECTIVES       After this subject you can:
                 · name three techniques of persuasion in a post you are shown    [no check yet]
                 · say what a study measured and what it could not show           [no check yet]
IMPLEMENTATION   ◐ Started · 2 courses · 11 lessons, all ours · 2 videos · 0 reviewed by a person · 0 checks
                 Next: the four series videos (in draft); questions for each lesson.
Field: Social sciences, journalism and information (ISCED-F 03)
```
At 1366: the level sections in the main column (about 800 px), objectives and implementation in a side column that stays in view.

### 4.5 A lesson, 375 (ours: the page with the strip that exists; elsewhere: this card page)

```
How science works · lesson 2 of 4        ‹ Previous   Next ›        |   Motion · lesson 3 of 9   ‹ Previous  Next ›
After this you can: say what "open" adds to science                  |   After this you can: read a distance-time graph
[Know this already? Check yourself and skip]                         |   ┌ A lesson from another site ─────────────┐
...the page text, plain first; For everyone / Academic...            |   │ Physics, section 2.3 · OpenStax         │
Check yourself (3 questions)                                         |   │ Text · English · about 20 min           │
[Move on]  [Stay here]      Go deeper: sources · Knowledge           |   │ Licence: CC BY-NC-SA 4.0                │
                                                                     |   │ Chosen by <name>, 2027-01-10: covers    │
                                                                     |   │ graphs; leaves out acceleration         │
                                                                     |   │ [Open it there ↗]                       │
                                                                     |   └─────────────────────────────────────────┘
                                                                     |   [Done]  [Move on]     no questions from us yet
```
At 1366 the strip spans the text column; an embed card is 16:9, at most 720 px wide, and loads the player only on the tap.

## 5. Data

Now, in `site/learn/` (YAML in Git, read by `tools/learn_pages.py`):

```yaml
# education.yml: the platform part            # levels.yml, fields.yml: the same three keys per entry
idea: {en: "...", fa: "..."}
objectives:
  - {text: {en: "...", fa: "..."}, measure: "W-3 task T18: 4 of 5", today: {en: "not tested", fa: "..."}}
next: {en: "...", fa: "..."}                  # optional. No `state`, no counts: the builder computes them
# levels.yml
levels: [{id: high-school, isced: [3], title: {en, fa}, idea: {en, fa}, objectives: [...], next: {en, fa}}]
# fields.yml
fields: [{id: media, isced_f: "03", isced_f_narrow: null, title: {en, fa}, idea, objectives, next, wiki: [wiki-propaganda]}]
# paths.yml: `paths:` stays the list of courses; each gains
  - id: how-propaganda-works
    field: media
    levels: [everyone]
    objectives: [{text: {en, fa}, check: wiki-propaganda}]     # check: a checks/<page>.yml, or null = "no check yet"
    steps:
      - {page: wiki-propaganda}                                # ours (exists)
      - {video: wlf-propaganda}                                # ours (exists)
      - {link: {source: openstax, url, title: {en, fa}, lang: en, minutes: 20, covers: {en, fa},
                picked_by: "<person id>", picked_on: "2027-01-10"}}          # slice 2
      - {embed: {source: mit-ocw, url, by, minutes, lang, captions, covers, picked_by, picked_on}}   # today's `outside`
# sources.yml: one entry per outside source: the row of 3.1 as data
sources: [{id: openstax, name, licence: "CC BY-NC-SA 4.0", read_on: "2026-12-16", read_at: "<address>",
           allows: {link: true, embed: false, adapt: false, ai: false}, note: {en, fa}}]
```

Check rules (stop the build): a course names a field and a level that exist; a `link` or `embed` names a source whose `allows`
permits it, and has `picked_by` (a person id, never an AI) and `picked_on`; a source's `read_on` is not older than a year; no
course id is `level` or `subject`; every `en` has a `fa`; an objective's `check` file exists. The words "course" and "lesson"
replace "path" and "step" in `words` only; the keys `paths` and `steps` stay, so the built code keeps working.

Later, in the one store (`docs/DESIGN-2026-12-16-DATA-AND-API.md` 2.3): three new kinds, `field`, `course`, `lesson`, one file per
record; `level` stays a short enum in `extra`. Links that exist are enough: lesson `part-of` course, course `part-of` field,
lesson `about` topic (so Knowledge can say "learn this"), lesson `depends-on` lesson, lesson `cites` work (the outside source,
with its licence in `extra`). `idea`, `objectives`, `next` go to `extra` of field and course; translations use the schema's
`translations` state (`machine`, `checked`). Move only after the migration tickets of that design; not before.

## 6. Tickets for a Sonnet builder

**Slice 1: the structure with the three-part pattern (one to two days).** Order: L1, L2, L3, L4, L5, L6. No outside content.

| # | Size | What | Done when |
|---|---|---|---|
| L1 | S | `site/learn/education.yml`, `levels.yml` (4), `fields.yml` (15, broad ISCED-F code; narrow code from the UNESCO manual or null): idea, 2 to 4 objectives, optional next, in en and fa (Farsi marked AI draft). Ideas and objectives are drafted from sections 1, 2 and 4 here and shown to the author before publishing | Check: every entry has idea and objectives in both languages; no typed state |
| L2 | S | `paths.yml`: `field`, `levels`, `objectives` on the three courses; a fourth course, university, field `media`: the WLF study (overview, method, the case page, the video `wlf-propaganda`); `learn_pages.py` learns to resolve a project page and a case page as a step. Words: course, lesson | Check passes; every step resolves; four courses |
| L3 | M | `learn_pages.py`: one function for the three-part block (state and counts computed: courses, lessons by kind, videos, Farsi, reviewed by a person, checks); pages `/learn/level/<id>/` (4) and `/learn/subject/<id>/` (15) in en and fa; a field with no course lists its wiki overview pages as "Reading" if they exist | 38 new pages; an empty part has no link except "courses for everyone" and "Suggest a course" |
| L4 | M | The home of 4.1 and 4.2: start, by subject (started first, "Not started yet" folded), by level, the block; the search box also finds fields and courses; course pages get the block; `learn.css` for the block at 375 and 1366, RTL | Home at 375: "Start here" within the first screen |
| L5 | S | Checks of section 5 in `learn_pages.py --check`; PAGE-MAP row for Education updated (levels, fields, the block, where its words live) | A typed state, a missing `fa`, a course id `level` each stop the build |
| L6 | S | `tests/pw_learn.py`: the new pages at 375 and 1366 in en and fa, no sideways scroll, no link answering other than 200, state word matches the data; shots; a Fable UX pass; **the shots go to the author before publishing** | Author has seen them |

**Slice 2: the first outside lessons (about a week, most of it a person's time).**

| # | Size | What | Done when |
|---|---|---|---|
| S1 | S | `sources.yml` from the table of 3.1; a person opens the Khan Academy and Kolibri pages that did not load and corrects the rows | Every row has `read_on` and an address a person opened |
| S2 | M | `link` and `embed` steps: the card page of 4.5, Done and Move on, the strip, the tick; `outside` renamed to `embed` with the old key still read | A course of only outside lessons can be walked on a phone; no request to another site before a tap |
| S3 | M | **A person**, not an AI, picks one first course: suggested, Physics for high school, 6 to 9 lessons, each read or watched in full, with `covers` | One course; every lesson has `picked_by` |
| S4 | S | Questions for the 7 lessons of How propaganda works; the level pages show objectives with their checks | 11 own lessons have checks |
| S5 | S | Task T18 with one real person on one course, written down (still open from E7) | One test recorded |
| S6 | S | A person who reads Farsi checks whether Khan Academy Persian and BLOSSOMS Farsi exist, load from Iran, and under which licence | Two rows in `sources.yml` |

**Later, not sized:** a school version of How science works with a teacher's review; a Farsi video for each own course (I-059); the
records migration; Kolibri-style offline packs; prerequisites computed from the graph (I-020); the tree through time (I-017).

## 7. Where I disagree with the author

1. **"A university's educational content" cannot be written here, and should not be.** OpenStax, MIT and others already wrote
   it. What does not exist is a map of it in Farsi and English with one shape, honest about quality, plus the subjects only we
   teach. So: a catalogue with a small core of our own. Even the catalogue is slow: every outside lesson costs a person's time
   (I-058: an AI must not pick from titles), and no licence read today lets an AI rewrite or translate the material, except MIT's
   under conditions.
2. **Sixty cells, two filled, is an empty building.** The author asked for the idea to be shown where nothing exists, and it will
   be. But empty subjects are folded under "Not started yet" on the home page, and the started ones lead. A visitor should meet
   something to learn before a list of what is missing.
3. **Middle school means children.** No text here was reviewed by a person, and none was written for a 12-year-old (I-049: "no
   version for children exists"). Slice 1 shows the idea and objectives for the two school levels and "Not started". Our own
   school courses wait for a teacher's review. Nothing changes about data: no accounts, nothing sent.
4. **It is not a school curriculum.** No country's curriculum is followed, Iran's included, and nothing leads to a certificate.
   The pages must not suggest otherwise; "High school" means "at the level of", and the level page says so.
5. **"Measurable" is only true where there is a check.** Without accounts we cannot count what learners achieve, and I would keep
   it so. Objectives are measured two ways: questions in the browser, for the learner alone, and tests with a few real people
   (W-1 to W-3 are all still untested). An objective with neither says "no check yet".
6. **More structure before one person has walked one course repeats 2026-12-11.** Slice 1 is structure the author asked for and
   is cheap. But S5, one real learner, should come before any second batch of courses.
7. **Videos per lesson: not as a rule.** Two of our videos are current and four are drafts. A lesson without a video is a lesson;
   an embed is never the only form, because the video sites are filtered for many Farsi readers.

## 8. What I did not do or could not check

- The UNESCO PDF of ISCED-F, Khan Academy's terms, the Kolibri library and OpenStax's licence announcement did not load. The rows
  say what was read instead. Narrow ISCED-F codes and school ages are left for the builder to take from the source.
- No Farsi source was opened by someone who reads Farsi; the Farsi mockup words are not written here.
- The counts in the mockups (4 courses, 21 lessons) assume ticket L2 as written; the builder's computed numbers win.
- I did not measure whether the three-part block helps a learner. It is the author's request, shaped to do little harm.
