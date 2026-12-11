# OSOS design document

This is the living design of the OSOS platform. It is versioned in Git like everything else: every change to the design has a commit, a reason and a link to the record that motivated it. When the platform and this document disagree, one of them is a bug: fix it or record why.

- **Status:** draft for the next build cycle, 2026-12-09. Written by AI (claude-opus-5-5) from the author's direction; not yet reviewed by a person.
- **Change process:** edit this file in a commit that names the records it implements (for example `Refs osos/D-011`). Larger changes start as a question or idea in the [records](../site/decisions.md).
- **What is built and what is not:** [FEATURES.md](FEATURES.md) lists every feature with its status, the roles, user stories and user flows (2026-12-11).
- **Language:** English first. Farsi follows once the English design is stable (author's decision, 2026-12-09).

## 0. The goal

**Accessible knowledge.** Everything in OSOS serves one goal: knowledge that anyone can reach, understand, check and improve. OSOS does research and development on how to get there: it tries different ways (a plain wiki with a reader setting, narrated video, learning paths, maps and timelines, argument views, deliberation, translations, AI assistants), each judged by whether real people actually access and understand knowledge, with great UX. Each way is an experiment with a hypothesis, user stories and a measure (docs/UX.md).

## 1. What OSOS is

OSOS is open science put into practice. The platform implements all five schools of open science (Fecher and Friesike 2014):

| School | What it asks for | How the platform implements it |
|---|---|---|
| Democratic | Access to knowledge | Free to read without an account, and explained so that everyone can understand it, whatever their background |
| Pragmatic | Collaborative research | Anyone can review, suggest corrections or co-author, with credit |
| Infrastructure | Open tools | Every project is a Git repository; papers are updatable and every revision is kept |
| Public | Citizens taking part | Questions, problems and ideas from anyone; deliberation later |
| Measurement | New ways to show value | Every project has measurable deliverables and open finances |

The platform is open itself. Every page, paper, decision, design choice and cost has a public history. If someone finds an error, it can be corrected in the open, and the correction is recorded.

The heart of the vision is living knowledge: papers that stay alive, claims with a visible history of evidence, counter-claims and how they were addressed, and measured consensus (how many researchers accept a claim, and why).

## 1a. System architecture: one connected system, different ways in (author, 2026-12-09)

OSOS is one system. The same knowledge is reached in different ways by different people. Every layer links to the others, and everything is versioned.

| Layer | For whom | What it does | Today |
|---|---|---|---|
| **Wiki** | Everyone | Read about anything, Wikipedia-style. The reader can choose length and difficulty on the same article (a reader setting, plain by default, never a gate before content). Every article is versioned. | MyST site; length/difficulty control not built |
| **Git** | Coders, checkers | The record: history, changes, version control for every project | Forgejo, read-only |
| **Collaborative writing** | Authors, reviewers | Write and review together, "GitHub plus Overleaf"; saves into Git | Editor comparison (osos/Q-002) |
| **Education** | Learners | Learning paths and narrated videos, from the basics up | Basics path; video project proposed |
| **Exploration** | Anyone looking for connections | Projects dashboard, interactive map, status | OSOS Explorer |
| **Deliberation** | Everyone affected | A Pol.is-style discussion attached to a problem, idea or question, finding common ground | Idea (osos/I-003, osos/I-012) |
| **Machines** | AI assistants, tools | Read-only API and MCP server over the same data | `/api/`, MCP |

**The landing page is the connector.** It is close to the wiki in feel, and from it you can search everything and enter any layer. A search result shows the item and its ways in: read it (wiki), see its history (Git), edit it (writing), learn it (education), see its connections (exploration), discuss it (deliberation).

**Connection rule:** every item has one identity across layers (for example `osos/D-014`), and each layer links to the same item in the other layers.

### Decision pending trial: public browser editing (author, 2026-12-09)

The author wants **public editing in the browser** ("yes i want public editing in browser", 2026-12-09). Per docs/platform-options.md this moves the wiki layer towards **MediaWiki** (watchlists, talk pages, reverts, anti-vandal tools come with it). If the trial confirms it, principle 1 is amended for the wiki layer: the wiki's own revision history is the record for articles, **mirrored to Git** so the Git record stays complete. Papers stay in MyST and Git; structured data (graph, records, claims) stays in Git with the API.

## 2. Principles

0. **Reuse first, then fork and extend, then build.** Prefer existing open tools and content. If one almost fits, fork it and extend it (contributing back where possible). Build something new only when nothing applies to our goal, and record why in an exploration.
1. **Everything is in Git.** Every project has its own repository, so every revision of every artifact can be seen, compared and restored. The public site is built from Git, never edited by hand.
2. **Maximum transparency.** Every AI-made item names the model and links the verbatim prompt. The author's instructions are published verbatim, with visible redactions for privacy only.
3. **Understandable by everyone.** This is the hardest requirement. Explanations start from the basics and go deeper on request. Narrated video is the target format for explanations.
4. **Honest status.** Unfinished, untested and unverified things say so. Nothing is "reviewed" until a person has reviewed it.
5. **Scale.** Design for a million ideas: no global numbering, no lists that only work when short. Things are found by search, topics and the graph around what you are looking at.
6. **Privacy and safety first.** Contributors can use a pseudonym. A privacy gate blocks every publish that contains identifying data.
7. **Verification before real use.** AI drafts are useful but unreliable. Before OSOS is used for real, a verification process must exist (open question: osos/Q-011).

## 2a. Nothing specific in code (author, 2026-12-11: "ids shouldn't be hardcoded... dynamic, scalability")

Spec and migration: `docs/PLAN-2026-12-11-DYNAMIC.md`. Not built yet; the rules bind new work now.

- **Code names kinds, never instances.** No program contains a project slug, a record or document id, a title, a machine path, a port or the site's host name. These come from data, the registry or `osos.env`. `tools/check_hardcoding.py` fails the build on a new one (allow-list with a reason per line).
- **Ids are minted by a tool, never typed.** `<kind>-<short hash>`, meaningful only inside its project (`<project>/<id>`); no counters, nothing numbered across projects. People see titles; a code appears only in an address. Existing ids stay valid as they are, and an id that changes stays as an alias that resolves and redirects.
- **A project describes itself.** Its package carries `project.yml` (documents, case, videos, build steps, mirror paths, finance overrides). `projects/registry.yml` says only where each package is. The build loops over the registry; adding a project changes no code.
- **A list on a page is a query plus a limit**, over the registry, the graph or generated `api/*.json`, with a way to the rest. Labels and translations are keyed by id, never by English text. One fact has one source; every other copy is generated.
- **Addresses that work today keep working**, as the same page or a redirect.

## 3. Projects

A project is a unit of work with its own Git repository. Projects are **peers linked by typed relations**, not a tree. A project is nested (`part-of`) only when it truly cannot exist outside its parent.

- **Identifier:** a stable, readable slug (`osos`, `wlf-propaganda`). No numbers. A slug never changes; a renamed project keeps its slug and gets a new title.
- **Repository:** `osos/<slug>` on the public Git record. Every project has one, including software projects and research projects.
- **Required sections on every project page:** Proposal, Deliverables (measurable, each with a measure, a due date and a status), Status (idea, proposal, active, paused, done), Repository, Related projects, Finances.
- **Relation types:** `depends-on` (cannot finish without the other), `supports` (produces something the other uses), `part-of` (true nesting only), `relates-to` (weak, rare).

**Proposals are for everyone.** Anyone, not only experts, can propose an idea or a project through an easy guided form with plain questions: what problem, why it matters, what to do, what would show it worked, what it costs, what backs it up (sources), what could go wrong, what is still open. A proposal is a legitimate research or grant proposal in structure (citations, backing, arguments, counter-arguments, questions, measurable deliverables, cost estimate), open (CC-BY) and versioned in Git. It moves idea → proposal → project and connects to the map and, later, to a deliberation (section 1a).

**A proposal is a small set of pages, supported by claims.** Overview (plain summary, status, cost, deliverables at a glance) → Explanation (the problem and idea in plain language, for non-experts) → Details (method, evaluation, budget, risks, open questions) → History and records. Every key statement is a numbered claim with its source and any counter-claims; claims are nodes on the map that support (or contradict) the proposal. Project pages follow the same structure.

Current projects:

| Slug | Title | Status | Relations |
|---|---|---|---|
| `osos` | OSOS platform | active | depends-on `collaborative-editor` |
| `wlf-propaganda` | Propaganda on Twitter around Woman Life Freedom | active | depends-on `explaining-propaganda` |
| `explaining-propaganda` | Explaining propaganda | idea | supports `wlf-propaganda` |
| `collaborative-editor` | Collaborative writing and review editor | active research (editor comparison, osos/Q-002) | supports `wlf-propaganda`, `osos` |
| `video-explanations` | Video explanations with AI | proposal | supports `osos`, `wlf-propaganda`, `explaining-propaganda` |

**Video explanations** is a research project, not a tool choice. Research question: which pipeline produces narrated explainer videos (English and Farsi) that people actually learn from, at what cost and with what openness? It compares at least three pipelines (script generation, images or code-drawn diagrams, text-to-speech, direct video generation versus composition with ffmpeg) on the same 60–90 second video, measured on learning effect, accuracy, cost per minute, licences, Farsi quality, accessibility and provenance. Outside pipelines and hand-made videos can be submitted and are judged with the same rubric and credited.

## 4. Records: questions, problems, ideas, decisions

Records are how the platform thinks in public.

- **Kinds:** question, problem, idea, decision.
- **Identifier:** scoped to a project: `<project-slug>/<kind letter>-<n>`, for example `osos/D-012`. Numbers are sequential only within one project and kind, and never reused. Existing IDs (D-001 …) are read as `osos/D-001`. New records get a minted id instead of the next number (section 2a).
- **Audience:** `general` or `technical`. Technical records appear only inside their project's engineering section, never site-wide.
- **Every decision must show how it was made**, not only that it was accepted:
  - **Decision:** the claim, in one sentence.
  - **Context:** the problem or question it answers.
  - **Options considered:** each option with its main argument for and against.
  - **Claims:** an answer is made of claims. Each claim is one sentence with its evidence or source, plus any counter-claims raised and how they were addressed. Claims have IDs (`osos/D-001/C1`) so they can be linked, challenged and later carry their own history and consensus (section 1, living knowledge).
  - **How it was decided:** who decided, by what process (for example "author decided after an AI analysis by claude-opus-5-5"), and when.
  - **Consequences:** what changes, what it costs, what it rules out.
  - **Status history:** proposed, accepted, revisited, superseded, with dates.
  - **Links:** source (the author's instruction or the prompt), implementing commits, affected pages, superseded or revisited records.
- Questions and problems show who raised them, why they matter and what answers them. Ideas show what problem they address and what they depend on.

### 4a. Explorations: what we tried, what came of it, what we dropped (author, 2026-12-09)

OSOS is R&D, so trying things is part of the record. Every exploration is a record of kind `exploration`: the idea or hypothesis, what was tried (with commits and screenshots), the result, and the outcome — **kept**, **changed**, or **dropped** — with the reason and who decided. Dropped features leave the current interface (section 5a), but the exploration that tested them stays visible in the explorations log, because a failed attempt is knowledge too. Examples: level tabs and the Learn view (dropped), static SVG maps (dropped, replaced by the Explorer), a hand-copied Farsi site (dropped for gettext), MediaWiki and a custom reader for the wiki layer (being explored).

### 4b. Participation: invited replies on records (plan, 2026-12-11)

Not built. A person the author invites gets a personal link that carries a random pseudonym, a field and one question from the author. It opens that field's page (Decided, Still open, Tried and dropped; at most ten rows a screen; plain titles), never the full map or the decisions log. On any record they can reply in three ways: something is wrong (with an optional correction), something is missing, or I agree. The author reads every reply first, in the dashboard's Messages, and approves, answers (Adopt, Partly adopt, Set aside, Reject, with the reason), turns it into a problem or idea credited to the pseudonym, or discards it. Approved replies are versioned rows in Git linked to the record and its version; they add no record kinds and no link types, and a correction is credited above a report. The message box for everyone stays closed, and the author's raw AI conversations are not shared. Plan and test: `docs/PLAN-2026-12-11-CHIP-IN.md`.

## 5. Idea map

Records and projects form a graph.

- **Source of truth:** one graph file in Git, validated at build time (every record has a node, every link is a legal type, no dangling links).
- **Link types:** `depends-on`, `supports`, `part-of`, `addresses` (an idea, project or decision addresses a problem or question), `answers` (a decision answers a question), `supersedes`, `relates-to`.
- **Visualization:** static clickable SVG (Graphviz), every node a link, colour for status plus a text label, shape for kind. Filtered views per kind and per project, each small enough to read on a phone. A text list carries the same links, so the map is never the only route.
- **At scale:** no single map of everything. Each page shows its neighbourhood (what it depends on, what addresses it, what is related); search and topics find the rest.

### 5a. The knowledge graph: disciplines, works and proposals (author, 2026-12-09)

The map is not only OSOS's own records. It connects everything into one knowledge graph:

- **Topics:** disciplines and concepts, from broad to narrow (science → social sciences → computational social science → computational propaganda → propaganda; science → scientific method, theory; educational sciences → multimedia learning; political science → democracy → deliberative democracy → digital democracy; authoritarianism). Link type `broader` (narrow → broad) and `about` (anything → a topic).
- **Works:** papers and books that are cited (from each project's bibliography), linked with `cites`. This is the citation tree: you can follow from a project to what it builds on, and from a work to every project that uses it.
- **Proposals:** a proposal is a node that `addresses` a problem or idea and is `part-of` a project or a larger proposal. Example: "Label the WLF dataset" (with a cost) is part of a methodology proposal for research on the dataset.
- **Retired things are removed from the current view; the past is reached by version.** Retired, superseded or deleted items disappear from current views. They stay in Git, and the Version selector (on pages and in the Explorer) shows any earlier state, including what has since been retired, and what changed between versions. Defaults aim for the best experience; filters are customizable and remembered.
- **Watch ideas progress (feature).** The map has a timeline: a slider over versions, with play, that shows the graph growing and changing. Items added since the previous version are highlighted, retired ones fade out, and every step links to its commit and the records that changed.
- **Three audiences:** `general` (ideas, questions, principles) and `feature` (what a user sees or does: version history, the Explorer, the MCP server, the proposal form) are visible by default; `technical` (how it is built: libraries, hosting, build tools, formats) is hidden by default and shown with the technical switch.
- **High level first, then zoom in.** The map opens on disciplines and main topics only (level 1–2). Clicking or zooming opens what is inside: concepts, ideas, bugs, claims, case studies, proposals, then works and technical items (levels 3–4). Technical proposals hang under the idea they implement.
- **Bugs in science and society.** A `bug` is a flaw found in a theory, argument, claim or institution, like a software bug. Example chain (showcase): democracy has a bug, "people can be manipulated: propaganda works"; it is addressed by digital democracy (transparent deliberation using scientific evidence; case study: Taiwan), by critical-thinking education (education ↔ democracy), with evidence from deliberative polling (people often change their minds after deliberation) and links to psychology (cognitive biases, fallacies). Ideally all knowledge fits; practically we showcase main topics.
- **Default view: ideas, not implementation.** The map opens on topics, ideas, problems, questions, proposals and projects. Technical records (libraries, tools, hosting) are hidden by default and shown with one switch.

### 5b. Goals and the right view for each need (author, 2026-12-09)

- **Goals.** A `goal` is something we want (for example "everyone can understand research on propaganda"). Goals are reached through ways (strategies), proposals and deliverables; the goal view shows that chain and its progress, like a theory of change.
- **More than one visualization.** The network map is for exploring connections. Other needs get other views: **linear** (reading and learning paths, the proposal overview → explanation → details), **goal trees**, **argument trees** (claim ↔ counter-claim), **comparison tables**, and an **idea-progression timeline per topic**: how scientific ideas on a topic developed over time (when a theory or claim appeared, was challenged, revised, superseded or accepted, and how consensus changed). The map's version player shows OSOS's own history; it is not this timeline.
- Every item can be opened in each view that fits it, and the views link to each other. Details: docs/UX.md.

## 6. Views

The same content has three views, linked from every page:

- **Read:** the wiki-style site, the default for everyone.
- **Source and history:** the Git repository, for coders and for anyone checking revisions.
- **Paper:** for academic pages, the paper with citations, a PDF, versions and "cite this version".

Visual pages:

- **Landing page:** after the basics, a small clickable graph of how the projects connect, linking to the projects dashboard.
- **Projects:** a small graph of how projects relate, then one card per project with status, deliverable progress and finance totals.
- **Status:** "what is the plan and what is being done now", built at every publish from the plan, with notes that fail the privacy filter replaced by "(note withheld)".
- **Finances:** totals per project, per category and per funder.

## 6a. The Explorer app (decided 2026-12-09)

The wiki-style site is for reading. Exploring (projects dashboard, idea map, status) needs a real interactive application, so it is a separate web app: **OSOS Explorer**, served at `/explore/`.

- **Why:** a static page cannot give a usable projects dashboard (search, filters, sorting at scale) or an interactive map (pan, zoom, drag, click to open, expand a neighbourhood). Static SVG maps were rejected by the author as "just a screenshot" (osos/P-007).
- **Data:** a read-only JSON API generated at every build from Git (`/api/graph.json`, `/api/projects.json`, `/api/records.json`, `/api/status.json`). The same data feeds the MCP server. No database while there are no accounts.
- **Graph:** Sigma.js with graphology (WebGL; designed for very large graphs, so it scales towards many thousands of nodes). The map loads a neighbourhood around what you are looking at, not everything at once.
- **Projects dashboard:** search, filters (status, topic, related to), sort, cards with status, deliverable progress and finances, links to the project's wiki page and Git repository.
- **Deep links:** every view and focus is a URL (`/explore/map?focus=osos/D-014`), so the wiki can link into the app and the app back to the wiki.
- **Accessibility:** keyboard navigation, a text list beside the graph, and working links without WebGL.
- **Code:** its own folder now (`explorer/`), its own Git repository when the project repositories are created.

## 7. Navigation

- **Header:** Basics · Projects · Idea map · Status · Decisions · About · Source code. The language button sits next to the page title, as on Wikipedia.
- **Prerequisites first.** Order everything the way a newcomer learns: the basics (science, open science, open source) come before the vision, the projects and the method. Nothing assumes what has not been explained yet.
- **Projects and proposals are found, not listed.** With 10,000 projects, no page can show them all, and a grid of cards does not scale. Projects and proposals are reached the way knowledge is: (1) **through the topic they belong to**: open a topic on the map or its page and see its projects, proposals, bugs and case studies; (2) **through search with facets** (topic, kind, status, needs help, funding, language), with results as compact rows ranked by relevance and recent activity; (3) **through connections**: from any item, what depends on it, what addresses it, what cites it. A full project page (proposal, deliverables, finances, repository, history) opens only when you pick one. Small curated "featured" sets are allowed on the landing page; they are labelled as curated and say who chose them.
- **Sidebar:** Home; Basics; Projects (one link to the dashboard); Idea map; Decisions; About (Vision, Roadmap, Finances, Start a project, Contribute, Code of conduct). Method pages such as "How it works", levels, translations and provenance become question–answer records or are linked inline, not sidebar items.
- **The sidebar lists places, not explanations.** "How we chose X" or "why we do Y" is not a navigation item. It is a question–answer pair in the records (a question and the decision that answers it), linked inline from the text where it matters, as Wikipedia links articles from the text. Example: the levels method is the pair osos/Q-001 and osos/D-001, not a page in the sidebar.
- **Page bar on every page:** breadcrumb, project tabs, versions, records about this page.
- **Always visible:** the sidebar footer on every page links the design document, the records and the source code.
- **Rule:** at most two clicks from the home page to any paper, the records, the idea map, the status page and every project. Checked automatically by `tools/click-test.py`; zero broken links.

## 8. Explaining: the learning path

- **Start from the basics.** The Basics path: what is science (how we come to know things: claims, evidence, doubt, correction), then what is open science, then what is open source, then why both: OSOS. Every project's "Before you read" path starts there.
- **One plain version first, then deeper.** No choosing a level before reading. Length and difficulty can be changed on the same article as a reader setting (section 1a), starting plain. Plain-language rules come from the levels method (osos/D-001: OECD PIAAC and ISO 24495-1); levels guide writing, they are not tabs.
- **Video with narration** is the target format (project `video-explanations`).
- **The science base (author, 2026-12-11; one dimension of the platform).** Decisions about method must rest on research, so the wiki layer is also the science base: a topic page has two versions, *layman* (default, plain words, one example) and *expert* (each claim cited to a paper in a `.bib`, effect sizes, limits, disputes, and the OSOS decisions that rest on it). One page, switched by the quiet reader setting used on cases, never by tabs. Summaries are in our own words; full text only if open access. It grows topic by topic, only when a decision needs it, inside the existing wiki (no new system; D-025). First instance: the five topics behind the video rules (`docs/PLAN-2026-12-11-VIDEO-QUALITY.md`, section 2). Planned, not built.
- **Retired:** the level-tab explainers and the separate Learn view (bad UX; osos/P-004, osos/D-011).

## 9. UX rules

1. One page, one purpose; the first sentence says what the reader gets.
2. No level choice before value; plain version first, "go deeper" links after.
3. Prerequisites at the top as a short optional path.
4. An image only if it shows a relation, process or data better than text, its caption says what it teaches, it does not restate nearby text, and it has alt text.
5. Video only with narration, captions and a transcript; at most about six minutes, with chapters.
6. One navigation system; no separate apps.
7. Two clicks to anything important.
8. Link labels say where they go; every page ends with a next step.
9. Mobile first: no horizontal scrolling at 375 px.
10. Every change is checked in both languages (once Farsi resumes).
11. Honest status; no placeholder entries in navigation.
12. Test before shipping: a 5-second test and a first-click test with people outside the project; until then, a simulated test labelled "not yet tested with people".

13. **Light and dark, always both.** Every surface (wiki, Explorer, reader, proposals, maps, diagrams, generated images) works in a light (white) and a dark (black) theme, follows the system setting by default, has a visible toggle that is remembered, and is checked in both themes before release (contrast WCAG AA in each).

Evidence behind these rules (to be verified before citing on the site): Mayer's principles of multimedia learning (coherence, signalling, redundancy, segmenting, pre-training, modality); Guo, Kim and Rubin 2014 on video length; Nielsen's usability heuristics.

## 10. Finances

All costs are public, per project and in total. The author funds the projects for now.

- **Ledger in Git:** date, project, category (subscription, server, hardware, software, time, other), description, amount, currency, funder, cash or in-kind, allocation basis, evidence reference.
- **Time:** hours × the author's stated hourly rate, shown openly and labelled in-kind (not paid).
- **Shared costs** (AI subscription, home server): split each month in proportion to hours logged per project; equally across active projects if no hours were logged.
- **AI usage is billed one of two ways** (claim; reason: author decision 2026-12-11, "the subscription is a flat rate, so only the subscription cost counts"). `subscription` (all Claude Code use today): money spent is the monthly fee only; the tokens' list-price value is shown as information ("covered by the subscription, not extra money") and is never added to a total. `api` (pay per token): the token cost is money spent and is added. The rule is `ai_billing` in `site/finances/settings.yml`; `tools/finances.py tokens` writes `billing` on every usage row. Money spent = author time + subscription fee + API-billed AI + server.
- **Never published:** receipts, addresses, account, card, IBAN or tax numbers, invoice numbers, email addresses, other people's data. The privacy gate is extended to block these patterns; it is never weakened.
- **Later:** an outside fiscal host with a public ledger (Open Collective style).

## 11. Languages

**All languages are a requirement**, not only English and Farsi. Language is a reader setting.

- **English first.** English is the source; content is written and stabilised in English.
- **Reuse existing translations first.** For wiki topics, use Wikipedia's own language versions (interlanguage links) with attribution before translating anything with AI.
- **Then automatic translation** into every supported language by an AI pipeline, from the gettext PO catalogues (and, for a wiki engine, its translation units), marked as AI drafts with model and prompt.
- **Farsi is the first language after English**; other languages follow by demand. Native speakers review, and reviewed text is marked as reviewed.
- Right-to-left scripts are supported everywhere. Untranslated text falls back to English with a notice, never silently mixed.

## 11a. Project deliverables and the project package (2026-12-11)

Spec: `docs/PLAN-2026-12-11-DELIVERABLES.md`. Added, nothing else changed.

**`site/projects/<slug>/deliverables.yml`**: a header comment, then a list. Fields per item: `id` (unique in the project, cited as `<slug>/F1`), `title`, `criterion`, `due`, `glance`, `meets` (list of `{ref, part}`, every ref in the proposal's `answers`), `test` (`open`, `steps`, `minutes`), `status` (`planned`, `building`, `ready`, `approved`, `sent_back`), `status_note`, `delivered_by`, `evidence` (shot, link or commit), `tickets`, `results`, `approved` (`{by, at}`, written only by the dashboard for a person), `history` (`at, by, from, to, note, prev`). The table on the project page is generated by `tools/deliverables.py render` between `<!-- deliverables:table -->` and `<!-- /deliverables -->`; nobody edits it by hand. `tools/deliverables.py check` rejects an approval without a matching `deliverable.approve` event, and a `ready` item without test steps, minutes and evidence.

**The project package** (checked by `tools/check_project.py <slug>`): home `<slug>.md`; proposal `<slug>-proposal.md` (`answers`, `proposer`, `funding`, `consultation`); explanations `-idea`, `-1min`, `-explanation`, `-details`; records `-records.md`; `references.bib`; `deliverables.yml`; `site/finances/<slug>.yml`; `provenance.yml`. A missing part is a file with `placeholder: true` and the line "Not written yet."; nothing is invented to pass the check. Accepted `answers` refs: `problem/<id>`, `<scope>/P-nnn` of kind problem, `story/S-nn`, `goal/<n>`; a record of kind issue is not accepted.

**Where Test & approve lives (author, 2026-12-11: "should be in the process").** On the platform, in the section Deliverables of `/en/projects/<slug>/` (static HTML built from `deliverables.yml` by `tools/deliverables.py build`): status, Meets, criterion, Test it with steps and minutes, evidence. Everyone reads it; the buttons (Approve, Request changes with a note, Undo) appear only on the local preview (127.0.0.1) and call the localhost endpoint of the dev workbench, `POST /api/deliverable {project, id, verdict: approve|sendback, note}` and `/api/deliverable/undo`, which checks the verifier role (`deliverable_verifier()`; config key `project_deliverables`) and allows CORS only from the preview origin. The live site never shows the buttons. The dev dashboard has no Test & approve tab, only one row on Now.

## 12. Infrastructure

- Public: the static site, the read-only Git record, `llms.txt`, and a read-only MCP server for AI assistants (`/mcp`, once routed).
- Private while testing: the editors, the local dashboard, accounts.
- Build: `build-sites.sh`; publish only through `publish.sh` with the privacy gate.

## 13. Process

- An AI planner (claude-opus-5-5) designs and reviews; AI workers (claude-sonnet-5-5) build; the planner verifies against the public site before the next step.
- Each step's brief is saved verbatim in the provenance record before it runs.
- The design document is updated in the same commit as the change it describes.

## 14. Open questions

- osos/Q-002 Which collaborative editor? (comparison running)
- osos/Q-011 How is content verified before it counts as reviewed?
- How can people be heard and propose ideas while sign-up is closed?
- Author's hourly rate, currency and start date for cost tracking.
