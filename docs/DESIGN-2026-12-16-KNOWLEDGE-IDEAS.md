# Knowledge, Ideas, and the platform as a project: where each record belongs

By claude-fable-5-2 (AI), UX and information designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.

It answers the author (2026-12-16, put into plain English): "The knowledge base and the ideas pages are terrible. For example
'A tree or a web? Does the shape of knowledge affect beginners?' That is an idea about implementation. The platform needs a
place to show its own problems too, as a project. It is not knowledge; it is a specific problem. Knowledge is what we know, and
theories."

Read for this: `docs/PAGE-MAP.md`, `DESIGN-2026-12-16-PLATFORMS.md`, `DESIGN-2026-12-12-WORKSPACE.md` (D-041),
`DESIGN-2026-12-16-DATA-AND-API.md`, `site/map/views.yml`, `graph.yml`, `ideas.yml`, `areas.yml`, the 26 research files,
`site/problems/*.yml`, `explorer/src/Views.tsx`, `Outline.tsx`, `Workspace.tsx`, `tools/ideas.py`. Measured today on the preview
(127.0.0.1:8094) with Playwright at 375 and 1366: shots in `dev/shots/2026-12-16/knowledge-ideas/`; counts taken by script from
`/api/graph-views.json` and `graph.yml`. Not done: nothing was built or moved; no reader saw the mockups; the Farsi words are an
AI draft. Sizes: **XS** up to two hours, **S** up to half a day, **M** one to two days.

## 0. The answer on one page

- **The line.** Knowledge is what people know about the world. An idea is what someone proposes to do. A problem is what is wrong
  or unknown and could be worked on. What OSOS itself decided, built, tried, read for its design or still has to solve belongs
  to **the platform as a project** (project `osos`), not to Knowledge.
- **What is wrong today.** Knowledge shows 26 written notes; 19 of them are our own design reading. The 96 wiki pages, 53 sourced
  claims and 53 cited works about the world are not on it; 96 topics that have a page are labelled "not written yet". Ideas is
  one alphabetical list of 82 links in which 23 are not ideas (questions, site faults, proposals).
- **One field decides, not a list of ids:** `subject: world | platform` on a record, with a default per kind. Views filter on it.
- **What moves:** 19 research notes, 21 questions and 7 site problems leave Knowledge and Ideas and appear under the platform
  project. No file moves and no address breaks.
- **First screens:** Knowledge opens on the fields of knowledge as tiles with a search box; Ideas opens on the five categories
  with idea cards that say what each idea answers. The workspace (D-041) stays one tap below, on every note.
- **Slice 1 (one day):** the field, the three filters, two new rungs on the platform page. No new screen. Tickets in section 7.

## 1. What the two pages show today

### 1.1 Knowledge, `/explore/#/knowledge`

Code: `Views.tsx` wraps `Outline.tsx` in `Workspace` with `only="knowledge"`. Data: the lens `knowledge` in `views.yml`
(`kinds: [topic, research]`), built by `tools/ideas.py`.

| On the screen | Fed by | Count |
|---|---|---|
| "Written so far": cards, alphabetical, 8 then "Show more" | kind `research`: one file each in `site/projects/*/research/*.yml` | 26, of which **19 are design research** (13 from project `osos`, 6 from `osos-ideas`) and 7 are about the world |
| "The whole outline": a tree with "written / some written / not written yet" | kind `topic` from `graph.yml` `topics:`, the `branch` links, and the research notes hung on topics | 106 topics in the file (115 nodes); 3 trunks and one orphan ("Human and synthetic voice in narration") |
| "Find a topic" | titles of both kinds | |
| Right pane at 1366, "Graph" tab at 375: dots, "Written / Not written yet" | the same two kinds | about 140 dots, 8 named |
| "Want to learn step by step? Go to Education" | fixed text in `Outline.tsx` (ticket K1, done today by the other builder) | |

What a visitor reads first, at both widths: "A tree or a web? How the shape of a map of knowledge affects beginners", "Browsing
connected ideas: a picture or a list?", "Forums: how Discourse lets newcomers in and keeps spam out", "From one person deciding to
a community deciding". Of the first eight cards, six are our design reading.

Three faults in the data behind it, found today:

1. **"Written" means "has a research note".** A topic with a wiki page counts as not written. `graph.yml` gives 96 of 106 topics
   a `page:`, but as a full address (`https://ososcience.duckdns.org/en/wiki-...`), and `tools/ideas.py` keeps a page only when it
   starts with `/`. So no topic node has a link to its page, and "Not written yet: Natural sciences, Applied sciences..." is false.
2. **The sourced claims are not there.** `graph.yml` holds 53 `claims:` and 53 `works:` (with DOI), 2 case studies and one "bug in
   an argument". Only the case studies reach the Explorer's data; none is on Knowledge. The page promises "with sources" and shows
   the sources of our design notes.
3. **Farsi:** with `?lang=fa` the frame is Farsi but "Knowledge", "Written so far", "The whole outline" and every badge stay
   English (they are fixed in `Outline.tsx`).

### 1.2 Ideas, `/explore/#/ideas`

Code: `IdeasHome` in `Views.tsx`, with the list `IDEA_KINDS = ["idea", "problem", "question", "proposal"]` fixed in code
(`views.yml` says `kinds: [idea]` for this view; the code does not read it). Grouped by `area`, sorted by title.

| On the screen | Fed by | Count |
|---|---|---|
| Five headings with a number | `areas.yml` | Education 16, Open science 14, The platform 25, Digital democracy 24, Computational propaganda 3 |
| Under each: bare titles as links | `graph.yml` `records:` of kind idea, question, problem, issue; `proposals:` | 82 links: 59 ideas, 14 questions, 5 problems, 4 proposals |
| Left pane at 1366: a category filter; right pane: a dot graph labelled "Written / Not written yet" | the same | the legend belongs to Knowledge and means nothing here |

What a visitor reads: a list of titles with no sentence, no person, no state, no reason. Under "Education": "Name". Under "Open
science": "Authorship rule", "Citations", "Identity", "Journal policy", "ORCID login" (open design questions). Under "The
platform": "The Git record failed to load its files under /git/" (a fixed site fault). At 375 the page is 3,600 px of links.
Every idea already has a sentence of at most 140 characters (`ideas.yml`) and 58 of 59 have a "why" line; neither is shown.
Only 6 of 59 ideas carry a link to the problem or question they answer.

## 2. The line

One question sorts a record: **would this still be true, and worth reading, if OSOS did not exist?**

| | It is | Test | Examples here |
|---|---|---|---|
| **Knowledge** | What people know about the world: topics, theories, findings and claims with their sources, how they changed, how sure we are, what is disputed or unknown | True without OSOS. Has, or should have, a source outside OSOS | Cognitive load; the five schools of open science; "vTaiwan's Uber case ended in a new regulation" (claim, with source); Sweller 1988 (work) |
| **Ideas** | What someone proposes to do, for the world or for OSOS. Saved, not built | Says "let us..." or "what if...". Not yet decided | "Documentaries that grow"; "Trial zones for new technology"; "A wiki joined with Git, questions and discussions" |
| **Problems** | What is wrong or unknown and could be worked on. Every problem belongs to a project | Says "this is wrong" or "nobody knows". Names no solution | "Propaganda: a bug in democracy"; "The WLF tweet data are not labelled" |
| **The platform project** (`osos`) | OSOS as one project among the others: its vision, principles, decisions, features, requirements, user stories, things tried, **its own open problems and questions, and what it read to design itself** | Only makes sense because OSOS exists | "A tree or a web?" (read to choose between an outline and a graph); "Which writing and review editor?"; "Level-tab explainers are bad UX"; every feature and decision |

Four consequences:

1. **A design note is not knowledge, but the finding inside it is.** "A tree or a web?" was written to decide how OSOS draws its
   map: platform. Its first claim (Amadieu et al. 2009: beginners learn more with a tree-shaped map; 24 adults, one study) is a
   finding about the world. The note goes to the platform project now. Later (ticket P4) such a claim is lifted into Knowledge as
   a claim under its topic, and the note links to it. The unit of Knowledge is the topic and the claim, not our reading report.
2. **A topic is knowledge even when the platform uses it.** "Design", "Version control", "Knowledge graphs", "Platform" are
   fields of the world and stay in the tree. What hangs under them changes.
3. **Ideas about OSOS stay in Ideas.** The author: ideas for the world and for OSOS. The category "The platform" is where they
   are. What leaves Ideas is what is not an idea: questions, problems, proposals, and (never shown there, and never to be)
   features, requirements, decisions.
4. **The platform's problems are problems, in their project.** The Problems page lists problems by project. The platform's own
   appear there in one group, "OSOS, the platform", and on the platform page. They are not mixed with propaganda.

## 3. The field: `subject`

`subject: world | platform`. Not `about`: that word is taken (the link from a record to its topics, 396 links).

How a record gets its value, in this order, all in data:

1. The record says so (`subject:` in its file or row).
2. Its kind has one value: `subject:` on the kind in `views.yml` `kinds:`.
3. For a kind marked `subject: by-scope`: `platform` when the record's `scope` (or `from_project`) is the platform project or a
   project that is part of it; else `world`. The platform project is named once: `platform_project: osos` in `views.yml`.

`tools/ideas.py` writes `subject` on every node of `graph-views.json`. A view, a lens, a navigator tree and a ladder rung may
carry `subject:` and then show only those records. No view names a record or a project. In the schema of the data design
(`record.schema.json`) it is one more optional property, `"subject": {"enum": ["world", "platform"]}`, and `rules.yml` holds the
per-kind defaults.

Checks (`tools/tree.py`, `tools/ideas.py`): every research file has `subject`; a file with `used_in_design` and `subject: world`
is an error; a record with `subject: platform` in the Knowledge lens is an error.

## 4. Every kind, classified

Counts from `graph-views.json` and `graph.yml` today. "Home" is where the record is listed; any page may link to it.

| Kind | Count | `subject` | Home | Moves? |
|---|---|---|---|---|
| topic | 106 | world | **Knowledge** (the tree) | No. The orphan "Human and synthetic voice in narration" needs a parent (multimedia learning) |
| wiki page | 96 | world | **Knowledge** (the text of its topic); Education shows it in order | Becomes visible: a topic with a page is "written" (K-fix in slice 1) |
| claim | 53 in `graph.yml`, more inside research files | world | **Knowledge**, under its topic, with its source | Becomes visible (slice 2) |
| work (paper, book) | 53 | world | **Knowledge**, as the source of claims | Becomes visible (slice 2) |
| case study | 2 | world | **Knowledge** (vTaiwan, Iran), linked from its project | No |
| bug in an argument or theory | 1 | world | **Problems** ("People can be manipulated", already the `bug:` of the propaganda problem) | No |
| research note | 26 | **mixed: per record, table 4.1** | 7 Knowledge, 19 platform project | **19 move** |
| idea | 59 | by its category; shown either way | **Ideas** | No. Four to ask the author about: 4.3 |
| question | 21 | by-scope: all 21 are `osos` | **Platform project**, "Problems and questions" | **All leave Ideas** (14 were listed there). Table 4.2 |
| problem, issue | 9 nodes | by-scope | 7 `osos/P-*`: platform project. `wlf-propaganda/P-001`: Problems, under its project. `bug/manipulation`: Problems | **5 leave Ideas** |
| problem page | 2 (`site/problems/*.yml`) | world | **Problems** | No |
| proposal | 4 | by what it answers | **Problems** (as the proposals of a problem) and its project | **4 leave Ideas**; an idea shows "a proposal exists" as a link |
| project | 25 | `osos` and its parts (`osos-ideas`, and to be linked: `dev-dashboard`, `landing-page`, `qa`): platform. Others: world | **Projects** | No |
| deliverable, video | 37, 13 | follows its project | its project, Video pages | No |
| decision | 42 | platform | Platform project; the Decisions record | No (never on Knowledge or Ideas) |
| exploration ("something tried") | 17 | platform | Platform project | No |
| goal, way | 1, 10 | platform | Vision; platform project | No |
| principle, infrastructure | 13, 7 | platform | Platform project | No |
| feature, story, flow, requirement, author request | 55, 34, 7, 39, 103 | platform | Platform project | No (never on Ideas) |
| area (the five categories) | 5 | none: a way to sort | Ideas | No |
| person, persona | 1, 3 | none | People | No |
| discussion, comment | 58, 0 public | follows its record | under its record | No |

### 4.1 The 26 research notes, one by one

The signal already in the data: all 19 platform notes carry `used_in_design:` and none of the 7 others does. `from_project` does
not decide (the knowledge-tree project is part of building OSOS, and its notes are about the world), so the field is explicit.

| `subject: world` (stay in Knowledge) | From project |
|---|---|
| Cognitive load; Multimedia learning; Open science and its five schools of thought; Segmenting and the testing effect; Video in learning | knowledge-tree-education-open-science |
| Open consultation and civic technology: vTaiwan, and what the research covers; Deliberation: what it asks for, and who is willing to take part | digital-democracy-iran-2023 |

| `subject: platform` (move to the platform project, "Design research") | From project |
|---|---|
| A tree or a web? How the shape of a map of knowledge affects beginners; Browsing connected ideas: a picture or a list?; Idea and argument mapping, and how deliberation tools show who said what; Linked notes: what Obsidian does for connecting ideas; Many ideas, one person, one product; Showing many people: how large platforms list contributors | osos-ideas |
| Open AI infrastructure: the Hugging Face Hub and model cards; Solving problems together in the open: Polymath and Zooniverse; Working on someone else's idea; Platforms for democratic participation: Decidim, Loomio and Pol.is; Showing the discussion behind an idea or a decision; Showing a dataset that cannot be published; Social media without one owner: Mastodon; Forums: how Discourse lets newcomers in and keeps spam out; Learning and open knowledge: Khan Academy, Wikipedia and Wikidata; Where research is kept: OSF and Zenodo; Where open-source work happens: software forges; From one person deciding to a community deciding; Keeping the versions, runs and outputs of a research project | osos |

How they move: one line, `subject: platform`, in each of the 19 files (and `subject: world` in the 7). The files stay where they
are, the address `#/r/research/<id>` stays, the note keeps its `broader` topics as "about" chips. It stops being a branch of the
tree and a "written" card. Eight of the 19 describe things in the world (forges, repositories, Mastodon, Decidim, Wikipedia):
they are the first candidates for ticket P4, where their sourced claims become claims in Knowledge.

### 4.2 The 21 questions and 9 problems

| Records | Subject | Home |
|---|---|---|
| Q-001 to Q-016 (audience levels, editor, citations, authorship rule, journal policy, ORCID login, identity, hosting, certainty ratings, name, verification, governance, being heard while sign-up is closed, crediting outside videos, the shared-cost rule, Farsi text-to-speech) | platform | Platform project |
| Q-017 to Q-021 (safety from surveillance; counting people without identities; manipulation with no moderator; trusting anonymous experts; funding into a sanctioned country) | platform | Platform project. **Question for the author:** these five are also open problems of the world that others work on. Each could be raised as a problem page of its own with OSOS as the case. I did not move them |
| osos/P-004, P-005, P-006 (open); P-007 (resolved) | platform | Platform project |
| osos/P-001, P-002, P-003 (resolved faults of the site, audience technical) | platform | The decisions record and the dev workbench only, as PAGE-MAP already says. Not listed on Problems |
| wlf-propaganda/P-001 "The WLF tweet data are not labelled" | world | Problems, under project wlf-propaganda |
| bug/manipulation; `propaganda`, `truth-about-iran-online` | world | Problems |

### 4.3 Ideas: all 59 stay, four to ask about

The author: "not features or requirements". No feature or requirement is listed in Ideas today. Eight ideas have the state
"built". Four of them read as a feature or a working rule and not as an idea someone could still take up: I-040 "Light and dark
theme, always both", I-030 "A landing page that links each principle to the tool that provides it", I-042 "Every task is
measured", I-044 "A stronger AI model plans and checks before a cheaper model builds". They are the author's records, so I move
none. In the design, built ideas fold into one closed line at the end of their category ("Built: 7"), each with a link to what
carries it. If the author says these four are features, one field on the record (`became: <feature id>`) takes them out.

Ideas after the filter: Education 11, Open science 5, The platform 20, Digital democracy 20, Computational propaganda 3.

## 5. Knowledge: the first screen

**Who and why.** Someone who wants to look something up: "what is known about X, and how do they know?" (Learning X in order is
Education; the two link to each other.) She does not know our words, did not write the notes, and may read Farsi on a phone.

**What she sees first:** a question box, then the fields of knowledge as tiles. Not a graph, not our notes, not a pane of
controls. Each tile says what the field is in one line and shows, as a row of small marks, how much of it is written. The marks
are data, one per topic, and each is a link; they make the page honest about its gaps without a list of "not written yet".

**How she finds something:** (1) type a word: topics, then claims; (2) tap a field, then a topic; (3) from a lesson in
Education, "This topic in Knowledge".

**The levels,** each one tap deeper, each with a path back on top:

| Level | Screen | Shows |
|---|---|---|
| 0 | Knowledge | Search; the fields as tiles; "Findings with their sources" (a few claims); the ways on |
| 1 | A field (for example Psychology) | One line of what it is; its topics as rows: name, one line, state; fields inside it |
| 2 | A topic (for example Cognitive load) | In plain words. What is established: claims, each with its source and its limits. What is disputed or not known. How the idea changed (history). Learn it step by step (Education). Ideas and problems about it |
| 3 | A claim or a source | The exact statement, the work with its DOI, what was read and when, who or what checked it |

Levels 2 and 3 exist today as the workspace note of a topic (`#/r/topic/...`) with its local graph and links (D-041): unchanged.
The reader setting "For everyone / Academic" (D-025) applies on level 2. Levels 0 and 1 are new and are plain pages: no navigator
pane, no graph pane, no Outline / Graph / Navigator tabs. The outline and the graph are two links at the foot of level 0.

**State of a topic, three words, never "T" or "§":** "With sources" (it has claims with a source), "To read" (it has a text),
"Not written yet". Every text carries the line it has today: an AI wrote it, no person has reviewed it.

**"How sure we are":** not a rating yet. Q-009 (certainty ratings) is open and the rules forbid an AI draft from rating
certainty. Until a person rates, a claim shows what the data has: the source, whether the statement was confirmed in it, and
its limits in words ("one study, 24 adults"). That is honest and it is already more than most pages say.

### 375

```
+-------------------------------------+
| OSOS   [search] [versions] [theme]  |
+-------------------------------------+
| Knowledge                           |
| What people know about the world,   |
| where it comes from, and how sure   |
| we are.                             |
| +---------------------------------+ |
| | Look something up               | |
| +---------------------------------+ |
| e.g. peer review, propaganda        |
|                                     |
| FIELDS                              |
| +---------------------------------+ |
| | How science works             > | |
| | Method, evidence, review,       | |
| | ethics, open science            | |
| | ●●●●●●◐◐◐◐◐◐◐◐○  15 topics      | |
| +---------------------------------+ |
| +---------------------------------+ |
| | Social sciences               > | |
| | People and societies            | |
| | ●●●●◐◐◐◐◐◐◐◐◐◐◐◐◐◐○○  41        | |
| +---------------------------------+ |
| | Natural sciences              > | |
| | ◐◐◐◐◐◐◐◐◐◐◐◐◐  13                | |
| +---------------------------------+ |
| | Formal sciences ...  Humanities | |
| | ...  Applied sciences           | |
|                                     |
| ● with sources  ◐ to read  ○ not    |
|   written yet                       |
|                                     |
| FINDINGS WITH THEIR SOURCES         |
| +---------------------------------+ |
| | New information passes through  | |
| | a small working memory...       | |
| | Cognitive load · Sweller and    | |
| | others 2019 · confirmed in the  | |
| | source, by an AI                | |
| +---------------------------------+ |
| All findings >                      |
|                                     |
| Learn a topic step by step:         |
| Education >                         |
| See everything as: an outline ·     |
| a map of connections                |
| Texts are AI drafts, not reviewed   |
| by a person.                        |
+-------------------------------------+
| Education Knowledge Ideas Probl.. + |
+-------------------------------------+
```

The title starts under the bar (about 70 px), the search box ends near 230, the first tile near 290. Tiles are one column, the
whole tile is the target (at least 72 px high). Marks are 10 px, wrap to two lines at most, and are not tap targets on the
phone (the tile is); at 1366 each mark is a link with the topic's name on hover and focus.

### 1366

```
+--------------------------------------------------------------------------------------------------------+
| OSOS  Education  [Knowledge]  Ideas  Problems  Projects  Writing  Git  People   [search]  + Add  ...   |
+--------------------------------------------------------------------------------------------------------+
|                                                                                                        |
|  Knowledge                                                                                             |
|  What people know about the world, where it comes from, and how sure we are.                           |
|  +----------------------------------------------------------------+                                    |
|  | Look something up     e.g. peer review, propaganda             |                                    |
|  +----------------------------------------------------------------+                                    |
|                                                                                                        |
|  FIELDS                                                        | FINDINGS WITH THEIR SOURCES           |
|  +--------------------+ +--------------------+ +-------------+ | +-----------------------------------+ |
|  | How science works  | | Social sciences    | | Natural     | | | New information passes through a  | |
|  | Method, evidence,  | | People and         | | sciences    | | | small working memory...           | |
|  | review, ethics     | | societies          | | Matter,     | | | Cognitive load · Sweller 2019     | |
|  | ●●●●●●◐◐◐◐◐◐◐◐○    | | ●●●●◐◐◐◐◐◐◐◐◐◐◐◐○○ | | life, earth | | | confirmed in the source, by an AI | |
|  | 15 topics          | | 41 topics          | | ◐◐◐◐◐◐◐◐◐◐  | | +-----------------------------------+ |
|  +--------------------+ +--------------------+ +-------------+ | | vTaiwan's Uber case ended in a    | |
|  +--------------------+ +--------------------+ +-------------+ | | new regulation                    | |
|  | Formal sciences    | | Humanities         | | Applied     | | | Civic tech · Hsiao 2018 · insider | |
|  | Maths, logic,      | | Philosophy,        | | sciences    | | | account                           | |
|  | computing          | | history, language  | | Medicine,   | | +-----------------------------------+ |
|  | ●●◐◐◐◐◐◐◐◐◐○       | | ●◐◐◐◐◐◐◐           | | engineering | | All findings >                        |
|  +--------------------+ +--------------------+ +-------------+ |                                       |
|  ● with sources   ◐ to read   ○ not written yet                | Learn a topic step by step:           |
|                                                                | Education >                           |
|  See everything as: an outline · a map of connections          |                                       |
|  Texts are AI drafts, not reviewed by a person.                |                                       |
+--------------------------------------------------------------------------------------------------------+
```

Content width 1,200 at most; tiles three in a row; the right rail is a quarter of the width and drops under the tiles below
1,000. No left navigator and no dot graph on this screen. "An outline" opens today's tree (`#/knowledge/outline`, the existing
`Outline` in the workspace); "a map of connections" opens the graph view on topics.

**Where the tiles come from:** the topics two steps from the trunk, from data: a new key on the lens, `home: {tiles_under:
[science, humanities], more: [education]}`, or simply `level: 2` topics that have children. "How science works" is not a topic
today (scientific method, philosophy of science, research ethics and open science sit straight under Science); either the lens
names a tile that gathers them or they show as four small tiles. The builder shows both to a Fable reviewer before choosing.

**Farsi.** All words of levels 0 and 1 come from `views.yml` (`words`, `words_fa`), none from the code. The grid, the marks
and the path mirror; a title that is still English is set `dir="ltr" lang="en"` inside the Farsi frame. Draft words: دانش ·
«آنچه مردم دربارهٔ جهان می‌دانند، از کجا آمده و چقدر مطمئنیم» · «چیزی را جست‌وجو کنید» · رشته‌ها · با منبع · برای خواندن ·
هنوز نوشته نشده · یافته‌ها با منبع. Not checked by a native speaker.

## 6. Ideas: the first screen

**Who and why.** Someone who wants to see what people here propose, or who has an idea. She reads a title only if it tells her
something; she decides in one line whether to open it.

**What she sees first:** the five categories as a coloured row (the colours the graph already uses, each with its name), then
the ideas as cards. A card is the whole of an idea in four lines: its name, its one sentence, what it answers, where it stands.
A list of 82 bare titles becomes five groups of four cards, each with "All 20".

**What a card says, and from which data:**

| Line | Data | Today |
|---|---|---|
| Title | `ideas.yml` `title` | 59 of 59 |
| One sentence | `ideas.yml` `sentence` (at most 140 characters) | 59 of 59 |
| "Answers: <problem or question>" as a link; when there is no link, "Why: <the why line>" | `answers` link; else `why` | link 6, why 58 |
| State in a word: Proposed · Being tried · Built | `stage` | proposed 36, underway 15, built 8 |
| Who raised it | `by` | 59 |

**Linking each idea to its problem** is content work, not layout: 53 ideas have no problem to point at. Ticket I4 has an AI
propose one `answers` link per idea, to a problem that exists or to a new one-line problem, each marked `by: ai` and shown as
"proposed link" until the author confirms. Until then the card says "Why", which is true, and not "Answers", which would be a
guess.

**Order.** Inside a category: being tried, then proposed, newest first; built ideas fold into one closed line. Never by a count
(D-036).

**How she finds something:** the category row (also the filter); a search box over titles, sentences and tags; two filters as
chips: the state, and "For the world / For OSOS" (`subject`). Every setting is in the address.

**The levels:** 0 Ideas (categories and cards) → 1 one category (`#/ideas/education`, all its cards, grouped by what they
answer once I4 is done) → 2 one idea, as the workspace note it is today (`#/r/osos/I-048`: why, what came of it, discussion,
local graph, links) → 3 the discussion steps and the record's history. Level 2 and 3 are unchanged (D-041).

### 375

```
+-------------------------------------+
| OSOS   [search] [versions] [theme]  |
+-------------------------------------+
| Ideas                               |
| What people propose, for the world  |
| and for OSOS. An idea is saved      |
| here until someone takes it up.     |
| [ Find an idea                    ] |
|                                     |
| ● Education                   11  > |
| ● Open science                 5  > |
| ● The platform                20  > |
| ● Digital democracy           20  > |
| ● Computational propaganda     3  > |
|                                     |
| (Any state v)  (World and OSOS v)   |
|                                     |
| ● EDUCATION                         |
| Helping people learn, from the      |
| basics up.                          |
| +---------------------------------+ |
| | Use good videos that already    | |
| | exist                           | |
| | Put a good outside video on a   | |
| | lesson instead of making one.   | |
| | Why: making every video costs   | |
| | time nobody has.                | |
| | Proposed · Jolly Ocelot         | |
| +---------------------------------+ |
| +---------------------------------+ |
| | Fill the wiki with scientific   | |
| | knowledge                       | |
| | ...                             | |
| | Being tried · a proposal exists | |
| +---------------------------------+ |
| All 11 in Education >               |
|                                     |
| ● OPEN SCIENCE                      |
| ...                                 |
|                                     |
| [ + Add an idea ]                   |
| See how the ideas connect >         |
+-------------------------------------+
| Education Knowledge Ideas Probl.. + |
+-------------------------------------+
```

The category rows are 44 px each, so all five and the first card's title are within the first screen and a half. Two cards per
category on the phone, four at 1366. (The card texts above are placeholders in the right shape; the real ones come from the
records.)

### 1366

```
+--------------------------------------------------------------------------------------------------------+
| OSOS  Education  Knowledge  [Ideas]  Problems  Projects  Writing  Git  People   [search]  + Add  ...   |
+--------------------------------------------------------------------------------------------------------+
|  Ideas                                                                              [ + Add an idea ]  |
|  What people propose, for the world and for OSOS. An idea is saved here until someone takes it up.     |
|                                                                                                        |
|  +----------------+ +----------------+ +----------------+ +----------------+ +---------------------+   |
|  | ● Education    | | ● Open science | | ● The platform | | ● Digital      | | ● Computational     |   |
|  | 11 ideas       | | 5 ideas        | | 20 ideas       | |   democracy 20 | |   propaganda  3     |   |
|  +----------------+ +----------------+ +----------------+ +----------------+ +---------------------+   |
|  [ Find an idea                         ]   (Any state v)   (For the world and for OSOS v)             |
|                                                                                                        |
|  ● EDUCATION   Helping people learn, from the basics up.                        All 11 in Education >  |
|  +------------------------+ +------------------------+ +------------------------+ +------------------+ |
|  | Use good videos that   | | Fill the wiki with     | | Every text at rising   | | A tree of        | |
|  | already exist          | | scientific knowledge   | | levels, down to        | | science through  | |
|  | one sentence           | | one sentence           | | children               | | time             | |
|  | Why: ...               | | Answers: ... >         | | Why: ...               | | Why: ...         | |
|  | Proposed · J. Ocelot   | | Being tried            | | Proposed               | | Proposed         | |
|  +------------------------+ +------------------------+ +------------------------+ +------------------+ |
|                                                                                                        |
|  ● OPEN SCIENCE   How knowledge is built, checked, shared and kept alive in the open.     All 5 >      |
|  +------------------------+ +------------------------+ ...                                             |
|                                                                                                        |
|  See how the ideas connect >   (the graph view, ideas only, coloured by category)                      |
+--------------------------------------------------------------------------------------------------------+
```

No navigator pane and no dot graph on this screen. The five tiles scroll to their group and, pressed again, open the category
page. The graph is one link away and opens already filtered and coloured, which is the one place where a picture of ideas says
something a list cannot (what led to what).

**Farsi.** Words from `views.yml`; categories already have Farsi names to add in `areas.yml` (`title_fa`, `sentence_fa`). The
tiles, cards and chips mirror; idea texts stay English until translated and are set `dir="ltr"`. Draft words: ایده‌ها · «آنچه
مردم پیشنهاد می‌کنند، برای جهان و برای OSOS» · پاسخ به · چرا · پیشنهادشده · در حال آزمودن · ساخته‌شده · افزودن ایده.

## 7. The platform as a project, and the Problems page

- **One project, two doors that exist.** `/en/projects/osos/` is its home (the story); `/explore/#/osos` is its record, the
  ladder "from the reason it exists down to what is built". Both are reached from Projects and from the "Platform" link in the
  footer. No new page.
- **Two new rungs on the ladder,** as data in `views.yml` `ladder:`: "Problems and questions: what is wrong or undecided?"
  (kinds problem, question; `subject: platform`; grouped by state; resolved ones folded) and "Design research: what did we read
  before deciding?" (kind research; `subject: platform`; each note with the decisions it grounds, from `grounds:`). Later a
  third, "Things tried" (17 explorations, today only in the decisions record).
- **The project home** gets one door, "Problems and research", that links to those two rungs (it links, it does not copy).
- **The Problems page** (`/en/problems/`) keeps the world's problems first. Below them, one group per project that has open
  problems; for the platform a single card: "OSOS, the platform: 3 open problems, 20 open questions ›" to the rung. Rule in data:
  kind problem, issue or question, `subject: platform`, state open, audience not technical. Site faults stay off (PAGE-MAP).

## 8. Tickets for a Sonnet builder

Start after ticket K1 of the platforms design has landed (it touches `Outline.tsx` and the Knowledge route).

**Slice 1: the line, in data and filters (one day). No new screen.** Order: KI1, KI2, KI3, KI4, KI5.

| # | Size | What | Done when |
|---|---|---|---|
| KI1 | S | `subject`: one line in each of the 26 research files (table 4.1); `subject:` per kind and `platform_project: osos` in `views.yml` (table 4); `tools/ideas.py` writes it on every node by the three rules of section 3; the checks of section 3 in `tools/tree.py` | Every node of kind research, question, problem, topic has `subject`; checks pass; the counts are 19 and 7 |
| KI2 | XS | The lens `knowledge` and the navigator tree `knowledge` get `subject: world`; `Outline.tsx`, its search, the cards and the lens picture keep only matching records. Nothing names an id | The first eight cards hold no design note; "A tree or a web?" still opens at `#/r/research/hierarchy-and-links-for-learners` |
| KI3 | XS | A topic with a wiki page is written: `tools/ideas.py` keeps the path of `page:` when it is a full address on our own host; the lens's `written_when` accepts a page; the badge words become "With sources", "To read", "Not written yet" and come from the lens `words` (with `words_fa`) | The tree no longer says "Not written yet: Natural sciences"; a topic links to its wiki page |
| KI4 | XS | Ideas reads its kinds from the view (`views.yml` `kinds: [idea]`), not from `IDEA_KINDS`; each row adds the idea's sentence under the title; the right pane's legend "Written / Not written yet" is not drawn on Ideas | 59 rows in five groups (11, 5, 20, 20, 3); no question, fault or proposal |
| KI5 | XS | Two rungs in `ladder:` (section 7) with `subject: platform`; the rung filter in `common.tsx` reads `subject`; `tests/pw_knowledge_ideas.py` at 375 and 1366 asserts the counts above and saves shots | 19 notes and the 21 questions and 7 problems are reachable from `/explore/#/osos`; test passes; shots to a Fable reviewer |

**Slice 2: the Knowledge first screen (three to four days).**

| # | Size | What | Done when |
|---|---|---|---|
| K2 | M | Level 0 of section 5 as a plain page (no workspace frame): search, field tiles with marks, the ways on; words in `views.yml` en and fa; today's outline moves to `#/knowledge/outline` | Title within 80 px and the first tile within 300 px at 375; no sideways scroll; Farsi mirrors |
| K3 | S | Level 1, a field page: its topics as rows with state, fields inside it, the path back | Three taps from Knowledge to any topic |
| K4 | M | Claims and works become records the Explorer knows (kinds `claim`, `work` in `views.yml`, from `graph.yml` and from the claims inside the 7 world notes), each under its topic; "Findings with their sources" and the "With sources" state read them | A claim page shows statement, source, what was checked; no certainty rating is invented |
| K5 | S | Search over topics, then claims; nothing found says so and offers "Suggest a topic" (the Add form) | Works with the keyboard and a screen reader label |
| K6 | S | Test and shots at 375 and 1366, en and fa; **the shots go to the author before publishing** | Author has seen it |

**Slice 3: the Ideas first screen (two to three days).**

| # | Size | What | Done when |
|---|---|---|---|
| I1 | M | Level 0 of section 6 as a plain page: category tiles, cards (title, sentence, answers or why, state, who), "All n", order of section 6; built ideas folded | Five categories and a card title in the first screen and a half at 375 |
| I2 | S | Search, the state chip, the "For the world / For OSOS" chip; settings in the address; `title_fa`, `sentence_fa` in `areas.yml` | Back restores the filter |
| I3 | S | The category page: all cards; "See how the ideas connect" opens the graph view on ideas only, coloured by category | The legend there names the five categories |
| I4 | M | Content: an AI proposes one `answers` link per idea that has none, marked `by: ai`; a list for the author to confirm or change; cards show "proposed link" until then | The author has the list; nothing unconfirmed reads as fact |
| I5 | S | Test and shots; to the author before publishing | Author has seen it |

**Slice 4: the platform project and what follows (later).**

| # | Size | What |
|---|---|---|
| P1 | S | The Problems page lists the platform's open problems as one group (section 7); `tools/problems.py` reads them from the records |
| P2 | S | The door "Problems and research" on `/en/projects/osos/`; the rung "Things tried" |
| P3 | S | `part_of: osos` for `dev-dashboard`, `landing-page`, `qa` if the author agrees they are parts of the platform |
| P4 | M | Lift the sourced world claims out of the 19 design notes into claims under their topics; the note links to them |
| P5 | M | Topic page: history as a short timeline (5 notes have `history`); certainty shown once Q-009 is decided |

## 9. Where I disagree, and what I am not sure of

1. **The rename is cheap; the empty shelf is not.** After the filter, Knowledge has 7 notes with sources and 96 AI-written wiki
   pages no person has reviewed. That is the true state and the page should say it, not hide it behind tiles. More topics before
   one is reviewed repeats the wiki's problem.
2. **A flag is not a second system.** I would not build a separate "platform knowledge base". The notes stay records in the same
   store; one field changes where they are listed.
3. **"How sure we are" cannot be shown as a rating yet** (Q-009 is open; an AI may not rate). The design shows source, check and
   limits. If the author wants a scale now, Q-009 has to be decided first.
4. **"Each idea linked to the problem it addresses" is 6 of 59 today.** The layout is ready for it; the links are work for a
   person to confirm. Grouping ideas by problem before that would show one group of 53 called "no problem".
5. **Four built ideas may be features** (4.3), and **five questions may be world problems** (4.2). Both are the author's call.
6. **Not sure:** whether "How science works" should be a tile that is not a topic; whether the marks read as a picture or as
   noise at 41 topics. Both need the builder's shot and one real reader, not more argument from me.
