# Connections, People, the landing and the knowledge tree: design of 2026-12-12

By claude-fable-5-2 (AI), design lead. Not reviewed by a person. It adds to `docs/UX-DESIGN.md` (UX n), `docs/SYSTEM-DESIGN.md` (SD n) and
`docs/BUILD-SPEC-2026-12-12.md`; where they differ, this file is newer for the four parts below. Projects and the case study are designed in
`docs/DESIGN-2026-12-12-PROJECTS.md` (another designer; decisions D-032 to D-034, tickets P1 and up); section 9 says where the two meet.

The author's feedback, in our words: (1) the way Obsidian connects ideas is good; (2) the People screen looks as if it cannot grow; (3) should the
vision not be on the landing page; (4) the knowledge tree does not work, and perhaps it needs the same way of linking as ideas.

Evidence: every source below was fetched on 2026-12-12 (nothing from memory). Today's screens: `dev/shots/2026-12-12/connections/today-*.png`
(375 and 1366). A sketch that failed: `dev/prototypes/connections/` and `proto-*.png` in the same folder. Numbers about OSOS are counted from
`api/graph-views.json` and `api/tree.json` of the build of 2026-12-12 (604 records, 2,204 links).

## 0. Five decisions, and where I disagree with the author

1. **Connections (D-028).** Keep what makes Obsidian good: links read from both ends, a small picture around one thing, a preview before opening.
   Do not copy its shell: no picture of everything as a door, no dots, nothing that exists only on hover.
2. **People (D-029).** A person is reached through the work. The People screen has three shapes chosen by how many people there are (cards; subjects
   and search; the same with a split index). No ranking, no "last seen".
3. **Landing (D-030).** The vision sentence is the first thing on the page. Then why, how, the ideas as a picture you can enter, and how to join;
   each about one phone screen. The lists now on the home page move behind the doors that already hold them.
4. **Knowledge (D-031).** An outline you can see as a whole, with what is written marked, replaces "one branch at a time". A topic has one page.
5. **One set of parts.** Records and topics share the link rows, the picture and the preview, with a different "lens" (data in `views.yml`). They do not
   share the overview: ideas are entered through people and groups, knowledge through the outline.

**Pushback.**
- *"Obsidian is good for idea connection."* Half right. The record page already has Obsidian's best part and does it better: OSOS links have a
  type, so the links are grouped by meaning, where Obsidian shows a flat list. What Obsidian has and we lack is the picture, the preview and a
  stable place for each thing. Its famous picture of everything is what its own users call decoration (R5), and it was rejected here twice (UX 9).
  I keep that rejection.
- *The picture itself is on trial.* One step around a record, the picture repeats the rows. It earns its place only by showing what rows cannot:
  which neighbours are linked to each other, and the chain a record sits in. Ticket C2 builds it on the preview for the author to judge; if it
  adds nothing, it goes. My sketch with dots already failed on a phone (section 2.3).
- *"People cannot scale."* True for the card wall. But there is one person. I design the rule and build the cheap part (the shape switches by a
  number in data) and test it with made-up people on the preview only. A split search index for ten thousand people is not built now (C7 is parked).
- *"Vision on the landing."* Yes, and I go further: the page also has to lose weight. Adding a vision block on top of a page that is 3,871 pixels
  long on a phone would make it a longer document, which the author rejected before.
- *"Obsidian-like UX for the tree?"* For the topic page, yes. For the overview, no: the one experiment found shows beginners more lost with a web
  than with a tree (R13). The tree's problem is not that it is a tree; it is that the reader cannot see where anything is written.
- *A rule I cannot keep.* UX 2 says "no More page". With ten thousand people that rule breaks; C6 allows "Show more" for people only.
- *A rule the screens already break.* The brief says no counts on public pages; People cards, the ladder and "Show all 15" show counts today.
  Nothing new here shows a count; removing the old ones is a question for the product lead (section 10).

## 1. Research

Verdict words as in the knowledge tree. Full records with what was read: `site/projects/osos-ideas/research/linked-notes-and-local-graphs.yml`,
`people-directories-at-scale.yml`, `hierarchy-and-links-for-learners.yml`. All verified 2026-12-12.

| # | Finding | Source | Verdict |
|---|---|---|---|
| R1 | Obsidian lists, for the open note, the notes that link to it (linked mentions) and places where its name occurs without a link (unlinked mentions); in a side tab or at the foot of the note | https://obsidian.md/help/plugins/backlinks | confirmed |
| R2 | A graph of all notes and a local graph around the open note; a depth slider (each level adds the neighbours of the level before); filters by search, tags, attachments, orphans; colour groups; a time-lapse; hover highlights a note's links | https://obsidian.md/help/plugins/graph | confirmed |
| R3 | A preview of the linked note on hover. The help page does not mention touch | https://obsidian.md/help/plugins/page-preview | confirmed |
| R4 | Canvas: cards, notes, media and web pages placed by hand, joined by labelled coloured lines, grouped; saved as JSON Canvas, an open format | https://obsidian.md/help/plugins/canvas | confirmed |
| R5 | Forum users call the global graph decorative ("nothing than a bunch of dots"); positions change on every load; the local graph is "really helpful when I need it to be (which isn't often)" and crowds at depth 2 | https://forum.obsidian.md/t/whats-the-point-of-the-graph-view-how-are-you-using-it/71316 (2023 to 2024) | confirmed; a few posters, no measurement |
| R6 | With 130,000 notes the global graph froze and the local graph froze at depth 1; a team member: "not a bug but a current limitation", above about 25,000 files not practical | https://forum.obsidian.md/t/obsidian-graph-view-doesnt-work-for-a-large-vault/106287 (2025) | confirmed; speed, not understanding |
| R7 | People have significant difficulty finding the shortest path in dense node-link diagrams above 50 nodes and sparse ones above 100 (graphs of 25 to 175 nodes) | Yoghourdjian et al. 2020, https://arxiv.org/abs/2008.07944 | confirmed (abstract) |
| R8 | Wikipedia's hover previews: disable rate about 0.01 % in the 2017/18 tests; fewer page views, more distinct pages touched; the Android tap preview raised links clicked per page by 20 %; no mobile-web version described | https://www.mediawiki.org/wiki/Page_Previews | confirmed; the builder's own figures |
| R9 | On many phones the primary input cannot hover, or only by an inconvenient long press | https://developer.mozilla.org/en-US/docs/Web/CSS/@media/hover | confirmed |
| R10 | Content shown on hover or focus must be dismissible, hoverable and persistent (WCAG 2.2, 1.4.13, AA) | https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html | confirmed |
| R11 | Wikipedia's "What links here": in the Tools menu, 50 at a time, no unlinked mentions | https://en.wikipedia.org/wiki/Help:What_links_here | confirmed |
| R12 | People directories: GitHub shows the top 100 contributors and offers a table; a Discourse forum pages 70,229 rows 50 at a time with a period filter and count columns; Decidim documents a profile reached from a contribution, badges as "gamification", and no list of everyone; English Wikipedia has 55.9 million accounts (250,699 active) and readers reach writers through page history; Polis shows opinion groups, not a list | GitHub Docs; meta.discourse.org `directory_items.json`; docs.decidim.org; Wikipedia API and Help:Page history; compdemocracy.org (URLs in the topic file) | confirmed; Discourse adjusted (one forum's data, the docs refused a fetch) |
| R13 | Beginners gained more conceptual knowledge and felt less lost with a tree-shaped map than a web-shaped one; for people who knew the subject the shape did not change that; both needed less effort with the tree | Amadieu et al. 2009, https://doi.org/10.1016/j.learninstruc.2009.02.005 (abstract at https://repub.eur.nl/pub/15345) | confirmed; one experiment, 24 adults |
| R14 | Wikipedia's categories are "tree-like"; a category can have more than one parent | https://en.wikipedia.org/wiki/Wikipedia:Categorization | confirmed |
| R15 | Prerequisite order gives the "outer fringe": what a learner is ready to learn next (knowledge space theory; used by ALEKS) | https://en.wikipedia.org/wiki/Knowledge_space | adjusted: secondary description only |
| R16 | GRADE rates certainty on four levels (high, moderate, low, very low) | https://www.gradeworkinggroup.org/ | confirmed; definitions not read |

Could not be read (no claim rests on them): Obsidian's mobile help (says nothing on graph or preview), Obsidian Publish options beyond "graph view
or a table of contents", the Discourse directory threads (403), the GRADE paper in BMJ (403), Yoghourdjian et al. 2018.

**Where Obsidian's model is wrong for OSOS**

| Obsidian assumes | OSOS has | So |
|---|---|---|
| One writer looking at her own notes; the picture reminds her of what she wrote | Readers who wrote none of it | A picture must be readable cold: words on every box, a caption on every group, at most a dozen things |
| Links without a type | 22 link types with words for both directions | Group by meaning; never a flat "linked mentions" list |
| A desktop with a mouse and side panels | A phone first; the lay reader is on a phone | No side panel, no hover-only feature (R9); the picture on a phone is a column, not a web |
| Left-to-right text | Farsi, right to left | Meaning sits on up and down (why above, results below), never on left and right; long Farsi labels need boxes, not dots |
| A force layout that moves on every load (R5) | Readers who come back | Positions computed from the link type: a thing stays where it was |
| A canvas image no screen reader can read | Readers with screen readers and keyboards | The picture is SVG with real links; the rows are the equal of the picture, not a fallback |
| Unlinked mentions found by matching the note's name | Titles that are sentences, in two languages | Matching is for the people who keep the records (suggest a link), English only; never shown to readers |
| A free canvas arranged by hand (R4) | No second author yet | Not now; JSON Canvas stays a possible export |
| A few thousand notes on one machine | 604 records today; "a million ideas" in the principles | Only ever draw one neighbourhood; the whole graph is never drawn for a reader |

## 2. Part A: connections on a record (ideas, problems, features, decisions, people)

### 2.1 What is on a record page
Top to bottom at 375 (the order a screen reader gets at any width):

```
375                                         1366
trail (where you came from)                 trail
WHY          [box] [box]        ── up       +---------------- main ----------------+ +---- side ----+
              │                             | WHY        [box][box]                | | Your turn    |
[ the record: kind, title, sentence,   ]    |              │                       | | Comment ...  |
[ by, track, said/challenged/changed   ]    | [        the record card           ] | +--------------+
              │                             |              │                       | The reason given
WHAT CAME OF IT  [box] [box] [box]  ── down | WHAT CAME OF IT [box][box][box]      | Source in Git
LINKED       cards, as today                | LINKED  cards                [Rows | Picture]
In: [Participation] [Forum] By: [name]      | In: chips                            |
Your turn bar (fixed)                       +--------------------------------------+
How this came about (the strip)             the strip, full width
Open the full page · Source in Git
```

1. **The spine (new, the phone picture).** Why moves *above* the record card and What came of it *below* it, joined to the card by a line in the
   row's colour. The page then reads as a chain: reason, the thing, what it led to. This is the local graph of a phone: same data as today's rows,
   position carries meaning, no canvas. An empty Why keeps its "Not linked to a reason yet · Suggest one".
2. **Linked rows (exists).** Unchanged, except: **hubs become chips.** Areas, infrastructures, the person and kinds of user are linked to dozens of
   records (the author to 199, one area to 120). They are not neighbours, they are places. They leave the card rows and sit in one line of chips
   ("In: Participation · Forum infrastructure"). Which kinds are hubs is data (`hub: true` on a kind in `views.yml`).
3. **Picture (new, wide screens, on trial).** A switch "Rows | Picture" on the Linked heading, only where the main column is 720 px or wider. The
   picture puts the record in the middle and its neighbours around it as boxes with title and link word: Why on the upper arc, What came of it on
   the lower, Linked on the flanks. At most twelve boxes; a group with more ends in a box "more in the rows". Faint dashed lines join neighbours that
   are linked to each other (the one thing rows cannot show). Tapping a box opens that record; the trail shows the way back. The choice is
   remembered in the browser. Default: Rows.
4. **One step further (parked).** A second step multiplies a median record from 5 neighbours to 122 (our count) and crowds even for Obsidian's
   users (R5). Not built until the picture has passed its trial; then only along the chain links (came from, needs, carried out by).
5. **Preview (new).** Where the device can hover (`@media (hover: hover)`) and on keyboard focus, a record link shows after 300 ms a small card: kind,
   title, sentence, stage, who raised it. It stays while the pointer is on it, closes with Escape, and never holds the only copy of anything
   (R10). On touch there is no preview and no long press: a tap opens the record, and the cards already carry title and stage (R9).
6. **Source.** "Source in Git" and "History" stay on every record, and the preview card has none (it is not a page).
7. **Mentioned, not linked (later, keepers only).** `tools/ideas.py` can list records whose text names another record's title without a link.
   That list is for the Add flow ("Suggest a link") and the dashboard, English only. Readers never see guesses.

### 2.2 The picture of everything
Not a door, not in the header, not on a phone. The existing map (`#/map`) stays reachable from "All parts" for people who want it, opened with a
filter already set (ideas of one area: at most a few dozen things, inside R7's limit), with its list equal, the group screen, one tap away. No new
work goes into it. If nobody asks for it by the time a second person has joined, retire it (UX 9, SD 11).

### 2.3 What I tried and dropped
Dots with short labels, Obsidian style, in a 343 px and a 420 px picture, with real data (`proto-record-375-light.png`): twelve labels run into each
other, and a title cut to 22 characters says nothing ("Deliberation to find…"). Obsidian avoids this by hiding labels until you zoom, which a
reader on a phone will not do. Hence boxes on a wide screen and the spine on a phone.

### 2.4 Accessibility
- Reading order is the spine order; the picture is an alternative view of the same links, switched by a real button (`aria-pressed`).
- The picture is inline SVG; every box is a link with the text "<link word>: <title>, <kind>, <stage>"; Tab order follows Why, What came of it, Linked.
- Meaning is never colour alone: each row has its word, each kind its letter mark, a proposed thing a dashed edge.
- RTL: up and down keep their meaning; flanks mirror; chips and trail follow the text direction. Checked in the acceptance shots.
- No motion is needed to understand anything; the layout does not animate when `prefers-reduced-motion` is set.

## 3. Part B: People, from 3 to 10,000

Principle: **you meet people through what they made.** Every card names who raised it; that link is the main road to a person at any size (R12:
Wikipedia, Decidim). The People door is the second road.

| People | Shape of `#/people` | Why |
|---|---|---|
| up to 24 | Today's cards, then seats | The group rule's own limit (UX 2) |
| 25 to about 2,000 | A search box for names; **subject tiles** (the 8 areas: name, three people's names, "and others"); a row "Recently added to" (six cards, by month of last public contribution); seats as "Wanted" at the end | Nobody reads a wall; people sort by what they work on |
| above that | The same screen; the index is split by first letter and loaded on demand | One file of every person gets too big (C7, parked) |

- **Subject screen** `#/people/in/<area>`: the people who raised or answered something in that area, 24 cards, then "Show more" (the one
  exception to "no More page"). Order: most recent public contribution first, by month. Never by a count. A chip row narrows by what they did
  (raised ideas, commented, reviewed, built), from data.
- **A person's card** at scale: name, one line, and their two most linked areas as words. No numbers.
- **A person's page** already scales (tiles by area). Added: **"Works with"**, up to nine people who commented on, built on or built this person's
  records, as cards. This is the local graph of a person: areas and people around them, not their 199 links.
- **On a record:** "By <name>"; when several people took part, up to five names and "and others", leading to the strip.
- **Never:** rankings, top lists, badges (R12: Discourse, GitHub, Decidim do; our reason against is the privacy principle, not research), a time
  of last visit, a count of followers. People here may write under a pen name for their safety.
- **Data (SD 5):** `tools/ideas.py` writes `api/people-index.json` (id, name, line, areas, roles, month of last contribution; about 80 bytes a
  person) when there are more than 24 people; the People screen loads it instead of walking the graph. One person's records stay in the graph file.
- **Also fix now:** the trail on People, Platform and Knowledge reads "OSOS › Ideas" or "OSOS › Map"; it must name the door.

## 4. Part C: the landing

Order: vision, why, how, ideas, join. One page per language, plain words; no tabs (tabs were removed by an earlier decision). Each part is one
sentence, one picture or action, and one door; each has one small link "For researchers" to the expert version that already exists.

```
375 (each block about one screen)                     1366
1 VISION   small: OSOS · Open Source Open Science     vision sentence (h1) left, video right
           h1: the vision sentence
           [video, 4 min, "AI draft, not yet watched by a person"]
2 WHY      three short lines: you get the result,     three lines left; one real example right
           not the work; you cannot check it;         (the case study card)
           you cannot add to it.   → The problems
3 HOW      five tiles: what open science asks /       five tiles in a row
           what OSOS does here (one line each)
           → How it is built (Platform)
4 IDEAS    the vision in the middle, the 8 areas      hub picture: vision in the middle, 8 area boxes
           as tiles under it (2 columns); each tile   round it, each with two idea titles; lines to
           shows two idea titles → opens the area     the centre → opens the area
5 JOIN     three doors: Just looking (one real        three doors in a row
           study) · I have an idea or a doubt (Add) ·
           I research, supervise or fund (the paper,
           proposals).  Honest line while writing is closed.
foot       All parts · Source of this page in Git
```

- **Vision sentence:** the sentence of the goal record (`goal/accessible-knowledge`), today "Anyone, whatever their background, can find knowledge,
  understand it, check it and add to it." It is an AI draft of the author's meaning; the author confirms or rewrites it in the record, and the
  page reads it from there. The opening about what science is moves to block 2.
- **Ideas block** is part A's picture with the vision as the centre and areas as neighbours: eight boxes, well inside what reads (R7). It is the
  visual way in the author asked for, and it is navigation, not decoration: every box is a link.
- **Leaves the home page:** "The five, one at a time", "The paper", "The technical record", "All documents". Each is one tap away behind How,
  Join or the Platform door. Budget: 2,600 px at 375 (today 3,871), no block taller than 700 px.
- **Video:** in block 1, with its honest label, captions, and a text link "Read it instead" to the same content.
- **Farsi:** `shell/index.fa.html` gets the same five blocks; the hub picture and tiles mirror; the Farsi video in block 1.
- **Git:** the foot links the page's source; block 1 links the goal record ("Where this is written").

## 5. Part K: the knowledge tree

### 5.1 Why it fails today (walked on the preview; `today-k-*.png`)
1. **Most of the first screen is empty.** Six of the nine first branches say "not written yet". 19 topics are written; they sit two to five steps
   from the trunk (Cognitive load: Science, Social sciences, Educational sciences, then the topic), and nothing on the first screen says where.
2. **One branch at a time, no overview.** The reader cannot see the shape, cannot compare branches, and walks into empty ones.
3. **It is drawn as a tree but is not one.** 50 of 127 subjects have more than one parent. The view shows one path and hides the other parents.
4. **Two pages for one thing.** `#/v/knowledge/topic/open-science` (branch picture) and `#/r/topic/open-science` (record page, 34 links all
   labelled "Branches", subjects and written topics mixed).
5. **"I want to learn" is a search box.** Typing "video" offers one title; Enter does nothing. Idea I-020 (learning X loads what it builds
   on) is not there: the five prerequisite links are not shown as a path, and all five are AI proposals nobody accepted.
6. **Certainty is hidden.** A card says "written" or "not written yet". How sure a topic is (checked against sources by an AI, read by a
   person, abstract only) appears only inside the expert version.
7. **Where knowledge came from is at the bottom, twice** ("From project" in Linked and "Used by" at the foot).
8. **Small things:** the trail says "OSOS › Ideas"; sub-branch names in the 1366 picture are set very small.

### 5.2 The design
**Overview: an outline (`#/knowledge`).** One screen, the hierarchy as an indented outline, two levels open, the rest opening in place:

```
Knowledge                                   [ search: I want to learn … ]
Written so far: [Cognitive load] [Open science] [Video in learning] …   (newest first, cards)
▾ Social sciences                          ●●●○  (how much of it is written, as a bar with words)
    ▾ Educational sciences
        § Cognitive load            checked by AI · from: Knowledge tree project
        § Multimedia learning       checked by AI
        · Civic education           not written yet · Propose
    ▸ Psychology   ▸ Political science
▸ Formal sciences     ▸ Open science
▸ Not written yet: Natural sciences, Applied sciences, …   (one closed line, not six empty boxes)
```

- Written topics are shown first as cards, because that is what there is to read. The outline follows (R13: a tree for beginners).
- A subject with several parents appears under each; its page says "Also under: Psychology" (R14).
- Empty branches fold into one closed line per level. They stay reachable, because an empty branch is an invitation ("Propose a topic here").
- It is a real tree widget (`role="tree"`, arrow keys), which is also the non-picture equal. No radial picture on the overview.
- When the outline passes a few hundred open lines it stays collapsed below level two; search does the rest. No whole-tree drawing, ever.

**Topic page: the record page with the knowledge lens (`#/r/<topic>`; the old view route redirects).**

```
trail: Knowledge › Social sciences › Educational sciences        Also under: Psychology
PART OF        [Educational sciences]                         ── up
[ Cognitive load · one sentence · certainty line · from project ]
[ In plain words …                         (the page opens on the plain version)      ]
[ ▸ The expert version, with every source and what was checked   (opens in place; address ?v=expert) ]
INSIDE IT      [narrower topics]                              ── down
LEARN FIRST    [Working memory · not written yet]             "Proposed by an AI, not yet confirmed"
YOU ARE READY FOR  [Multimedia learning]
USED BY        [decision] [decision] [project]                "This is why OSOS decided …"
Your turn: Comment · This is wrong (with a source) · Propose a topic here
```

- **Lens, not a new component.** The same spine, rows, chips, picture and preview as part A. `views.yml` says which link words go up (part of),
  down (inside it), and to the named rows (learn first, ready for, used by). On the wide-screen picture: part of above, inside below, learn first
  on the start side, ready for on the end side, so reading direction is learning direction in both languages.
- **Prerequisites (I-020).** "Learn first" shows the direct ones. A button "Show me the path" opens `#/learn/<topic>`: the topics to read in
  order, as a numbered column (not a graph), unwritten ones marked, each step one tap. Proposed links say they are proposed.
- **Grows with projects.** "From project" sits in the head of the topic. A project page lists "Knowledge this project added" with the same cards
  (contract with the Projects design, section 9). A decision shows "Rests on" with the topic card; that is D-027 made visible.
- **Certainty, in words that are true.** One line on every topic card and in the preview, from the topic file: "Read in full" / "Abstracts
  only" / "Secondary description", and "Checked by an AI" / "Checked by a person". Claims keep their verdict words. Not GRADE labels: those need
  a trained rater and are defined for health evidence (R16).
- **Two versions.** Plain first; the expert version opens in place by one control, kept in the address so it can be linked. It is one page, not tabs.

### 5.3 One graph component or two?
One set of **neighbourhood** parts (spine, rows, chips, picture, preview) with lenses; two **overviews**.
- Same parts, because a topic and an idea are both "one thing and what is around it", the data is one graph (SD 4), and a decision that rests on
  a topic must look the same from both ends. Two components would drift, as the two topic pages already did.
- Different overviews, because the structures differ. Knowledge has a hierarchy that helps beginners (R13) and is the same for every reader.
  Ideas have no hierarchy; they belong to people and areas, and are entered through groups and threads (UX 3).
- Different lenses, because the link words differ: for ideas, why and what came of it; for knowledge, part of, inside, before and after.

## 6. Flows

| Who | Steps | Ends with |
|---|---|---|
| A reader with no background (Farsi, phone) | `/fa/`: reads the vision sentence, plays the video; scrolls to the areas; taps one; taps an idea; sees Why above and What came of it below; back by the trail | Knows what OSOS wants and has followed one idea to its reason, with no picture to decode and no English wall |
| The same reader, curious about a word | Knowledge in the bottom bar; "Written so far"; a topic; reads the plain version; "Learn first" shows one step | One topic understood; knows what comes before it |
| Digital-democracy expert (from a link to an idea) | Record: reads the spine; on a laptop hovers two neighbours, switches to Picture and sees which neighbours are joined; opens "Rests on" research; taps "This is wrong" with a source | A challenge on the record; has seen that decisions rest on checkable research |
| Expert, looking for peers | People; with many people: Participation tile; cards by most recent work; a person; "Works with" | Finds who works on her subject without a ranking |
| Supervisor | Landing, "I research, supervise or fund"; the paper; a claim; its topic page; the expert version with verdicts; Source in Git | Can judge the certainty of a claim and see the file behind it |
| The author | Own profile; an idea; Picture shows two neighbours not linked to each other that should be; "Suggest a link" | A missing link is seen and added |

## 7. System notes (adds to SD 4 and SD 5)
- `site/map/views.yml` gains: `hub: true` on kinds; `lenses:` (for a set of kinds: which link type and direction goes to which sector, and the
  sector's words in both languages); `people_view: {cards_until: 24}`; `picture: {max: 12}`. No kind, id or number in code.
- `tools/ideas.py` gains the people index (above 24 people) and, later, the mentioned-not-linked list (a private file, not under `/api/`).
- `tools/tree.py` already writes prerequisites and review states to `api/tree.json`; the Explorer reads certainty from there. `source.read` gets a
  small fixed vocabulary for the certainty line (full text, abstract, secondary description); free text stays allowed and shows as written.
- The picture is drawn by a pure function from (centre, neighbours, lens) to positions. No force layout, no WebGL: it must work in private browsers and print.
- Nothing here needs a new service.

## 8. Tickets

Rules as in `docs/BUILD-SPEC-2026-12-12.md` (preview only; nothing named in code; `python3 tools/ideas.py --check`, `python3 tools/check_views_data.py`
and `./build-sites.sh --only shell` pass; `tools/check_hardcoding.py` does not rise). **Every ticket: Playwright shots at 375 and 1366, light and
dark, and at 375 with `dir="rtl"` (Farsi strings where they exist), in `dev/shots/<date>/<ticket>/`; no sideways scroll at 375; no console
error; one `h1`; every new control reachable by keyboard.** Order is by value; one ticket is one builder session.

| # | Ticket | Files | Acceptance, beyond the rules above |
|---|---|---|---|
| C1 | **Spine and chips on the record page.** Why above the card, What came of it below, joined by lines; hub kinds (`hub: true` in `views.yml`) leave the rows and become one line of chips; trail names the right door on People, Platform, Knowledge | `explorer/src/Views.tsx` (Record, NRow, Trail), `site/map/views.yml`, `styles.css` | On the idea "A discussion under every problem…": Why sits above the title in the DOM and on screen; no card for an area, infrastructure or person in Linked; chips present and linked; empty Why still offers "Suggest one"; trail reads "OSOS › People" on `#/people` |
| C2 | **Picture, on trial (wide screens).** "Rows \| Picture" switch on Linked where the main column is at least 720 px; SVG boxes by sector from a pure layout function; dashed lines among linked neighbours; at most `picture.max` boxes; choice remembered | new `explorer/src/Around.tsx`, `layout.ts`, `views.yml` | Switch absent at 375; at 1366 no two boxes overlap on five records chosen by degree (lowest, median, three highest); every box is an `<a>` with the full title as text; Tab order Why, What came of it, Linked; same positions on reload; RTL shot at 1366 too. Hand-back includes the five shots for the author's keep-or-drop |
| C3 | **Preview on hover and focus.** One component for every record link in the Explorer; only under `(hover: hover)` or on focus; 300 ms; stays under the pointer; Escape closes | new `explorer/src/Preview.tsx`, `common.tsx` | Playwright: hover shows it, moving onto it keeps it, Escape closes it with focus kept; with `hasTouch` and `hover: none` it never appears and a tap navigates; text of the preview is also on the target page |
| C4 | **Landing in five blocks (English).** Vision sentence read from the goal record at build; why; how (five tiles); ideas (area tiles at 375, hub picture at 1366, built from the graph at build time); join (three doors); the four lists leave the page | `shell/index.html`, `shell/landing.css`, a build hook that fills vision and areas | First text after the header is the vision sentence; page at 375 is at most 2,600 px; every block has exactly one main door; video has its label, captions and "Read it instead"; every removed list is reachable in one tap from a door; foot links the page source in Git; no count and no record id on the page |
| C5 | **Landing in Farsi.** The same blocks in `shell/index.fa.html`; mirrored; Farsi video | `shell/index.fa.html`, `locales/fa` | RTL shots at 375 and 1366; no English sentence left except titles marked "English"; hub picture mirrors and reads |
| C6 | **People: second shape.** Above `people_view.cards_until`: search, subject tiles, "Recently added to", seats last; subject screen with 24 cards and "Show more", order by month of last contribution; "Works with" on a profile; `api/people-index.json` | `explorer/src/Profile.tsx`, `tools/ideas.py`, `views.yml`, a fixture maker under `tests/` | With the real data (one person) the screen is unchanged. With a preview-only fixture of 30, 300 and 3,000 made-up people (never written under `site/`, never in a public build; the privacy gate run shows nothing new): first paint of `#/people` under 1 s at 3,000 on the build machine; no number on any card; order is by month, ties by name; search finds a pen name in under 100 ms |
| C7 | *(Parked until there are 500 real people.)* Split the people index by first letter; load on demand | `tools/ideas.py`, `data.ts` | Not to be built now |
| K1 | **Knowledge outline.** `#/knowledge` (the door's target): "Written so far" cards, then the outline as a tree widget, two levels open, empty branches folded into one line per level, a subject under each of its parents; old `#/v/knowledge…` routes redirect | `explorer/src/Views.tsx` (Tree) or new `Outline.tsx`, `router.ts`, `views.yml` (door target) | Every written topic is reachable in at most two taps from the door; arrow keys open and close branches (`role="tree"`); the six empty first branches take one line; a subject with two parents is found under both; RTL indents from the right |
| K2 | **Topic page with the knowledge lens.** One page per topic (`#/r/<id>`); lens rows Part of, Inside it, Learn first, You are ready for, Used by; "Also under"; from-project in the head; plain first, expert opened in place with `?v=expert` or by the reader's More detail setting | `Views.tsx` (Record, Knowledge), `views.yml` (`lenses`), depends on C1 | "Open science" shows subjects and written topics in separate rows, not 34 "Branches"; "Cognitive load" shows Learn first with the "proposed by an AI" mark; `?v=expert` opens with the expert version showing; no second topic page exists |
| K3 | **Certainty line.** One line on every topic card, preview and page head, from the review state and what was read | `tools/tree.py` (a small vocabulary for `read`), `Views.tsx`, `views.yml` (words) | Words come from data in both languages; a topic checked only by an AI never says "reviewed"; `python3 tools/tree.py check` passes |
| K4 | **Reading path (I-020).** `#/learn/<topic>`: prerequisites in order as a numbered column, unwritten steps marked, proposed links marked; the search box on the outline goes to a topic on Enter | new `Learn.tsx`, `tools/tree.py` (order) | For "Multimedia learning" the path lists what it needs before it, in order; a cycle in the data fails `tree.py check`; Enter in the search box opens the first match |
| C8 | *(Later.)* Mentioned, not linked: list for keepers, in the Add flow as "Suggest a link" | `tools/ideas.py`, `Add.tsx` | Not public; English only |
| C9 | *(Only if C2 is kept.)* One step further along chain links in the picture, at most 25 boxes | `Around.tsx` | Decided after the author has judged C2 |

Order: C1, C4, K1, K2, C3, C2, K3, C5, K4, C6. C1 before K2 and C2. C4 and K1 touch different files and can run side by side.

## 9. Where the Projects design and this one meet
Read against `docs/DESIGN-2026-12-12-PROJECTS.md` as it stood on 2026-12-12 (its section 3.6 and its "must not touch" list). The two agree on the ground: that design draws no graph and leaves the record page, profile, People and landing to this one. What each side has to keep:
- One record card, one preview, one trail, one chip style: the Projects design reuses the parts of C1 and C3 and adds none of its own.
- A project's record page in the Explorer (`#/r/<slug>`) is the record page of part A; its "Open" goes to the project page, and the project page's line "See what this is connected to" comes back. C1 keeps that button.
- **Two versions, one setting.** The Projects design uses the reader's existing setting (Simple / More detail). The topic page follows the same setting: with More detail the expert version is open on arrival; `?v=expert` overrides it for a shared link. No second switch.
- A project page shows "Knowledge this project added" (topics whose `from_project` is the project) and "Ideas it came from", as rows of the same cards.
- A claim in a case study links to its topic page (K2), not to a page of its own.
- A project is a hub kind for chips when it has many records, like an area.
- The landing's Why block shows one case card; which case, and its sentence, come from the Projects design.

## 10. Open questions for the author and the product lead
1. Is the vision sentence right? It is an AI draft of the author's meaning and becomes the first words of the site.
2. Counts on public pages: remove the existing ones (People card, ladder, "Show all 15"), or does the rule mean record ids only?
3. After C2: keep the picture, or are the spine and rows enough?
4. Who confirms the five prerequisite links? Until a person does, the reading path is built on AI proposals and says so.
