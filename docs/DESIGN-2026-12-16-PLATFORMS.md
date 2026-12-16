# The platforms, the bar that names them, and Education

By claude-fable-5-2 (AI), UX and system designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.

It answers the author (2026-12-16): Knowledge is not good; Education comes first, "a place where everyone can learn about
anything"; ideas and discussions, collaborative writing and the rest are each a platform; the vision's points link to them; all
of them, Git and the editor too, are in the top bar, each clickable.

Read for this: `docs/PAGE-MAP.md`, `site/map/views.yml` (`doors:`), `shell/topbar.js`, `shell/topbar.css`, `site/landing.yml`,
the goal and ways W-1 to W-3 in `site/map/graph.yml`, `docs/DESIGN-2026-12-16-DATA-AND-API.md`, `videos.yml`, the author's
earlier verdicts on the Learn view and level tabs. Measured today on the preview (127.0.0.1:8094) with Playwright at 375, 1024
and 1366: the bar's widths and the Knowledge page. Fetched today: the pages in section 4.4.
Not done: no bar was built, so every width in section 2 is arithmetic from today's measured labels, not a measurement of the
new bar. Sizes: **S** up to half a day, **M** one to two days.

## 0. The answer on one page

- **Eight platforms, one bar:** Education, Knowledge, Ideas, Problems, Projects, Writing, Code, People. Each is one click away
  on every page at every width. They are eight doors into **one record store**, not eight systems.
- **The bar fits** in one row at 1366 and at 1024 (search, Versions and theme give way first). On the phone the eight sit in
  the bottom bar as one row that scrolls sideways, with Add pinned.
- **Vision:** only the first link changes: "learn about anything" goes to Education instead of Knowledge.
- **Education, first version:** one page that asks "What do you want to learn?", three ordered paths, each step = watch or
  read, then check yourself, then move on. It reads the wiki, the Basics pages and the videos; it copies nothing.
- **Knowledge** is weak because it poses as a learning page and is wrapped in five layers of workspace chrome. Two small fixes
  now, the real redesign after Education.
- **Disagreements** are in section 6. The main ones: no separate Discussions door yet, two levels instead of a scale, and
  "learn about anything" is not true of the content we have.

## 1. The platform family

| Platform (en / fa) | Its job, in one line | Address | Today |
|---|---|---|---|
| **Education** / آموزش | Learn a topic in order, from what you know to what you want | `/en/learn/` (new) | **Not built.** Pieces work: the Basics path (4 pages), wiki (96 topics, AI-written, not reviewed), video pages, two levels (D-025) |
| **Knowledge** / دانش | Look up what is known and what is not written yet, with sources | `/explore/#/knowledge` | Working, read-only. Faults in 4.5 |
| **Ideas** / ایده‌ها | Bring an idea, see who said what, discuss it | `/explore/#/ideas` | Read-only. Writing (`/say`) is off; nothing a reader wrote has ever been published |
| **Problems** / مسئله‌ها | Solve a problem together: facts, views, proposals | `/en/problems/` | Read-only, English only (`/fa/problems/` answers 404 on the preview) |
| **Projects** / پروژه‌ها | Do research in the open: proposal, method, data, paper, costs | `/en/projects/` | Working, read-only; cases live here |
| **Writing** / نوشتن | Write a paper or a script together, with comments | `/edit/` | **Invite-only.** The address answers with a page that says so |
| **Code** / کد | Every file and every change (Git, Forgejo) | `/git/` | Working. Reading is open, writing needs an account. No shared bar there, English only |
| **People** / افراد | Who is here and what each person brought | `/explore/#/people` | Read-only, one person. Profiles of scientists of the past: not built |

Farsi words are an AI draft, not checked by a native speaker.

Not in the bar, and where they go: **Wiki, Basics, Videos** are what Education shows (their addresses stay). **Cases** are under
Projects. **The platform itself** (`/explore/#/osos`), **Versions, Dashboard, Decisions, Costs** go to the footer list
(`PARTS`); Versions also keeps its control (section 2). **Discussions** is not a place of its own: see 6.2.

**How they connect.** The data design stands: one record store in Git, one schema, one id form (`scope/local`), many views. A
platform is a set of views plus a default kind: Education reads topics, pages, videos, paths; Knowledge reads topics, works,
claims; Ideas reads ideas and their discussion steps; Problems reads problems and proposals; Projects reads projects and
deliverables; Writing and Code open the same files; People reads persons and what links to them. So a record has one home and
every other platform links to it (PAGE-MAP rule 3): a lesson links to its topic in Knowledge, a topic lists the ideas and
problems about it, a problem links to its project, a project to its paper in Writing and its repository in Code, and every record
to its person. One search, one account (later), one bar.

## 2. The bar

### 2.1 Data

The bar still names nothing itself. `doors:` in `views.yml` becomes the eight rows, in the order above, with new fields:

```yaml
- {id: education, label: Education, label_fa: "آموزش", target: "/en/what-is-science/", state: partial, note: "basics", note_fa: "مبانی",
   match: ["/en/learn/", "/en/what-is-science/", "/en/what-is-open-science/", "/en/what-is-open-source/", "/en/wiki/", "/en/video/"]}
- {id: writing, label: Writing, label_fa: "نوشتن", target: "/edit/", state: invite, note: "invite", note_fa: "با دعوت", match: ["/edit/"]}
- {id: problems, label: Problems, label_fa: "مسئله‌ها", target: "/en/problems/", note_fa: "English", match: ["/en/problems/"]}
```

`state`: `open` (default, no note), `partial`, `invite`. `note` is the small honest label, at most 8 letters. There is no state
"not built": a platform that has no page that answers is not put in the bar. Until slice 2 ships, Education points to the Basics
path, the one path that exists, and says "basics". `/explore/#/osos` and `/en/case/` move into the `match` of Projects;
`/en/people/`, `/explore/#/me` stay with People; `/explore/#/r/topic/` stays with Knowledge.

### 2.2 Does it fit?

Measured today (16 px, weight 550, 12 px side padding): People 71, Platform 82, Projects 80, Knowledge 99 px; brand ends at 89;
Add 71, Versions 90, theme 62, language about 70; gaps 10. Estimated for the eight labels: 97 + 99 + 62 + 90 + 80 + 76 + 62 +
71 + gaps = about **650 px**. The note sits under its word (11 px), so it costs no width.

- **1366:** 89 + 650 = 739; Add, Versions, language, theme and gaps = 359; the search box gets about **260 px** (about 340 on a
  page without the language button). It fits in one row, if the search box may shrink to 160 (today its basis is 220 and the bar wraps).
- **1024:** 739 + 359 = 1098. **It does not fit.** So below 1280: labels at 15 px with 10 px padding (about 590), search
  becomes its icon, "+ Add" becomes "+", Versions and theme move into one "more" menu. 89 + 590 + 44 + 44 + 70 + 44 + gaps and
  padding = about **950**. Fits with about 70 px to spare.
- **Farsi and longer words:** the row of platforms never wraps. If it is still too wide it scrolls sideways inside the bar,
  with the current one in view. The test (B6) fails if that is needed in English at 1024 or 1366.
- **375:** eight words cannot be on one line of a phone. See 2.4.

I did not group them under a menu: the author asked for each to be clickable, and a menu makes eight things two taps.

### 2.3 Desktop

```
1366
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ OSOS  Education [Knowledge] Ideas  Problems  Projects  Writing  Code  People   [ Search…      ] [+ Add] [Versions] [فارسی] [Dark] │
│       basics                                           invite                                                │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
1024
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ OSOS  Education [Knowledge] Ideas Problems Projects Writing Code People   [⌕] [+] [فارسی] [⋯] │
│       basics                                        invite                               │
└────────────────────────────────────────────────────────────────────────────────────────┘
        [⋯] opens: Versions of this page · Dark / Light
```

- **Current page:** as today: `aria-current="page"`, the accent background and bold; the longest `match` wins. A page that
  belongs to no platform (landing, footer pages) marks none.
- **Search** keeps its place and its behaviour; below 1280 it is the icon that opens the box over the row (as on the phone).
- **Add** stays the one filled button. **Versions** and **theme** are text buttons from 1280, inside "more" below it.
- **Language** is always visible where the page has a mirror: a Farsi reader must not hunt for it in a menu.
- **Notes** ("basics", "invite", "English") are text, in the muted colour, under the word; also in the link's accessible name
  ("Writing, invite only"). Never colour alone, never a disabled link.
- **Code and Writing leave the bar:** Forgejo and the editor's entry page do not load it. Ticket B5 gives both a way back.

### 2.4 Phone (375)

```
┌───────────────────────────────────────┐
│ OSOS              [⌕] [⧖] [فارسی] [◐] │  52 px, as today
├───────────────────────────────────────┤
│  page                                 │
├───────────────────────────────────────┤
│ Education [Knowledge] Ideas  Probl… ▸│+│  60 px, fixed at the bottom
│ basics                               │ │
└───────────────────────────────────────┘
```

The bottom bar becomes the row of the eight platforms. It scrolls sideways (about four and a cut-off fifth are visible, which is
the hint that there is more, plus a fade at the end); the current one is scrolled into view when the page opens; each target is
44 px high or more and at least 56 wide. Add is pinned at the end and does not scroll. The top row does not change. The
Versions sheet still covers the bottom bar while it is open.

Why the bottom and not the top, though the author said "at the top": see 6.5. If the author wants it at the top on the phone
too, it is the same strip as a second row under the bar (44 px); the top bar was cut from 97 to 52 px on purpose on 2026-12-11.

### 2.5 Right to left

The bar is flex with logical properties, so in Farsi the order runs from the right: OSOS at the right, Education next to it,
controls at the left. The strip scrolls from the right; the fade and the pinned Add are at the left end (`inset-inline-end`).
The note stays under its word. A platform with no Farsi page keeps its English address and says "English" as its note. Latin
words (OSOS, English) keep `dir="ltr"`.

## 3. The vision's four points

| Point of the vision | Platform | Link | Change |
|---|---|---|---|
| learn about anything, whatever they already know | **Education** | `/en/learn/` (until slice 2: `/en/what-is-science/`) | **Yes:** was `/explore/#/knowledge` |
| bring ideas and discuss them | **Ideas** | `/explore/#/ideas` | none |
| solve problems together, by deliberation and proposals | **Problems** | `/en/problems/` | none |
| do research together, in the open | **Projects** | `/en/projects/` | none |

Only `vision_links` in `site/landing.yml` changes, one value, because the author named the vision's links. Nothing else on the
landing moves. Knowledge, Writing, Code and People get no vision link: the sentence has four parts. The head ("the
collaborative open scientific knowledge base of humanity") could link to Knowledge; that is a question for the author, not part
of this change. The Farsi landing uses the same list; the builder checks each target answers under `/fa/` or keeps the `/en/` one.

## 4. Education

### 4.1 What it is, next to Knowledge and the wiki

| | Education | Knowledge | Wiki |
|---|---|---|---|
| Question it answers | "I want to understand X. Where do I start?" | "What is known about X, and on what sources?" | The text of one topic |
| Shape | A path: ordered steps with a start and an end | A tree and a graph of topics, works and claims | One long page per topic |
| For | Someone who does not know the words yet | Someone who looks something up, or wants to add to it | Read from both |
| Has | Video, plain text, checks, next step | Sources, what is missing, links to ideas and problems | Plain and expert text |

The wiki is not a third platform. It is where the lesson texts are stored; Education shows them in order, Knowledge points to
them. The same for the videos.

### 4.2 What a learner sees first (`/en/learn/`, phone)

```
Education
Learn about a topic, step by step. Start from what you know.
[ What do you want to learn?                 ]
Start here
  How science works            4 steps · Watch, Read
Paths
  What open science is         … steps · Watch, Read
  How propaganda works         … steps · Watch, Read
All topics by field  →                (the wiki list)
This is what there is today. Texts are AI drafts, not yet checked by a person.
```

One question, one obvious start, a short list of paths, and an honest line. No tiles, no pictures for decoration, no counts of
records, no level tabs, no list of "simple explanations" (all rejected before).

**Choosing, from what you know to what you want.** The box searches lesson pages only. A hit says where it sits: "Cognitive
biases: step 3 of How propaganda works. Before it: 2 steps." The learner may start at step 1 or jump in. Each step opens with
"Know this already? Check yourself and skip": the check questions are the placement test, one step at a time. There is no
profile of what a person knows and no test at the door.

### 4.3 A path and a step

A path page is a vertical ladder: steps in order, each with its kinds (Watch 2 min, Read 5 min), a tick if done on this device.
A step is the existing page (Basics, wiki or video page) with a thin strip added when it is opened from a path:

1. **Strip:** "How science works · step 2 of 4", previous, next.
2. **The idea in 30 seconds:** the video if a current one exists, else the first paragraph. Depth is by going on, never required.
3. **The text**, plain version first. **Levels:** one quiet switch for the whole page, "For everyone / Academic", shown only
   where both versions exist (D-025, the reader setting of W-1). Not a scale of five, not tabs per part.
4. **Check yourself:** three questions on what was just said. The answer shows at once with the reason and the sentence it
   comes from. Answers stay in the browser (`localStorage`) and are never sent.
5. **Move on / Stay here**, then "Go deeper": the academic version, the sources, this topic in Knowledge, suggest a change.

**Videos:** W-2 is untested and several videos are withdrawn; a step without a current video simply has no Watch.
**Progress:** ticks on this device only, and the page says so. No account, points, badges or streaks.
**Farsi:** `/fa/learn/` is the mirror; path titles, strips and checks carry Farsi with the translation state of the data
design (`machine`, `checked`); a step with no Farsi page is listed with the note "English". One Farsi video exists.

**Data (one store).** `site/learn/paths.yml`: a table of paths, each a list of steps that name an existing page or video by id.
`site/learn/checks/<page>.yml`: the questions, each with its answer, reason and the anchor of the paragraph it tests. The
loader reads both as records (`path`, `check`); the link words `steps` and `prerequisite` already exist in `views.yml`.
Today the graph holds almost no prerequisite links, so the order of a path is written by hand. Working out "what you need
first" from the graph (idea I-020) stays an idea until the links exist.

### 4.4 What other open education platforms do (fetched 2026-12-16)

| Platform | Read today | Take | Leave |
|---|---|---|---|
| **Kolibri** (learningequality.org, its Learn docs, LICENSE) | Offline-first; "over 173 languages"; MIT; learner has Home and Library; filters Categories, Activities, Language, Level; each resource is Watch, Listen, Practice, Read or Explore; after a resource "MOVE ON or STAY HERE"; bookmarks; coach reports | The kind words (Watch, Read, Practice) on every step; Move on / Stay here; a language filter. Offline packs as a saved idea: it matters where the connection is poor or filtered | Classes, coaches, assigned lessons. Installing it: a second content store |
| **Wikiversity** (main page, Learning projects) | "Set learning free", 37,759 resources; portals by subject; a learning project is "a collection of pages devoted to learning"; "any number of learning projects on the same topic"; quiz results "only viewable temporarily on the user's screen"; CC BY-SA 4.0 | Quiz answers stay with the learner. Its pages as linked further reading (BY-SA: link, do not merge into our CC BY text) | A front page of portals and counts; many unordered projects per topic: a newcomer gets no start |
| **OpenStax** (Biology 2e, chapter 1) | Book, chapters, numbered sections; Contents, Highlights, Print, Search; Previous and Next; this book: CC BY-NC-SA, and "may not be used in the training of large language models" | Previous / Next at the foot of every step; every section has the same shape | Its text: link only, never rewrite it with an AI |
| **Khan Academy** | Its own pages did not load (about: script error; help centre: 403). From its Wikipedia article: learn "at their own pace", mastery learning, badges and energy points; the Khanmigo chatbot made calculation errors in a 2024 test. Mastery learning (Wikipedia): Bloom 1968, show you know the step before the next one | Short video, then practice right away; check before moving on | Points and badges; an AI tutor; its content (licence not confirmed today) |
| **Moodle** (docs, README) | GPL; an LMS for "educators, administrators and learners"; teachers run courses; 120+ languages; WCAG 2.1 AA | Nothing to install | Built around a teacher, a class and accounts |
| **Open edX** (openedx.org, edx-platform README) | AGPL v3; LMS is "the core engine for course delivery", certificates, user management, "large-scale enrollment"; XBlocks | Nothing to install | The same, heavier. Its structure and install pages could not be read today (404, empty) |

Conclusion: copy four small patterns, install none. Each of these systems keeps its own content, users and history; ours are in
Git, and a second store would break the one design decision that the rest rests on. No source was read on how well any of
these patterns teach; that needs the learning-science topics of the knowledge base, not product pages.

### 4.5 What is wrong with Knowledge today (shots at 375 and 1366, preview, 2026-12-16)

1. **Five layers before the title on the phone.** Bar, "OSOS › Map", back / forward / Find a note / Notes / Graph view, the
   tabs Outline / Graph / Navigator, a second breadcrumb. "Knowledge" starts 260 px down; the first card at 450 of 800.
2. **It says "I want to learn" and then shows research notes**, in alphabetical order: "A tree or a web? How the shape of a
   map of knowledge affects beginners", "Forums: how Discourse lets newcomers in and keeps spam out". These are the platform's
   own design reading. No start, no order, nothing a newcomer came for.
3. **At 1366 the left third is about something else:** the idea categories with counts (Education 14, The platform 25), ideas
   by area, schools, projects. The knowledge tree is the fourth group, below the fold.
4. **The graph is dots:** two greys of purple, labels on top of each other ("Participation" over "Deliberative democracy").
5. **Builder's marks:** "§", "T", "some written", "Not written yet: History, Law, Linguistics". Cards cut off with "…".
6. **Thin content:** three trunks, most branches unwritten; the page is 2,600 px long on the phone all the same.

So the author is right, and half of the fault is that this page was doing Education's job. **Order:** do not redesign it now.
Two small fixes ride with slice 2 (ticket K1): the "I want to learn" box becomes a link to Education, and on the Knowledge route
the left pane shows the knowledge tree only and the second breadcrumb goes. The real redesign comes after Education is in use,
when it is clear what is left for Knowledge to be: the reference with sources, and the map of what is missing.

## 5. Tickets for a Sonnet builder

**Slice 1: the bar and the vision link (one day).** Order: B1, B2, B4, B3, B5, B6.

| # | Size | What | Done when |
|---|---|---|---|
| B1 | S | `views.yml` `doors:` = the eight rows of 2.1 with `state`, `note`, `note_fa`, `match`; `tools/inject_topbar.py` passes the new fields | `window.OSOS_NAV.doors` has eight; data checks pass |
| B2 | M | `topbar.js`, `topbar.css`: the note under the word and in the accessible name; the bar never wraps; search basis 160; below 1280 the icon search, "+", and the "more" menu (Versions, theme); the platform row scrolls inside itself when too wide; phone: bottom strip of eight with Add pinned, current one scrolled into view, fade at the end | One row at 1024 and 1366; all eight reachable at 375 with one swipe at most |
| B3 | S | Footer `PARTS`: add the platform itself, Versions, Dashboard, Decisions, Videos (words in en and fa) | Nothing that had a door is now unreachable |
| B4 | S | `site/landing.yml`: first `vision_links` value to the Education target. Nothing else on the landing | Landing diff is one value; `/fa/` link answers |
| B5 | S | A way back from Code and Writing: an "OSOS" link in Forgejo's header (its custom templates folder; check the Forgejo 15 docs first, this is from memory) and on the editor's entry page | From `/git/` and `/edit/` the site is one click away |
| B6 | S | `tests/pw_bar.py` at 375, 1024, 1366, in en and fa: bar height one row; no sideways scroll of the page; eight links, each answers 200; `aria-current` right on one sample address per platform; targets 44 px; note visible on Writing. Shots saved; a Fable UX pass on the shots before the author sees it | Test passes; shots reviewed |

**Slice 2: Education, first version (about a week).** Order: E1, E2, E3, E4, E5, K1, E6, E7.

| # | Size | What | Done when |
|---|---|---|---|
| E1 | S | `site/learn/paths.yml`: three paths (How science works = the four Basics pages; What open science is; How propaganda works), steps only from pages and videos that exist and are current; Farsi titles | Check rule: every step resolves; no withdrawn video |
| E2 | M | `tools/learn_pages.py`: `/en/learn/`, `/fa/learn/`, one ladder page per path; the words come from the data | Pages of 4.2 and 4.3 at 375 and 1366 |
| E3 | M | `shell/learn.js`, `learn.css`: the path strip on a step opened from a path, previous / next, Move on / Stay here, ticks in `localStorage`, the search box over lesson pages with "step n of path" | A path can be walked start to end on a phone |
| E4 | M | `site/learn/checks/`: three questions for each of the four Basics steps, each with answer, reason and paragraph anchor; shown at the end of the step and as "check and skip" at its top; marked as AI draft | Check rule: every anchor exists; nothing is sent |
| E5 | S | The page-level switch For everyone / Academic on steps that have both versions (reuse the reader setting) | No switch where one version exists |
| K1 | S | Knowledge: the "I want to learn" box becomes a link to Education; knowledge-only left pane; one breadcrumb | Title within the first 160 px at 375 |
| E6 | S | Bar and vision link point to `/en/learn/`, note "basics" removed or changed to what is true; `learn/index.html` redirect updated; a row for Education in PAGE-MAP | Old addresses still land |
| E7 | S | `tests/pw_learn.py` and shots; **the shots go to the author before publishing** (the Learn view was rejected once); then one real person walks one path (W-3, task T18) | Author has seen it; one test done and written down |

Not in slice 2: checks for the wiki topics, computed prerequisites, accounts and saved progress, offline packs, more levels,
profiles of past scientists, a Discussions place. Each is an idea until slice 2 has been used by a person.

## 6. Where I disagree with the author

1. **"Each its own platform": yes as doors, no as systems.** Eight separately built platforms would mean eight stores, logins
   and searches. They are eight views over one store with one bar. To a visitor that is the same thing; to us it is the
   difference between a week and a year.
2. **No Discussions door yet.** A discussion is always about something: an idea, a problem, a proposal. Writing is off and no
   reader has ever posted, so a Discussions platform would be an empty room in the most visible place of the site. Discussion
   lives inside Ideas and Problems; it gets a door when there are discussions to show. Also no Wiki door (it is Education's
   text) and the Platform door goes to the footer: this removes a door the author had, so say if it should stay.
3. **"Learn about anything" is not true yet.** There are 96 AI-written topics no person has reviewed, four Basics pages and a
   few current videos, on a narrow band of subjects. The first version says what there is. More paths before one real person
   has walked one would repeat the pattern of 2026-12-11: many surfaces, no users.
4. **Levels "from layman to expert" stay two** (D-025). A scale of levels on every topic multiplies unreviewed AI text.
5. **On the phone the platforms go at the bottom, not the top.** The thumb reaches the bottom; the top bar was halved on
   purpose; two fixed rows of navigation would take a fifth of the screen.
6. **Code in the bar for everyone** sends a layman into Forgejo: English only, no shared bar, a different look. It is in the
   bar as asked, named "Code" rather than "Git", and B5 adds the way back. Writing is shown although most visitors cannot
   enter; the note says "invite" and the page behind it explains.
7. **Knowledge "not good at all" is two faults, not one.** The chrome is ours to fix cheaply; the thin content is not a UX
   fault and no redesign fixes it.
8. **Past scientists as profiles** is a good idea and a large content job with the same review problem as the wiki. Saved as
   an idea under People, not built, not labelled in the bar.
