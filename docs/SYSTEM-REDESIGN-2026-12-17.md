# The whole system, redesigned around the new vision

By claude-fable-5-2 (AI), UX and system designer, 2026-12-17. **AI draft, not reviewed by a person.**
This file builds nothing. Two things were built beside it: a preview of a landing page at an address nothing links to
(section 6), and, after the author asked for it, the vision page made the best of its two versions (section 7), in the
source the next publish puts live.

The author (2026-12-17): "The draft kinda looks [like a] better landing page. I like the new vision draft. Although the whole
system and subsystems need redesign." And later the same day: "Some parts of the previous vision were good though. So make the
vision and landing page the best."

**What I looked at.** The live site, 37 addresses, each at 375 and 1366 wide, with Playwright (docker `osos-pw`): landing,
vision, the vision draft, Education, the Basics, People, Problems and one problem, Knowledge, Wiki, Ideas, one profile, the
platform page, Add, Status, Projects, the Woman Life Freedom project and its case, the editor's door, Git, Costs, Provenance,
Videos, Decisions, Roadmap, Take part, Versions, the old About page; English, and Farsi for the landing, Education, People,
Problems, Projects and Ideas. I read `docs/PAGE-MAP.md`, `CLAUDE.md`, `docs/CONCEPTS.md`, `docs/DESIGN-2026-12-16-PLATFORMS.md`,
`site/map/views.yml`, `site/map/areas.yml`, `site/landing.yml` and both vision files.
**Not done.** I did not log in to the editor (the invited side was walked twice this week, see
`docs/REVIEW-2026-12-17-REVIEWER-JOURNEY-2.md`). I judged Farsi for layout and for what is missing, not for wording. No
person outside the project has tested anything proposed here.

---

## 1. What the system is

The vision in one line: **science that everyone can learn, check and carry further**, because **an idea should outlive the
person who brought it**.

So the system is one thing: **a public record of ideas, each kept with its evidence, its doubts and its history, and four
things people do with that record.**

| A person wants to | What the system gives them | In the record this is |
|---|---|---|
| **Learn** | Any topic from where they are: plain first, deeper on request, in their language | A topic, explained, with the people who brought its ideas |
| **Check** | What a claim rests on: the study, its data, who wrote it, who reviewed it, every version | A study and its findings, each with sources |
| **Carry further** | An idea with what is still open, so they can doubt it or continue it | An idea, with who brought it, who doubted it, who carried it on |
| **Work together** | A shared problem, what is known about it, what could be done, what was decided | A problem, with facts, views, proposals and a result |

The fifth thing is not a place. It is **time**. Every item in the record has the same life, and every page should show where
in that life the item is:

```
 brought  ──►  has evidence  ──►  doubted  ──►  carried on  ──►  (accepted for now, or set aside with the reason)
 by whom       which study        by whom,       by whom,           nothing is deleted
 and when      or source          and why        and how
```

Today the site has every part of this, but as separate tools built one after another. The redesign is not new features. It is
putting what exists into the shape of the vision.

---

## 2. Honest audit of what is live today

### 2.1 Too many doors, named by how the site is built

- The top bar has **8 doors** (Education, Knowledge, Ideas, Problems, Projects, Writing, Git, People), plus Add, search,
  language, Versions and theme: 13 controls. Below every page a list of **17 more parts**. A newcomer has 30 choices before
  reading a sentence. I designed the eight-door bar on 2026-12-16 at the author's request that every platform be one click
  away. Walking it as a stranger, it is a list of our tools, not of what a person came to do.
- Three of the nine main doors end at a wall: **Writing** (invite only), **Add** ("Sending opens soon"), **Git** (another
  product with its own look and language; on the phone in the test browser it opened with a red error box from Forgejo).
- On the phone the eight doors are a row that scrolls sideways; four are off screen.

### 2.2 The same thing in several places

| What a person looks for | Where it lives today | Problem |
|---|---|---|
| What is known about a topic | **Education** (courses), **Basics** (4 pages), **Wiki** (96 topics), **Knowledge** (outline and graph in the Explorer), **Videos**, **People of science** | Six places. The line between Education and Knowledge ("lessons in order" against "what is known, with sources") is ours. A reader has one need: understand this |
| What OSOS is | **Landing**, **Vision**, the **project home** of OSOS, the **Platform** page in the Explorer, the old **About** page, **Roadmap**, **Status** | Seven explanations, in four different looks |
| One study (Woman Life Freedom) | Its **project home** (20,000 px long on a phone, 12 sections), its **case** page (7 parts), the **paper**, two **problem** pages, a **videos** series | Each is good. Nothing says which one to open first, and the list page "Cases" holds one item |
| An idea | **Ideas** (Explorer), the page "**Ideas, questions and decisions**", the roadmap, "Ideas for it" on a problem, "Ideas for this" on the landing | The idea has no single page that tells its life |
| People | **/en/people/** (54 people of science, then people on the platform) and profiles inside the **Explorer** | Two looks, two addresses. The only person on the platform appears under a pen name while the landing says "one researcher" |
| What is open or unsolved | **Problems**, "Problems and questions" in the footer, questions on the Decisions page, "To correct or prove" on a project, Status | A doubt has no one home |

### 2.3 Words a layperson would not understand

Seen on public pages: **Explorer, Navigator, Outline, Notes / Graph view, Platform, rung, Git, provenance, steward,
Dashboard, Status of the data, case, proposal, record, For programs (MCP)**, and "Idea / Objectives / Implementation" as
headings on Education pages. Record numbers (the letter-and-number ids) still show on Decisions, Roadmap, Costs, Provenance,
Status and a profile.

### 2.4 Dead ends and thin places

- **Add** is the brightest button on every page and leads to a form that cannot send.
- **Costs** opens on a phone with "not measured yet" seven times before any number; the page is 37,000 px long with 680 links.
- **Cases** is a page with one link.
- The **Explorer** pages (Knowledge, Ideas, profiles, Platform) have no language button, a second toolbar of their own
  (back, forward, "Find a note", Notes, Graph view) and three tabs under it. On a phone that is four rows of controls above
  the first word of content.
- On the Platform page the bar lights **Projects**, and the trail says "OSOS › Map".
- **Farsi**: the landing, Education, People, Problems and Projects are there. Ideas and Knowledge show Farsi labels over
  English records. Git is English.

### 2.5 Three visual languages

1. **Drawn pages** (landing, vision, Education, Problems, People, Projects, case): blue accent, cards, each with its own
   headline size. The landing's headline is 30 px; the vision draft's is 50 px.
2. **Reader pages** (Basics, Wiki, Decisions, Costs, Roadmap): a breadcrumb, "Source in Git", "Testing: written with AI".
3. **The Explorer** (Knowledge, Ideas, profiles, Platform): teal accent, panes, graph. Projects use teal buttons too.

Git is a fourth (orange). The honest line about AI is written four ways: "AI draft (model), not reviewed by a person" at the
top of Problems; "Testing: written with AI, not yet reviewed by a person" on reader pages; a strip at the bottom of drawn
pages; a chip "AI summaries: not checked by the author" on a project. Colour means three things: five idea categories in
Ideas, four parts of the vision on the vision page, kinds of record in Knowledge.

### 2.6 What is good and must survive

The case page (one study in seven short parts). The problem page (facts with sources, views, proposals). The honest "today"
lines. The people of science in order of time. The Education entry by question, subject or level. Every record tied to a
person. Everything free to read with no account. None of this is thrown away below; it is moved.

---

## 3. Proposed structure

### 3.1 Four places and a quiet fifth

```
                                   OSOS
              Science that everyone can learn, check and carry further
   ┌──────────────┬──────────────────┬──────────────────┬──────────────────┐
   │    LEARN     │     RESEARCH     │      IDEAS       │     PROBLEMS     │
   │    learn     │      check       │  carry further   │  work together   │
   ├──────────────┼──────────────────┼──────────────────┼──────────────────┤
   │ topics       │ studies          │ ideas            │ problems         │
   │ courses      │ findings, data   │ doubts           │ what is known    │
   │ videos       │ the paper and    │ who brought,     │ views, proposals │
   │ people of    │ its reviews      │ doubted, carried │ decision, result │
   │ science      │ every version    │ on               │                  │
   └──────┬───────┴────────┬─────────┴────────┬─────────┴────────┬─────────┘
          │                │                  │                  │
          └────────────────┴───── one record ─┴──────────────────┘
             every item: who brought it · what it rests on · who doubts it · who carried it on

   ABOUT (quiet, at the end of the bar and in the footer)
   the vision · who is here · how OSOS is built · costs · who made what · every decision · code and history · versions
```

| Place | It is for | Its unit (one page each) | What merges into it |
|---|---|---|---|
| **Learn** | Understanding anything, from where you are | A **topic**: plain text, deeper text, video, sources, the people who brought its ideas, what is still open | Education, Basics, Wiki, Videos, the Knowledge outline, People of science |
| **Research** | Seeing the work behind a claim, and doing that work | A **study**: the question, the answer so far, the evidence, the doubts, the paper, the cost | Projects, Cases, the paper pages, the editor's door (as "Write and review", for the invited), the data pages |
| **Ideas** | Bringing an idea, doubting one, carrying one on | An **idea** with its life | Ideas, Add, the idea lists on other pages, the map (graph) as a view |
| **Problems** | Working on what is wrong in the world | A **problem**: what is known, views, proposals, decision, result | Problems, "Problems and questions", the proposals |
| **About** | Trusting the place: why it exists, who runs it, what it costs, how it is built | One page with the open record under it | Vision, the platform's project home, the Platform page, old About, Roadmap, Status, Decisions, Costs, Provenance, Versions, Take part, Git, Dashboard, For programs |

**People** are not a place. A person is the thread through all four: a name stands beside everything a person brought,
doubted or carried on, and the name opens their page. People of science are met in Learn, in order of time. People on the
platform are listed under About ("Who is here"). I know the author made People a door on 2026-12-16; question 2 in section 5.

### 3.2 How a person moves: one idea's life

```
 PROBLEMS                IDEAS                   RESEARCH                 LEARN
 "I can't tell what  ─►  an idea is brought  ─►  a study tests it     ─►  what was found is
  is true online"        for it, with who        and writes down          explained plainly,
                         and why                 what it found            with its sources
        ▲                     │   ▲                   │                        │
        │                     ▼   │                   ▼                        │
        │                 someone doubts it  ◄──  "it does not show            │
        │                 (kept beside it)         who ran the groups"         │
        │                     │                                                │
        │                     ▼                                                │
        │                 someone carries it on (a new study, a new version) ──┘
        └──────────── a learner sees what is still open and raises it ◄────────┘
```

On every page of every place, the same small strip says where the item is in its life, in the same four words:
**Brought · Evidence · Doubted · Carried on**. Each word is a link: to the person, to the study, to the doubt, to the next
step. An empty step is shown as empty ("nobody has doubted this yet"), because an empty step is an invitation.

The same four links connect the places, so nobody needs the bar to move: a topic in Learn links to the studies it rests on
(Research) and to what is still open (Ideas, Problems); a study links to the problem it answers and the ideas it tests; an
idea links to the problem it is for and the study that tested it; a problem links to all three.

### 3.3 Renamed

| Today | Proposed | Why |
|---|---|---|
| Education | **Learn** | The vision's word, and a verb |
| Knowledge, Wiki, Basics | **Topics** (inside Learn) | One list of what can be learned |
| Projects, Cases | **Research**; one item is a **study** | "Project" is our word; "case" means nothing to a newcomer |
| Writing | **Write and review** (a button on a study) | It is an action on a paper, not a place |
| Git | **Code and history** (under About, and "History" on each page) | A tool's name |
| Platform | **How OSOS is built** (under About) | |
| Explorer: Outline, Navigator, Notes, Graph view | **List** and **Map**, two views of the same place | |
| Provenance | **Who made what** | |
| Finances | **Costs** | Already the footer's word |
| Steward | **Maintainer** | |
| + Add | **Bring an idea**, **Doubt this**, **Carry this on**, **Raise a problem**: each where it applies | The action is named by what it does to the record |

### 3.4 Retired (addresses keep answering and send people to the new home)

- The old About page (`/en/about-osos/`), the Cases list, and Roadmap and Status as separate pages (one "What is being worked
  on" under About).
- The Explorer as a second site with its own toolbar. Its graph stays, as the Map view.
- The 17-part list under every page: replaced by the five places with their parts.
- The Add button in the bar, until a reader can really send something.
- Record numbers on public pages.

### 3.5 One visual language

The vision draft's, because the author chose it: a small label above, one large bold headline, a short lead; one colour and
one number for each of the four parts of the vision (blue Learn, green Check, amber Carry further, purple Work together),
used the same way everywhere; the line with a dot per step for anything that happens in time; the quiet box for "today"; one
sentence about AI, in one place, in one wording. The five idea categories keep their names but give up their colours to the
four parts, so that colour means one thing.

---

## 4. The order to rebuild in

Slices a builder can take, smallest valuable first. Each one leaves the site working, and each is shown to the author as a
preview before it goes live. Sizes: **S** up to half a day, **M** one to two days, **L** more.

| # | Slice | What changes for a visitor | Size |
|---|---|---|---|
| 1 | **Landing and vision as one system** | The landing draft of section 6 replaces the landing if the author accepts it; the vision page is the best of both (section 7) | S (built as previews today) |
| 2 | **The bar: four places and About** | Eight doors become Learn, Research, Ideas, Problems, About. Only words and targets change (`doors:` in `site/map/views.yml`); no page moves yet. The footer list is grouped under the same five. Add leaves the bar | S |
| 3 | **One look** | One shared style for headline, label, lead, the "today" box and the AI line on all drawn pages; the Explorer takes the same accent; the AI line is said one way | M |
| 4 | **The life strip** | Every idea page shows Brought · Evidence · Doubted · Carried on from links the record already has. Then problems and findings | M |
| 5 | **Learn, merged** | Learn's first page offers topics, courses and videos together. Knowledge's outline becomes "All topics". A topic page shows its plain text, its deeper text, its people and what is open. People of science are reached from Learn | L |
| 6 | **Research, merged** | One page per study: the short story on top (today's case), then evidence, doubts, the paper, costs as parts of the same page. "Write and review" is a button there | L |
| 7 | **About, merged** | One About page with the open record under it. Costs starts with a summary. Roadmap and Status become one | M |
| 8 | **Map as a view** | The Explorer's second toolbar goes; List and Map are two views inside Ideas and Learn; Farsi switch everywhere | M |
| 9 | **Taking part opens** | "Doubt this", "Carry this on", "Bring an idea", "Raise a problem" appear where they apply, when sending is open | L, and needs the author's decision on moderation |

Slices 2, 3 and 4 give most of the feeling of one system for the least work. Slices 5 to 7 are the real merges and should each
get their own design note first.

---

## 5. Open questions for the author

1. **Names of the four places.** Learn, Research, Ideas, Problems (things you go to), or the vision's own words Learn, Check,
   Carry further, Work together (things you do)? I propose the first in the bar and the second as the line under each.
2. **People.** A door, as you asked on 2026-12-16, or the thread through everything plus a list under About? I propose the
   second, because the vision is about ideas outliving people, and a person is found through what they brought.
3. **Knowledge inside Learn.** Yesterday's line kept them apart. I now think a reader has one need. Do you agree to one
   place with two ways in (a course in order, or a topic looked up)?
4. **"Research" for Projects.** And is OSOS itself listed among the studies, or only under About?
5. **Writing and Git leave the bar.** They stay one click from every study and from About. Agreed?
6. **The Add button.** Remove it until a reader can send, or keep it as a promise?
7. **The picture of the five schools of open science.** If the landing draft becomes the landing, the picture with its
   drawings needs a home. I propose a topic in Learn ("What is open science?"), linked from the vision page.
8. **"Idea, Objectives, Implementation" on every Education page.** Keep it on the page, or behind one link "About this place"?
9. **The example on the landing draft.** It follows the Iran question through its life. You said before that the landing
   video must explain the ideas, not our projects. Is a real example right on the first page, or should it be one from
   history (Wegener)?
10. **Your name.** The first study's author appears under a pen name while the landing says "one researcher". Do you want
    to be named on About?
11. **The four steps.** Are Brought, Evidence, Doubted, Carried on the right words, and what do we call the end ("accepted
    for now", "set aside")?

---

## 6. The preview of the landing

**Update 2026-12-17 (later): the author approved this draft as the landing. It is now /en/ and /fa/ (words `site/landing.yml` `home`, builder `tools/landing_home.py`, styles `shell/landing-home.css`); /en/landing-draft/ redirects to /en/. The text below describes the draft as it was.**

**Address:** `/en/landing-draft/` and `/fa/landing-draft/`. Not linked from anywhere, marked noindex. The landing, its data
file and its builder are untouched.
**Files:** words `site/landing-draft.yml`, builder `tools/landing_draft.py`, styles `shell/landing-draft.css`, build hook
`tools/build_hooks/zzzzzzzzzzz-landing-draft.sh`. Pictures at 375 and 1366, both languages: `dev/shots/2026-12-17/landing-draft/`.

What is on it, top to bottom:

1. The name as a small label, the vision's headline, and what OSOS is in two sentences. One link: "Read the vision".
2. The video the landing shows today.
3. **What you can do here**: Learn, Check, Carry further, Work together. Each has one sentence, one honest "Today:" line and
   one link. These four cards are the four places of section 3.
4. **One question, followed**: a real item from the record told as its life: someone asks, a study brings evidence, a doubt
   stays on the record, and the next step is open. Every sentence is from the problem record and the proposal, read today.
5. Where this stands today, and five quiet links to the open record.

How it differs from the current landing: one headline that says what it is for, in place of the name; four doors in the
vision's words, in place of the five-schools picture; a real example of the record working; half the length (1,900 px
against 2,360 at 1366; 3,350 against 3,980 on a phone).

What it loses: the five-schools picture with its drawings (question 7) and the "more principles" list.

How landing and vision share the work, so they read as one system and do not repeat each other: the same headline, the same
four words, numbers and colours. **The landing says what you can do here today. The vision says the world we want.** The
landing has the real example from OSOS; the vision has the example from history.

Farsi is an AI draft translation, not checked by a native speaker.

---

## 7. The vision page: the best of both

The author (2026-12-17): "Some parts of the previous vision were good though. So make the vision and landing page the best."
The frame is the new one. I went through the page of 2026-12-16 (kept in `site/vision-2026-12-16.yml`) part by part.
Changed: `site/vision.yml` (words), `tools/vision_page.py`, `shell/vision-draft.css`, `shell/vision.js`. Pictures:
`dev/shots/2026-12-17/vision-best/`.

| Part | From | Kept? | Why |
|---|---|---|---|
| Headline "Science that everyone can learn, check and carry further" | new | kept | The author chose it. It says what changes for a person |
| "An idea should outlive the person who brought it" as the first sentence | new | kept | The author's own direction |
| Four parts as one row at the top; "Where this stands today" said once | new | kept | The first screen shows the whole vision, and a big vision beside an honest "today" reads as ambition |
| A part of its own for **Check** ("a claim needs evidence") | new | kept | It is what makes it science; the old page had no such part |
| The chain: who brought an idea, who doubted it, who carried it on | new | kept, now labelled "one branch of the tree, up close" | It shows what the record keeps |
| **The tree of science with six real moments**, al-Khwarizmi and Ibn Sina to Einstein | old | **brought back**, in the part about learning | The only picture the page had, and it shows that the people are in the record. On a wide screen it stands beside the text. It opens on the oldest moment, so Wegener is not told twice in a row |
| "One open place you can walk through, from the first questions people asked to what nobody knows yet. The people who first proposed each idea are there too" | old | **brought back** | It says what learning here feels like, and it is what the tree draws |
| "A public school is open to every child, whoever their parents are" | old | **brought back as one sentence**, as "a school that is open to every child" | The strongest image of "for everyone". Without the words "public school", which in British English mean an expensive private school, and no longer as the frame of the whole page |
| "Judged by its argument and its evidence, not by a name or a title" | old | **brought back**, in the part about carrying further | The clearest sentence on who may take part. The Check part now says "you do not have to take anyone's word for it", so the phrase is not said twice |
| "The world today" beside "the world we want" | old | **brought back** as one quiet line above each heading | The contrast is what makes each part a vision. In the draft it was hidden behind a click |
| "On OSOS today", the honest line with its link | both | kept | The most valuable line of each part |
| "How we get there" | both | kept, opens on request | Implementation ideas are not the vision (the author, 2026-12-16) |
| **The five schools of open science as a part of their own** | old | **brought back**, after the four parts | The author: the vision is "open science that provides the five schools". Inside a question it was hidden. On a phone it is five short lines |
| "The open knowledge base of humanity" as the headline | old | not kept | A software word; Wikipedia could say it of itself |
| "Anyone can contribute, whoever they are" as a heading | old | not kept as a heading | "Carry an idea further, whoever they are and whenever they come" says the same and adds time |
| The question "What does open science mean here?" | new | removed | The five schools are a part of the page again |

**The cost.** The page is longer on a phone: about 6,000 px, against 4,500 for the draft and 5,100 for the old page. What I
called heavy in the old page was that the first screen showed none of the points and that every point showed four layers.
Both stay fixed. If it reads as too long, the first thing to shorten is "Take part", which repeats the four links.

**One system with the landing draft.** Same headline, same four words, numbers and colours, the same dotted line for a
life through time. The landing: what you can do here today, with a real example from OSOS. The vision: the world we want,
with the examples from history.

**One more question for the author (12).** "A school that is open to every child": is that the sentence you want, or do
you want your phrase "the public school of science" back as it was?

