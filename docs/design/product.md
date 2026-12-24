# The product: one design for the whole platform

Written by Claude Opus 5.5 on 24 December 2026, after re-reading every message the author typed from 6 to 24 December
(about 360 messages). This is the single reference. Every page, every builder task and every review is checked against
it. Where older design documents disagree, this one wins. AI draft, not reviewed by a person.

## 1. The idea in the author's terms

**Open Source Science is the open scientific knowledge base of humanity, and the place where humanity works on science
together: its collective intelligence.**
- **Anyone can learn** anything, whatever their language, culture or level: from a child to a researcher.
- **Anyone can contribute**: question a claim, bring an idea, report an error, propose a change, join a project.
- **Together we address problems**: raised in the open, discussed, solved by projects, checked, and remembered. An idea
  outlives the person who brought it. Someone can pick it up a hundred years later.

The platform **is** the implementation of open science (its five schools: access, public understanding, collaboration,
infrastructure, measurement). "Papers in Git" is how, never the pitch. For a regular person: *papers here can be corrected
when someone finds a mistake, and you can see every change.*

**The AI era.** People fear AI. Open science is part of the answer: test AI in the open, record where it fails, and let
people check its work. The platform does this to itself: AI drafts are labelled, people decide, and the record shows how
much AI wrote and how often people corrected it.

## 2. Five places, one record

A visitor sees five places. Underneath there is one connected record, so every item has one home and links everywhere
else.

| Place | The question it answers | What lives there |
|---|---|---|
| **Learn** | How do I understand this? | Courses from middle school to university; topics (the wiki of what we know: theories, claims, evidence, at two levels, plain and expert); videos; the history of science as a timeline (move left and right, zoom in and out). |
| **Problems** | What needs solving? | Problems as a tree: four open-science problems at the root (out of reach, hard to understand, hard to check, ideas get lost), world problems (propaganda, AI that people can't check, digital democracy), and project problems. Each problem shows the **ideas** proposed to solve it, the discussion, and the projects working on it. |
| **Research** | Who is working on what? | Projects, each like a GitHub repository made for researchers: overview, papers, work board, roadmap, issues, history, costs. Papers inside projects: read view first (publication format, plain summary), then edit, proposals (pull requests for researchers), versions, and errors raised by readers. |
| **People** | Who is here, and who brought what? | Profiles: people active here first, with what they brought, checked and carried on; then people of science from history, with their ideas in the same record. |
| **About** | How does this place work? | How it works, the vision, the platform as project number one (system design, plan, roadmap, decisions, costs), rules and governance. |

**Contribute** is a button on every page, not a place. It opens what you can do on the page you are on.

**The loop that ties them together:** someone learns a topic (Learn), doubts a claim, raises a problem (Problems), brings
an idea, a project takes it up (Research), writes and corrects a paper, the result goes back into the topic (Learn), and
every step is credited on the person's profile (People).

## 3. The objects, and how each one scales

| Object | Has | Belongs to | Scale rule |
|---|---|---|---|
| Problem | title, plain statement, level (open science, world, project), parent, state | one parent problem | a tree; a page shows one level and its children, never the whole tree |
| Idea | title, one line, the person who first brought it (alive or historical), state (proposed, tried, accepted, dropped), history | the problem it answers | listed under its problem; search across all |
| Project | question, proposal (method, deliverables, costs, funding), people, repository, board, roadmap, issues | the ideas and problems it works on | its own page; lists only by search and facets |
| Paper | versions (Git tags), sections with stable anchors, plain summary, PDF | a project | versions and proposals per paper |
| Proposal | base version, edits, claims with evidence, rounds, reviews, decision with reason | a paper or any record | one mechanism for paragraphs and records |
| Topic | plain and expert text, claims with evidence and certainty, history | Learn's subject tree | like a wiki; links, not lists |
| Person | pen name or historical name, kind (human, AI), contributions | everything they touched | credit is computed from the record, never typed |
| Discussion | thread under one item, posts citing evidence, ending in an outcome | the item | no general forum |

**Scalability rules (for millions of items):**
1. **No page lists everything.** A place opens with its top level (four root problems, subject areas, active projects)
   and a search box. Everything else is reached by search, filters and zooming in.
2. **Every list is search plus filters plus paging**, the same component everywhere, answered by the server once there
   are many items (the v2 core; static files are measured fine to about 30,000 items).
3. **An item page shows its neighbourhood**: its parent, its children and its links, never a graph of everything. A
   connection map belongs to one item.
4. **One item page design** for all kinds: what it is, its state, who, the one next step, then its connections.
5. **Empty is hidden.** A section with nothing in it does not appear. At most one quiet line says what is not written yet.
6. **People scale through roles**: first look, review, moderation and appeal are roles people earn. AI sorts and
   suggests; people decide.
7. **Counts and credit are computed** from the record, never typed by hand.

## 4. Practicality: what is real now, what comes next

**Real today (verified 24 December):** reading everything without an account in English and Farsi; one open paper with
pen-name accounts, private copies, proposals with rounds and partial acceptance, member error reports, following, the
problem tree, people profiles, the platform's own roadmap and board, versions of the site.

**What it takes to be real for strangers, in order:**
1. The five places make sense on a phone (this document, now).
2. Five outside readers try it; two outsiders complete a correction (the author arranges them).
3. Fix what stopped them. Only then widen: more papers open for proposals, discussion under problems, starting a project
   from the platform, funding a proposal.
4. When contributions are many, move writes to the v2 core (Rust service, PostgreSQL, Git for texts), route by route.

**Practical limits we design for:** one author part-time, AI builders, a small server, no budget beyond the subscription.
So: reuse existing tools (Git, Forgejo, editors), no new surface without a user story, fewer pages done well rather than
many half-done.

## 5. Every page: what it must do

The first screen of each page answers its question. Below it, only what helps the next step.

| Page | First screen | Below | Never |
|---|---|---|---|
| Home `/` | The idea in one line ("Science that anyone can learn, check and carry further"), one real example of a correction, the five places | the video (not autoplaying), how an idea lives here (Wegener), today honestly | project reports, AI rules, repeated sections |
| Learn | search; Start here course; subjects | courses by level, videos, history of science | lists of problems or ideas |
| Topic page | plain explanation, expert on request | evidence and claims, history, related topics, courses that use it | empty sections |
| Problems | the four open-science problems; search over problems and ideas | world problems by area (only areas that have something) | ideas as a separate page; jargon counters |
| Problem page | statement, who raised it, state, the next step to help | ideas proposed (people's first, AI suggestions folded), projects working on it, narrower problems, discussion | five empty numbered sections |
| Idea page | the idea once, who brought it, the problem it answers, state | projects trying it, history, discussion | repeated summary, internal phrases |
| Research | active projects as cards (name, question, state, people, need); tab: Papers | search and filters across projects | problem cards, problem-organised lists |
| Project page | question, state, people, what help is needed, the papers | tabs: Overview, Work, Plan, Issues, History, Costs; problems it works on | "no X yet" lines; contradictions with lists |
| Paper page | title, version, plain summary, read; contribute on each paragraph | full text, versions, proposals, errors, questions | a different look from the rest |
| People | people active here | people of science (history), labelled | mixing the two without a label |
| Profile | who, what they brought, checked, carried on | their work by kind | placeholders |
| About | what this is, who runs it, the cards to vision, how it works, platform, costs | rules | — |
| Platform project (`/en/projects/osos/`) | works today, testing next, needed from people | system design, plan, roadmap, board, decisions | a long essay first |

## 6. How work is checked from now on
- Every builder task names the section of this document it implements.
- Done means: screenshots at 390 px of each changed page, read by Claude against the table in section 5, plus the tests.
- A page that answers a different question than its row says is rejected, however polished.
- New ideas from anyone become idea records first; building needs a user story and a gate on the roadmap.
