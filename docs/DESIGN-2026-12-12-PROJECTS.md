# Design 2026-12-12: the Projects view, and the WLF study as the first case study

By claude-fable-5-2 (AI), design lead for this part. Not reviewed by a person. Not built: this is design and tickets.
Companions: `docs/UX-DESIGN.md` (the four doors, place / group / record), `docs/SYSTEM-DESIGN.md`, `docs/BUILD-SPEC-2026-12-12.md`
(tickets T1 to T12), `docs/PLAN-2026-12-11-PROJECTS.md` (yesterday's finder, built). Record connections, the People view and the
landing are another design (`docs/DESIGN-2026-12-12-CONNECTIONS.md`, decisions D-028 to D-031, read after it was committed); nothing here
changes the record page, the profile or the home page. Where the two meet, section 3.6 says how. Contributing (the Add sheet, held
suggestions, who decides) is a third design, `docs/DESIGN-2026-12-12-CONTRIBUTE.md` (D-035 to D-040), not in the repository when this was written;
"Propose a correction" in 4.10 must become its "suggest an edit" when that is built, not a second mechanism.

Asked by the author on 2026-12-12, in two parts (our wording, not quotes): the Projects page does not look right, and the
computational-propaganda study, his thesis becoming a paper, with its dataset, should be shown as the case study; then: the project
will change, the AI's simplifications are not necessarily accurate, and the work of refining the method, re-running the computations
and saving the artifacts is still to come.

Shots of today's preview, taken for this design (375 and 1366): `dev/shots/2026-12-12/projects-design/today-*.png`.

## 1. What is wrong today (walked on the preview, 2026-12-12)

**The Projects page (`/en/projects/`).**
1. It is a document of links. At 375 the first project name appears after 1,255 px: a search field and three lists of ways in
   (seven problems, four needs, five topics) come first. Twenty-four projects do not need three finders in front of them.
2. Nothing leads. The ten top-level rows are in order of last change, so "Video explanations with AI" is first and the one finished
   piece of research is fifth, with the same weight as "Localization".
3. Every row reads the same: all ten say "needs your view" (two add one more need); six of the seven "problems" are the five asks of open science, not
   problems a person has. The words "8 projects", "20 projects" are counts for their own sake.
4. No picture, no status that can be compared, no money, no person, no link to Git on the page. Parts open as bare links.
5. Research and platform building are mixed: a study of Persian Twitter stands between "OSOS platform" and "Localization".

**The WLF project page (`/en/projects/wlf-propaganda/`).**
6. It is a list of doors called "The technical record": Code, History, Costs, Case, Write, Problems. The question, the answer, the
   dataset and the method are not on it. "Not written yet: 30-second explanation, 1-minute explanation ..." is the fourth thing a reader sees.
7. The dataset, the thing the author names first, has no place: its description is on a MyST page (`wlf-data.md`) that the project
   page does not link by name.
8. The story page (`/en/case/wlf-propaganda/`, seven parts, 4,305 px at 375) is good and is hidden behind a row "Case · 7 parts, 5 minutes".
9. "Costs so far: 4 EUR" and, on the story page, "about 8 minutes of the author's own work" stand without the sentence that the
   2023 thesis work is not counted. To a supervisor this reads as a mistake.
10. Everything said about the findings (explainer, story, video, "the study's answer") was written by an AI from the 2023 thesis. The
    page says "AI draft, not reviewed" once, in grey. It does not say that the author has not checked the simplification, and it
    presents the answer as settled while the method is about to be revised.
11. The method revision has no home. Eight planned changes sit at the foot of `wlf-method.md`; `code/` holds one line; no run, no
    environment and no output of the 2023 computations is recorded anywhere.

**One thing that must be decided before this project is put in front (author's call, ticket P0).**
12. The release policy says raw tweets are never published. Appendix D of the paper (`wlf-paper-8-appendices.md`) publishes the first
    twenty tweets with the slogan, in Persian and in translation, each with its date, a follower range and a political affiliation.
    Usernames are removed, but an exact sentence can be pasted into a search box (research topic `documenting-sensitive-datasets`,
    claim C5). The page and the policy contradict each other today.

## 2. Research (fetched and read on 2026-12-12)

Two new topics in the knowledge tree hold the sources, what was read, and the verdict per source:
`site/projects/osos/research/documenting-sensitive-datasets.yml` (8 claims) and `versioned-research-artifacts.yml` (9 claims).

| Question | What was read | What it says | Used for |
|---|---|---|---|
| How is a dataset described responsibly? | Datasheets for Datasets, abstract (https://arxiv.org/abs/1803.09010); Hugging Face dataset cards (https://huggingface.co/docs/hub/datasets-cards) | A dataset carries a sheet: motivation, composition, collection process, recommended uses. On the hub the card is the README of the dataset's repository, with licence, language and size as fields, and biases stated | The dataset card, 4.4 |
| Can a private dataset be described at all? | FAIR principles A1.2, A2 (https://www.gofair.foundation/fair-principles/) | Metadata stay accessible when the data are not; access may need authorisation | The card is complete though the data are private |
| What do ethics guidelines ask for this kind of data? | AoIR Internet Research Ethics 3.0, full text, sections 3.2.4 and 3.2.5 (https://aoir.org/reports/ethics3.pdf) | More vulnerable subjects, more duty to protect; politically sensitive research is named; exact quotes are searchable; data can be de-identified, not perfectly anonymised | "Never published, and why"; ticket P0 |
| What do the platform's terms allow? | X developer policy, Content redistribution (https://docs.x.com/developer-terms/policy) | Only post and user identifiers may be passed on, at most 1,500,000 per recipient in 30 days | No "identifier list" release: the cap is a thousand times smaller than the data |
| How do others let people use data they cannot see? | OpenSAFELY security levels and disclosure control (https://docs.opensafely.org/security-levels/, https://docs.opensafely.org/outputs/sdc/) | Code is written outside, run by the service, only checked aggregates leave; counts of 7 or fewer redacted, the rest rounded to 5 | Code-to-data as a named, later step; the minimum group size must be a number |
| How is a research project's material kept so it can be redone? | The Turing Way: research compendia, definitions, version control for data (https://book.the-turing-way.org/reproducible-research/compendia and two more pages) | One folder structure; data, methods and output apart; the environment specified. Git LFS is centralised; every large-file tool raises the entry cost | The repository layout, 6.1; no LFS now |
| Where do outputs live, and when does a DOI come? | Forgejo releases and storage (https://forgejo.org/docs/latest/user/repository/releases/); Zenodo records and versioning (https://help.zenodo.org/docs/deposit/about-records/, https://zenodo.org/help/versioning); GitHub and Zenodo (https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content) | A release is a tag with notes and attached files. Zenodo freezes files per version; version DOI and concept DOI; metadata always public. The automatic route exists for GitHub only | Releases per run now, one Zenodo deposit at submission, 6.3 |
| What words separate "public" from "works" from "redone"? | ICSE 2025 artifact track quoting the ACM badges (https://conf.researchr.org/track/icse-2025/icse-2025-artifact-evaluation) | Available (archival repository and identifier; a forge alone does not count), Functional, Reusable | Three plain states on the page, none claimed early |
| How do project platforms nest parts? | OSF components (https://help.osf.io/article/253-create-components); MIT Libraries on OSF (https://libraries.mit.edu/data-management/store/osf/) | A component is a sub-project with its own contributors, files and privacy. A library reports that OSF Projects takes no new projects since 16 November 2026 and becomes read-only on 19 February 2027 | Parts inside the parent card; plain files in our own Git |

**How it was read:** each page was fetched on 2026-12-12 through a tool that returns a summary with short quotes, not the raw page; the AoIR
guideline was downloaded and its passages read as text. So a detail of wording may be lost; the topic files say per source what was read.

**Not verified, and nothing rests on it:** the ACM badge policy itself (HTTP 403 on three addresses; read through the conference page
only, verdict "adjusted"); Kaggle's dataset documentation (the page returned only a title); Software Heritage (certificate error);
the OSF announcement at its source (read through the library page only). Only documentation and one guideline were read, no study
of whether cards or compendia change what readers do. The disclosure threshold of seven is from health data and is not a rule for political data.

## 3. The Projects view

### 3.1 Where it lives (decision D-032)

**It stays one page at `/en/projects/` and `/fa/projects/`, generated by `tools/project_pages.py`. It does not move into the Explorer.**
`/explore/#/projects` keeps redirecting to it. Reasons:
- Yesterday's diagnosis was "two finders, neither is the entry", and one was removed. Moving the page into the app while project
  pages stay at `/en/projects/<slug>/` brings back two places.
- The page exists in Farsi and works without JavaScript today. The Explorer has no Farsi until T10 is built; the first reader of
  this page in Farsi is the layman persona.
- The complaint is about what the page shows and in which order, not about its address.
- The page takes the Explorer's look (tile, card, stage bar from `explorer/src/styles.css` as shared CSS variables), so the four doors look like one product.

What changes is everything under the title.

### 3.2 The page, top to bottom

```
375                                          1366
Projects                                     Projects                                         [Find a project ____]
Research done in the open, and the           Research done in the open, and the platform it is done on.
platform it is done on.
[Find a project ______]                      CASE STUDY · a thesis becoming a paper
                                             +--------------------------------------------+-------------------------+
CASE STUDY · a thesis becoming a paper       | Who was pushing what on Persian Twitter    |  [chart from the paper: |
+----------------------------------+         | during Woman Life Freedom?                 |   accounts created per  |
| Who was pushing what on Persian  |         | Thesis 2023 —●— Paper in revision —○— Re-  |   month, 2022 to 2023]  |
| Twitter during Woman Life        |         | viewed                                     |  Source: paper, ch. 4   |
| Freedom?                         |         | About 1 billion posts by 465,000 accounts, +-------------------------+
| Thesis 2023 —●— In revision —○   |         | kept private. No post has a human label yet.                         |
| [chart from the paper]           |         | Needs: people who read Persian to label; someone to check the method |
| About 1 billion posts, kept      |         | [▶ Watch, 2 min]  [Open the project ›]      Jolly Ocelot · Source     |
| private. Needs: people to label  |         +----------------------------------------------------------------------+
| [▶ Watch 2 min] [Open ›]         |
+----------------------------------+         [By kind | By problem]     Needs: (funding) (a person to check) (your view)
[By kind | By problem]                       RESEARCH
Needs: (funding) (check) (view)              +- card ------------+ +- card ------------+ +- card ------------+
RESEARCH                                     | Taiwan's digital  | | Explaining        | | Digital democracy |
+- card -------------------------+           | democracy         | | propaganda        | | for Iran (2023)   |
| Taiwan's digital democracy     |           | one sentence      | | one sentence      | | one sentence      |
| one sentence                   |           | ●●●○○ In progress | | ●●○○○ Proposal    | | ●●●○○ Paused      |
| ●●●○○ In progress              |           | 9 parts ▾         | | needs funding     | |                   |
| 9 parts ▾                      |           +-------------------+ +-------------------+ +-------------------+
+--------------------------------+           BUILDING OSOS
...                                          [card] [card] [card] ...
BUILDING OSOS ...                            Have an idea?  [+ Start a project]
```

1. **Title, one sentence, one search field.** The field is the one that exists (pagefind). At 1366 it sits on the title row.
2. **The lead: one case study.** A wide card. Which project leads is data (`lead: true` on one project in `site/map/graph.yml`; the
   check fails on two). Its parts, all from data:
   - a label, "Case study" plus the project's own line (`lead_line`);
   - the title is the question (`case.yml: question`), not the project's formal title;
   - the journey strip (4.2), three steps at most on this card;
   - one real figure that is already in the paper (never a decorative image; the author rejected those): `lead_figure` names a
     file in the project's `figures/` and a caption with its chapter; at 375 it is under the strip;
   - two lines: the dataset in round numbers with "kept private", and the open problem;
   - "Needs:" in words; two buttons, the video and the project; the person and "Source" (the Git repository).
3. **One switch and one chip row.** `By kind | By problem` regroups the same cards. `Needs:` chips filter them: funding, a person
   to check it, your view. Both are in the address (`?group=problem&needs=funding`), and work as plain links without JavaScript.
4. **Cards in groups.**
   - By kind (default): **Research** (a question, data or sources, a finding) and **Building OSOS** (the platform and its tools).
     The kind is a field on the project (`family: research | platform`), not a guess from topics.
   - By problem: one group per problem or ask that a project answers, the problem's title as the group heading, linked to its page.
     Projects with no problem written sit in a last group, "Problem not written yet", so the gap shows.
   - The group rule of `docs/UX-DESIGN.md` holds: every card of a group, up to 24; above that the group splits by the next facet
     (state, then year). No "Ten more" button, no numbered pages.
5. **Start a project**, one button, as today.

**Goes away:** the three lists of ways in; every "N projects" count; "By topic" (a topic's projects are listed on the topic, under
Knowledge); the line of text per project; "Ten more".

### 3.3 The project card

```
+------------------------------------------------+
| Taiwan's digital democracy          Research   |   title; kind only in the By-problem grouping
| How Taiwan lets citizens shape decisions       |   one sentence (goal, cut to 140)
| online since 2014.                             |
| Idea ● Proposal ● In progress ◉ Check ○ Done ○ |   the track: five steps, the current one named in words
| Answers: Open science: citizens take part      |   more detail only
| Needs: your view                               |   only when something is needed
| Spent €0 · Asked: not written · Funded: none   |   more detail only; "not measured yet" when there is no ledger
| 9 parts ▾                 Jolly Ocelot · Source |   parts open in place; person; Git repository
+------------------------------------------------+
```

- **Two versions.** The reader's existing setting (Simple / More detail, the same switch as on the story page) decides. Simple:
  title, sentence, the state in one word with the track, "Needs", parts. More detail adds: Answers, money, last change, deliverables
  "2 of 8 approved", Source and History links.
- **State** is the derived state that exists (`build_rows`): Idea, Proposal, In progress or In delivery, Ready to check, Done; Paused
  greys the track and says "Paused". Drawn as five marks plus the word, so it reads without colour and mirrors in Farsi.
- **Money** is three numbers from data that exists: spent (the canonical number of `site/finances/tasks.yml`), asked (the cost in the
  proposal's front matter), funded (the funding entries). A missing one says so in words. Never a guess.
- **Parts.** A project with `nested_in` never has a card of its own in a group. Its parent shows "9 parts"; opening it shows the
  parts as small cards (title, state word) inside the parent, at most 24, then the group rule. A part is still a project with its
  own page and repository (OSF's components work the same way; topic `versioned-research-artifacts`, C8). One level of nesting is
  drawn; a part of a part shows on the part's page.
- **Everything links to Git:** "Source" is the repository, the state word links to the file it was derived from (proposal,
  `deliverables.yml`), the money to the ledger.
- No internal ids anywhere on the page. No counts except those that tell the reader something to do ("9 parts", "2 of 8 approved").

### 3.4 From a problem to a project to its outputs

```
problem page (/en/problems/<id>/)  →  "Projects that answer this" (cards, same component)
        ↑ "Answers: ..." on a card         ↓ card
                                      project page  →  "What it has produced" (4.7: paper, story, video, data card, code, runs)
                                                            ↓ each output links to its file in Git and back to the project
```

The same card component is used on the problem page, on the Projects page and under a topic. The project page always shows the
problem it answers at the top ("Answers: ...") and its outputs as one row of tiles. Yesterday's problem page stays as it is.

### 3.5 Light, dark, Farsi, small screens

- 375: one column; the lead card stacks; chips scroll sideways inside their row; the bottom door bar stays; nothing wider than the screen.
- 1366: lead card full width (text left, figure right); cards three to a row; maximum content width as today.
- Dark: the shared variables; the figure sits on a light plate with a border, because the paper's figures have white backgrounds.
- Farsi: `dir="rtl"`; the track runs right to left by CSS logical properties, not by reversing data; numbers stay Western digits
  inside figures and Persian digits in text as the site does today; an untranslated card shows English with the "English" mark.
- Keyboard: every card is one link target plus its inner links; the parts toggle is a `details` element.

### 3.6 Where this meets the Explorer and the connections design

A project is already a record in the graph (kind project). Its record page in the Explorer (`#/r/<slug>`) shows the neighbours;
its "Open" button goes to `/en/projects/<slug>/`. The project page links back with one line, "See what this is connected to". The
Projects page draws no graph and no connection lines: that is the other design's ground.

Taken over from section 9 of the connections design, so the two are built as one:
- The card, the chips, the trail and the link preview are its parts (tickets C1 and C3). P2 extracts their look for the static pages and adds no new component; if C1 lands first, P2 reuses its file.
- A project page gets two rows of the same cards after "Sources": **Knowledge this project added** (topics whose `from_project` is the project) and **Ideas it came from**. Ticket P10.
- A claim on a project page (a finding's source, a row of the dataset card) that rests on a knowledge topic links to the topic page, never to a page of its own.
- The landing's one case card is the lead card of 3.2 in its narrow form, drawn from the same fields (`lead`, `lead_line`, `lead_figure`, the question). The landing design owns where it stands; this design owns what is in it. Ticket P1 writes the fields into the read model (`api/`), so the landing does not read YAML.

## 4. The WLF study as the case study

### 4.1 What the page is (decision D-033)

**A frame for the author's research, in his structure, with the state of every part shown. Not our reading of it.**
Route `/en/projects/wlf-propaganda/` and `/fa/...`. One page, no tabs; a section list at the side at 1366 and as a chip row under
the title at 375. The generator draws these sections for any project that has the data files of section 6; nothing names this project in code.

Three rules run through the page:
- **Whose words.** Every block says whose text it is: "From the paper" (the author's text, with the paragraph), "AI summary, the
  author has not checked it", or "Checked by the author on <date>". There is no fourth state.
- **Which version.** Every finding names the method version and the run it came from.
- **What is unfinished.** A step that is not done is drawn as not done. An empty shelf says what will be on it.

```
375
‹ Projects
CASE STUDY · a thesis becoming a paper
Who was pushing what on Persian Twitter during Woman Life Freedom?
[In revision]  [AI summaries: not checked by the author]
[▶ Watch 2 min] [The story, 5 min] [The paper]
(Journey)(Answer so far)(Dataset)(Method)(Runs)(Paper)(Help)(Money)

JOURNEY
● 2023  Thesis finished
● Dec 2026  Opened here, as a draft paper
◉ now  Method being revised (8 planned changes)
○ Computations run again
○ Paper submitted
○ Reviewed by others
...
```

### 4.2 Journey: thesis to open paper

A vertical line at 375, horizontal at 1366, six steps: thesis finished (2023) · opened on OSOS as a draft paper (December 2026) ·
method being revised · computations run again · paper submitted · reviewed by others. Each done step links to its evidence (the
process log line, the commit). The current step carries one line of what is happening ("8 planned changes, 0 done"). Steps are data
(`study/journey.yml`), each `{id, title, state: done|now|next, date, evidence}`; the author moves the mark by changing one word.
Under it one sentence, already public in the README: this is a 2023 master's thesis being revised into a paper in the open; the
earlier history is not public. Nothing more about the author.

### 4.3 The question, and the answer so far

- The question, large. Under it "Answers: I can't tell what is true about Iran online" (the problem page).
- **The answer so far** is a list of finding cards, not a paragraph:

```
+---------------------------------------------------------------+
| Three small groups stood out; most accounts were in none.     |   statement
| Islamic Republic 4.1% · Monarchy 3.5% · MEK 0.2% of accounts  |   the numbers, as in the paper
| From the paper, paragraph 5.86 ›                              |   whose words, where
| Method: thesis 2023 · Run: 2023, no run record kept           |   version and run
| [From the thesis · not run again]   AI summary, not checked   |   state chips
| Propose a correction · Source                                 |
+---------------------------------------------------------------+
```

- A finding's state is computed (6.2), one of: **From the thesis, not run again** · **Run again, same result** · **Run again,
  changed** (old and new number both shown) · **Needs re-checking** (a step it rests on has a newer method version or a newer run)
  · **Withdrawn** (kept, struck through, with the reason).
- Simple shows statement, numbers, one state chip. More detail adds paragraph, method version, run, caveats from the paper
  ("twenty tweets is a small base"; "a correlation, not a cause").
- Above the list, once: "These sentences were written by an AI from the 2023 thesis. The author has not checked them yet, and the
  method is being revised, so they may change."

### 4.4 The dataset card

The datasheet questions in plain words, answered from chapter 4 and the release policy, in this order:

| Row | Simple | More detail adds |
|---|---|---|
| What it is | Posts from Persian-speaking Twitter around the Woman Life Freedom movement | Named "Iranian Twittersphere dataset" in the thesis |
| How big | About 1 billion posts by about 465,000 accounts | 1,006,786,621 posts; 464,712 accounts; posts dated 25 September 2006 to 17 April 2023 |
| How it was built | A time line drawn as four marks: the movement begins (September 2022) · accounts found by three phrases (24 March to 1 April 2023) · all their posts collected (1 to 17 April 2023) · the tool stopped working (April 2023) | The three phrases; the tool (snscrape, no API access); why (the academic API had closed) |
| What it shows already | The chart of accounts created per month; "half of the older accounts had posted more than 539 times, half of the newer ones more than 91, in seven months" | The figures of chapter 4; the table of the 25 most used hashtags |
| What is missing | No likes, no reposts, no follower lists. Nothing after April 2023. No post has a human label | The search terms of the first collection must be reconstructed (planned change 3); accounts were found through three phrases, one of them partisan (planned change 1) |
| Never published, and why | The posts and the account names. People in them could be put at risk, and the platform's terms do not allow it | The policy text; link to the research topic |
| What is or will be public | Code. Numbers about groups, never about one account. Very small groups are left out | The minimum group size: "not set yet" until the author sets a number (P0) |
| How to ask it something | Today: write to the author (Add). Later: send a program, it is run for you, a person checks what comes back, you get totals | "Code-to-data: planned, not built" with its three parts |
| Who holds it | "Held privately by the author. Not on this server." | Shown only after the author confirms the sentence; until then the row reads "not stated yet" |

- Never on this card or anywhere: a post, an account name, a per-account number, a group below the minimum size, a sample.
- The card is data (`study/dataset.yml`), each row with its paper paragraph and the same whose-words chip as a finding.
- The two big numbers are the visual: two tiles at the top of the card. The time line is drawn in HTML and CSS, not as an image.

### 4.5 Method and computations: a pipeline in progress

One row of step cards at 1366 (sideways scroll inside the section when they do not fit), a vertical list at 375, joined by a line.
Above it: "Method: thesis 2023 (version 0) · Version 1 in preparation: 8 planned changes, 0 done · Change log".

```
 1 Collect ──── 2 Clean ──── 3 Link accounts ──── 4 Find groups ──── 5 Label hashtags ──── 6 Place accounts ──── 7 Follow phrases ──── 8 Explain techniques
                             to hashtags          (Leiden)           (by hand)             in groups             over time             with a language model
 [2023 ✓]       [2023 ✓]     [2023 ✓]             [2023 ✓]           [2023 ✓]              [2023 ✓]              [2023 ✓]              [2023 ✓, other data]
 [changing: 3]  [—]          [—]                  [changing: 2]      [changing: 1]         [changing: 1]         [changing: 1]         [—]
 code: not yet  ...
 outputs: private
```

A step card shows, top to bottom:
- its name in plain words; in More detail the technical name (Leiden community detection, n-grams with Spark NLP, LLaMA 2 fine-tuning);
- what it does: one or two sentences **quoted from the method page or the paper** with the paragraph link, not rewritten;
- two states: in the thesis ("done in 2023") and in the revision (**unchanged**, **changing**: the planned changes that touch it,
  listed by their own words, **changed** in version n, **run again** on a date);
- code: "not published yet", or the path in `code/` at a commit;
- what it produces, each with its release class: **private, never published** (posts, account lists, per-account tables) ·
  **public totals** (group sizes, hashtag counts, figures) · **public** (code, environment, label scheme).

The eight planned changes of `wlf-method.md` are mapped to steps by the author's own list: 1 to 3 on Collect, 4 on Place accounts,
5 and 6 on Find groups and Place accounts, 7 on Follow phrases, 8 on Label hashtags. The mapping is a draft for the author to correct.

### 4.6 Runs and what is saved

- **Runs**, newest first. A run is one execution of one or more steps: date, method version, code commit, environment, the steps,
  what it produced, who ran it. The first entry is honest about 2023: "Thesis computations, 2023. No run record was kept. Figures
  and tables in the paper are what remains." If the author still has logs, he adds them; the page does not pretend.
- **The shelf**: six kinds, each a tile with what is there and what is not:
  Code ("to be added") · Environment ("to be added": the list of software versions) · Intermediate outputs ("private; kept by the
  author") · Models and classifiers ("the fine-tuned language model of chapter 6: not stated whether it was kept") ·
  Figures (the files in `figures/`, each linked to the run that made it, or "from the thesis") · Tables of totals ("none released yet").
- Three plain states for the whole study, shown as a small three-step line, none lit today: **Public** (code and totals are in a
  permanent archive) · **Runs for someone else** · **Redone by someone else**. No badge pictures: a badge is given by reviewers.

### 4.7 The paper, and the study explained

- **The paper**: eight chapter chips (Introduction ... Appendices). Each chip carries its own state: "as converted from the thesis" ·
  "being revised" · "revised for version 1", and links to the chapter, to its history and to "Comment in the editor" (invited people).
  One line for the anonymised LaTeX copy.
- **Explained** (the outputs made for readers): the story in five minutes (today's case page; on this page it is called "The
  story", because "case" now means the whole study) · the video in English and Farsi · the plain explanation. Each tile carries
  the chip "AI summary, the author has not checked it" and, once the findings have states, "rests on findings that are being re-checked" when that is true (6.2).

### 4.8 Open problems, and how to help

One card per kind of person, each ending in a button that opens the existing Add sheet with the right kind and this project filled in.
The asks are taken from the paper and the two proposals; none is invented.

| You ... | What is asked | Leads to |
|---|---|---|
| read Persian and know Iranian politics | Check the few hundred hashtag labels; later, label posts (three people per post) | Problem "The data are not labelled"; proposal "Label the WLF tweet dataset" |
| work with language models or text at scale | The phrase counting was chosen because topic models did not fit in memory: is there a better way now? Review the code when it is published | Method step 7; proposal "Research methodology" |
| study social movements or propaganda | Challenge how the groups are defined (by hashtags alone), and what is called propaganda here | A "this is wrong" or a comment on a finding or a step |
| work on digital democracy | What would make this useful to people who "can't tell what is true about Iran online"? | The problem page; "Explaining propaganda" |
| supervise or review | Comment on a chapter | The editor (by invitation); or a comment on the chapter |
| have money, or computing time | The two proposals with what they deliver and cost | The existing "I can do this" offer |

Under the cards: the open problem as its record card, and the open question, as today's "Problems" door lists them.

### 4.9 Money and time; sources

- One row of three numbers as on the card: spent on OSOS so far, asked (the two proposals, as ranges), funded. Directly under the
  first number, always: "The 2023 thesis work is not counted. This is the time spent on this project on OSOS since December 2026."
- Sources: repository, history, licences, AI provenance, process log. "How to cite" appears when the first archive copy exists (6.3).

### 4.10 Correcting what the AI wrote

- **Readers:** every finding, card row, step and explained tile has "Propose a correction". It opens Add as a comment marked
  "something is wrong", on that part. It goes through the queue; once approved it shows under the part as "Challenged", as on
  records. While writing is closed on the live site, the button says so and offers the Source link.
- **The author, three ways, all ending in the same field:**
  1. "Source" on every block opens the YAML or Markdown file at that entry on the Git host, where it can be edited in the browser.
  2. The private dashboard gets one list, "Summaries to check": each AI-written block with the paper paragraph beside it and three
     buttons: Accurate · Not accurate (with a note) · Rewrite. It writes `author_check` on the entry.
  3. Telling an AI, as now.
- **What the public sees:** "AI summary, not checked by the author" → "Checked by the author, <date>" or "The author says this
  summary is not accurate: <note>" (the block stays, marked, until it is rewritten; it is not silently replaced).

## 5. Flows, per persona

| Who | Steps | Ends with |
|---|---|---|
| Mother (no background, Farsi, phone) | Home in Farsi, Projects in the bottom bar, the lead card: question in Farsi, the chart, "kept private", taps Watch, two minutes, then "Open", reads Journey and the three finding cards in Simple | Knows what the study asked, that the answer is from 2023 and is being redone, and that nobody's posts are shown. May tap "I agree" or leave a remark |
| Supervisor (academic, desktop) | A link to the project page, sets More detail, reads Journey, the pipeline with the eight planned changes on their steps, opens chapter 5 from its chip, comments in the editor; back on the page marks one finding "something is wrong" with a source | A comment on the chapter in Git; a "Challenged" line on the finding; sees at a glance what is thesis and what is revised |
| Social scientist (contributor) | Projects, By problem, "I can't tell what is true about Iran online", the lead card, Help, "study social movements", reads the step "Place accounts in groups" in the author's words, the threshold figure, taps Propose a correction or Build on this | A contribution waiting for review on his own page (`#/me`), attached to the step it is about |
| Digital-democracy expert | Opens the project from the problem page, reads the dataset card to "Never published, and why" and "How to ask it something", then Help, "work on digital democracy", adds an idea that builds on the project | An idea on her page, linked to the project and the problem; knows what she can and cannot get from the data |
| NLP person | Search "propaganda", lead card, Method, step 7 and step 8 in More detail, the shelf: code "to be added"; taps "Tell me when the code is public" (an offer through Add, no notification service) or comments on the method | An offer on record; later, a run of the public code |
| The author | Dashboard, "Summaries to check", marks three finding summaries, rewrites one; later edits `study/method.yml` to version 1 and adds a run file after re-running | The page shows "Checked by the author"; findings that rest on changed steps turn to "Needs re-checking" by themselves until he links the new run |
| Someone with money | Projects, chip "funding", "Explaining propaganda" and the two WLF proposals, costs and deliverables | The existing offer |

## 6. Data and system design for a study that changes (decision D-034)

### 6.1 The project repository is the compendium

Layout in `osos/wlf-propaganda` (and, for projects kept in the main repository, the same folder names under `site/projects/<slug>/`):

```
paper/        the paper, explainer, story (case.yml), figures            exists
study/        dataset.yml  journey.yml  method.yml  findings.yml          new: what the page draws
  CHANGELOG.md             the method's change log, newest first          new
  runs/<run-id>.yml        one small file per run                         new
code/         the analysis code                                           placeholder today
env/          the environment: lock file or container file                new
outputs/<run-id>/          public totals and figures of a run, small      new
data/         description and release policy, no data                     exists
latex/ LOG.md PROVENANCE.md                                               exist
```

The build copies `study/` beside `paper/` into the site folder (one more `rsync` line). `tools/project_pages.py` draws a section
when its file exists; a project without `study/` gets today's page plus the new head.

### 6.2 The four files, and how "needs re-checking" is computed

```yaml
# study/method.yml
versions:
  - {id: v0, title: "Thesis, 2023", date: "2023-08-25", state: done}
  - {id: v1, title: "Revision for the paper", state: in_preparation}
steps:
  - id: place-accounts
    title: "Place accounts in groups"
    technical: "Affiliation by labelled-hashtag counts, threshold 5"
    quote: {from: wlf-method, anchor: assigning-ideological-affiliation}     # the author's text, not a rewrite
    version: v0                      # the method version this step is at today
    planned: [4, 5, 6]               # numbers of "Planned revisions" on the method page
    code: null                       # path@commit when published
    last_run: thesis-2023
    produces:
      - {what: "Group of each account", release: private}
      - {what: "Size of each group", release: public_totals}
    author_check: {state: unchecked}  # unchecked | accurate | not_accurate, with date and note

# study/runs/thesis-2023.yml
id: thesis-2023
date: "2023"
method: v0
steps: [collect, clean, link, find-groups, label-hashtags, place-accounts, follow-phrases, explain]
code: null            # commit of code/ ; null = not recorded
environment: null     # file in env/ at a commit, or a container digest
record_kept: false    # honest: no manifest from 2023
outputs: []           # {path, sha256, release} ; public ones only carry a path
ran_by: "the author"

# study/findings.yml
- id: three-small-groups
  statement: "Three small groups stood out; most accounts were in none."
  numbers: "Islamic Republic 4.1%, Monarchy 3.5%, MEK 0.2% of accounts"
  paper: "5.86"
  rests_on: [find-groups, label-hashtags, place-accounts]
  method: v0
  run: thesis-2023
  made_by: "AI: <model>"
  author_check: {state: unchecked}
```

State of a finding, computed by the tool, never typed:
1. `withdrawn: <reason>` set: **Withdrawn**.
2. Any step in `rests_on` has a `version` newer than the finding's `method`, or a `last_run` other than the finding's `run`: **Needs re-checking**.
3. Else, `run` is the 2023 one: **From the thesis, not run again**.
4. Else, with `previous_numbers` differing: **Run again, changed**; otherwise **Run again, same result**.

So the author changes a step to `v1` or records a new run, and every finding on it turns to "Needs re-checking" until he updates
the finding's `method`, `run` and numbers. A summary block (a part of `case.yml`, a section of the explainer, a video) lists the
findings it uses (`findings: [...]`); it shows "rests on findings that are being re-checked" when any of them is in state 2, and
"written for an earlier version" when its own text is older than the finding's last change. `tools/check_case.py` checks that
every number in a summary belongs to a finding it lists.

### 6.3 Where artifacts go: simple now, better later

| What | Now | Later | Never |
|---|---|---|---|
| Code, environment file, label scheme, run files | Git, in the project repository | | |
| Public totals and figures of a run (small: tables, pictures) | Git, `outputs/<run-id>/`, with checksums in the run file | | |
| Public outputs too big for Git (over about 10 MB each) | Attached to a **release** of the run on the Git host: tag `run-<date>`, notes copied from the run file | Mirrored into the archive copy | |
| A frozen, citable copy | None. The page says "no permanent copy yet" | One deposit in a research archive (Zenodo) **at submission of the paper**: code, environment, public totals; a new version at each major revision; the concept DOI on the page under "How to cite". Uploaded by hand, because the automatic route is for GitHub | |
| Intermediate outputs, models trained on the posts | With the author; the run file lists them with a checksum and `release: private` | Models: only after a check that they do not give back posts | |
| Posts, account names, per-account tables | With the author | Code-to-data: a contributor's code is run by the author, the output is checked against the minimum group size, totals are returned | Published |

Why not Git LFS, DataLad or DVC now: the public outputs are small; each tool is one more thing for a contributor to install and for
the backup to carry; LFS is centralised on our one server (topic `versioned-research-artifacts`, C3). Why not a DOI per run: a
permanent record per run would freeze drafts that are known to change (C5). Why not only the Git host: a forge alone is not an
archive (C7), and platforms get switched off (C9); the archive copy is what outlives this server.

A privacy rule for the tooling: the run file and `outputs/` pass the existing `privacy-check.sh`, plus one new check: no file in
`outputs/` may have a column that looks like an account name or a post, and no count below the minimum group size.

## 7. Where the author's request is wrong or risky

1. **"The projects page doesn't look fine" is half the problem.** The page is ordered by the wrong thing and says nothing that
   differs between projects. Cards will not fix that alone: most projects have no proposal, no problem and no ledger, so honest cards
   will show "problem not written yet" and "not measured yet" on most of them. That is the state of the projects, not of the page.
2. **Do not move Projects into the Explorer** (3.1). It would undo yesterday's merge and lose Farsi and no-JavaScript reading.
3. **The dataset cannot be the showpiece the way a data hub shows one.** No preview, no download, no sample, ever. What can be shown
   is the card, the time line, the totals already in the paper and the pipeline. If the page hints at more, it breaks the policy.
4. **Appendix D contradicts the policy** (1.12). Twenty posts quoted in full, with a political label each, are public now. Before
   the study is the first thing visitors see, the author should decide: remove them, replace them by paraphrase or a composite, or
   write down why they stay. This design does not touch the paper; it raises ticket P0.
5. **Being the flagship raises the chance that the thesis is matched to the pen name.** The exact figures (1,006,786,621 posts,
   464,712 accounts), the dataset's name and the figures are the same as in a thesis that was examined under a real name. The
   README already says the earlier history is private for this reason. The lead card therefore uses round numbers; the exact ones
   stay in More detail, where they are today. Whether that is enough is the author's call, not a design matter.
6. **"The answer" should not lead while the method is being redone.** The story page and the video state three findings as facts;
   they are AI drafts of a single study with one method. The author's second message says the same. So: "the answer so far", finding
   cards with states, and the video tile marked as made from the 2023 thesis.
7. **"Case" now means two things.** The seven-part page is called the case; the author calls the whole study the case study. The
   page is renamed "The story" in the interface; its address stays.
8. **The minimum group size has no number.** "Small groups are suppressed" cannot be checked by a tool or a reader. The health
   example uses seven; political affiliation needs the author's own, larger number. Until then the card says "not set yet".
9. **A run record for 2023 may not exist.** The design shows that honestly instead of reconstructing one by guesswork.
10. **Code-to-data is not built here.** It needs a person to check every output; with one maintainer it is a promise, so it is
    shown as planned with its three parts and nothing more.
11. **"4 EUR" next to a master's thesis reads as a joke.** The number is right for what it counts. It must always carry the
    sentence that the thesis work is not counted (4.9).
12. **Farsi words for the three political groups are an AI translation.** On a Farsi page for Iranian readers a wrong shade of a
    group's name is a real error. The layman persona's first reading is the check; until a Farsi speaker has read it, the Farsi
    lead card carries the "AI translation, not checked" mark the site already has.

## 8. Decisions (records in `site/decisions.md`, proposed by the design lead, an AI; the author confirms or overrules)

| Id | Decision | Reason in one line | Rests on |
|---|---|---|---|
| D-032 | Projects stays one generated page; it leads with one case study and shows the rest as cards in two kinds, parts inside their parent | The order and the content were wrong, not the address; one finder, Farsi and no-JavaScript reading are kept | this file 1 and 3; topic `versioned-research-artifacts` C8 |
| D-033 | A research project page is a frame for the author's study: whose words, which version, what is unfinished; AI summaries are marked until the author has checked them; findings carry the method version and the run | The author: the simplification is not necessarily accurate and the study will change | this file 4; topics `documenting-sensitive-datasets` C1 to C5 |
| D-034 | The project repository is the compendium; run files and small public outputs in Git, larger ones on a release, one archive copy with a DOI at submission; posts and account names never leave; no large-file tool now | The simplest thing that records what produced what, with a path to a permanent copy | this file 6; topic `versioned-research-artifacts` C1 to C7; `documenting-sensitive-datasets` C6 to C8 |

## 9. Build tickets

One Sonnet builder each. Preview only (`./build-sites.sh --only shell`, http://127.0.0.1:8094); never `publish.sh`. Shots at 375 and
1366, light and dark, English and Farsi, into `dev/shots/2026-12-12/projects/`. Every ticket ends with `python3 tools/ideas.py --check`,
`python3 tools/check_views_data.py`, `python3 tools/check_hardcoding.py`, `tools/ux-lint.py` and `tools/click-test.py` passing.
No ticket writes a post, an account name or a per-account number anywhere; no ticket edits the paper chapters.

| # | Ticket | Files | Accept when |
|---|---|---|---|
| **P0** | **For the author, not a builder:** decide on Appendix D; set the minimum group size; confirm the "Who holds it" sentence; say whether round numbers on the lead card are enough | `osos/wlf-propaganda`: `paper/wlf-paper-8-appendices.md`, `data/README.md` | Three answers are written in the release policy; until then the page shows "not set yet" / "not stated yet" and P3 does not link Appendix D from any card |
| P1 | Project fields: `family`, `lead`, `lead_line`, `lead_figure` in `graph.yml`; `build_rows` returns them plus money (spent, asked, funded) and the person; check: at most one lead, every top-level project has a family | `site/map/graph.yml` (the two fields on the 24 projects, `lead` on one), `tools/project_pages.py` (`build_rows`), `tools/check_views_data.py` | Rows carry the new fields; the lead card's fields are also in the read model under `api/` for the landing; a second `lead: true` fails the check; no slug is named in code |
| P2 | Shared look: the Explorer's card, tile and track variables as one CSS file the static pages load; the five-step track as HTML and CSS | `shell/projects.css`, `shell/project.css`, `explorer/src/styles.css` (extract variables only) | The track reads without colour, mirrors under `dir="rtl"`, passes contrast in light and dark; Explorer screens unchanged in shots |
| P3 | The Projects page of 3.2 and the card of 3.3: lead card, switch, chips, groups, parts inside the parent, Simple / More detail | `tools/project_pages.py` (`index_page`, `row_html` replaced by a card), `shell/projects.js`, `shell/projects.css`, `tests/test_projects_index.py` | At 375 the lead card's title is within the first screen and the first project card within 1,400 px; no "N projects" count and no id on the page; `?group=problem` and `?needs=funding` work with JavaScript off; no Taiwan part as a top-level card and "9 parts" shows nine small cards; every card has Source; 2,000 generated projects render with the group rule and under 150 KB of HTML; Farsi page mirrors |
| P4 | Problem page and topic use the same card for "Projects that answer this" | `tools/problems.py`, `shell/problem.js` | `/en/problems/truth-about-iran-online/` shows the WLF card and the proposals with the same component; card links back to the problem |
| P5 | `study/` in the WLF repository, copied by the build: `journey.yml`, `dataset.yml`, `method.yml`, `findings.yml`, `runs/thesis-2023.yml`, `CHANGELOG.md`, drafted **only from the paper, the method page and the data page**, every entry with its paragraph and `author_check: {state: unchecked}`; schema check | `osos/wlf-propaganda`: `study/*`; `build-sites.sh` (one `rsync` line); `tools/check_project.py` (schema, release classes, "no private path in outputs") | The check passes; every statement and number in the files is found at the paragraph it names (`tools/check_case.py` style); steps quote the method page by anchor, they do not rewrite it; the eight planned changes are mapped; nothing in the files that is not already public |
| P6 | Finding states and stale marks, computed (6.2) | `tools/project_pages.py` or new `tools/study.py`, `tools/check_case.py` (summaries list their findings), `tests/test_study.py` | Setting one step to `v1` in a test copy turns exactly the findings that rest on it to "Needs re-checking" and marks the story parts that use them; a number in `case.yml` with no finding fails the check |
| P7 | Project page head, journey and "the answer so far" (4.1 to 4.3) for any project with `study/` | `shell/project.html`, `shell/project.js`, `shell/project.css`, `tools/project_pages.py` | The question is the title; six journey steps with one current; three finding cards with whose-words, version, run and state; Simple and More detail differ as specified; "Not written yet: 30-second explanation ..." is gone from the top; a project without `study/` still renders |
| P8 | The dataset card (4.4) | same as P7, section component | Nine rows; two number tiles; the time line in HTML; rows without the author's answer read "not set yet" / "not stated yet"; a test greps the built page for `@`, for any Persian sentence longer than a hashtag, and for per-account words, and finds none; link to the research topic |
| P9 | The pipeline (4.5) and runs and shelf (4.6) | same, two section components | Eight steps with both states and release classes; planned changes shown on their steps in the author's words; the 2023 run says no record was kept; six shelf tiles, each with what is there and what is not; the three-step "Public / Runs for someone else / Redone by someone else" line with none lit; sideways scroll stays inside the section at 375 |
| P10 | Paper chips, Explained tiles, Help cards, Money row, Sources (4.7 to 4.9), the two rows "Knowledge this project added" and "Ideas it came from" (3.6); rename "Case" to "The story" in the interface | same; `shell/case.js` (label only), `site/map/views.yml` if the label lives there, Farsi strings | Eight chapter chips with state and three links; explained tiles carry the AI-summary chip; six help cards each open Add with kind and project filled; the sentence about the thesis work under "spent"; the old address `/en/case/wlf-propaganda/` unchanged |
| P11 | Propose a correction on every block; "Challenged" line under a block; closed-writing fallback | `shell/project.js`, `shell/say.js`, `say/server.py` (accept `part` ids of study blocks), `tools/open_queue.py` | On the preview a correction on one finding goes to the queue and, approved, shows under that finding; with writing closed the button explains and shows Source |
| P12 | The author's check: dashboard list "Summaries to check" writing `author_check`; public chip changes | `dashboard/` (one list), `tools/study.py` (write), project page chip | Marking one finding Accurate shows "Checked by the author, <date>" after the build; Not accurate shows the note and keeps the block; the commit is the author's; no AI can set the field (the tool refuses without the dashboard's person token, as approvals do) |
| P13 | Run tooling: `tools/new_run.py` writes a run file (date, method version, code commit, environment file hash, outputs with checksums and release class) and, on request, creates the release on the Git host; privacy check for `outputs/` | `osos/wlf-propaganda`: `tools/` or main `tools/new_run.py`, `privacy-check.sh` (outputs rule), `env/README.md` | A dry run on a fake output folder produces a valid run file; an output with a column named like an account, or a count below the set minimum, is refused; with no minimum set, any public output is refused; shots of the page with one test run |
| P14 | Archive copy at submission: a written procedure and a `CITATION.cff`; the "How to cite" row | `osos/wlf-propaganda`: `docs/ARCHIVE.md`, `CITATION.cff` (pen name only) | The procedure lists what goes into the deposit and what never does; nothing is uploaded by a builder; the row is hidden until a DOI is in `study/journey.yml` |
| P15 | Farsi for the new strings and the WLF `study/` texts, marked AI translation, not checked | `locales/fa`, `reader/src/i18n/fa.json`, `study/*.fa.yml` or the po route the site uses | `/fa/projects/` and `/fa/projects/wlf-propaganda/` have no English interface word; group names match those already used in `case.fa.yml`; the mark shows |
| P16 | Shots and a walk-through of the five flows of section 5, with a list of what failed | `dev/shots/2026-12-12/projects/`, `docs/REVIEW-2026-12-12-PROJECTS.md` | 375 and 1366, light and dark, English and Farsi, for both pages; each flow walked with the number of taps; an Opus or Fable review before anything is promoted |

Order: P0 (author) in parallel; P1 → P2 → P3 → P4; P5 → P6 → P7 → P8 → P9 → P10; P11 and P12 after P7; P13 after P5; P14 and P15 last; P16 closes.
Must not touch: the record page, profile, People, landing (the connections design); `site/projects/wlf-propaganda/` in the main
repository (it is a copy; the source is `osos/wlf-propaganda`); the paper chapters; `publish.sh`.
