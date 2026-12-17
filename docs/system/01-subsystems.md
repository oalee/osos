# OSOS system design, level 1: the subsystem map

By claude-fable-5-2 (AI), system designer, 2026-12-17. **AI draft, not reviewed by a person.**
Level 1 of four (SYSDESIGN-01). Read `docs/system/00-overview.md` first. This file builds nothing.

Level 0 says why: how science works in the world today, how it can be different, and that OSOS implements parts of that
together while staying open to the same process itself. This file is the inventory of the means: each subsystem, what it
owns and what is really there. The platform is one of the projects, so every subsystem below is also something a reader
should be able to review, raise an issue on and propose a change to.

**State words.** *Built*: live and used. *Partial*: some of it is live. *Designed*: a document exists, no code.
*Not started*: neither. Evidence is a file, a command or an address that can be checked.
**Owner** means who writes the level 2 design and builds it; the other one reviews. Today Codex owns the paper reading
pages under `/en/papers/` and the landing video; Claude owns everything else and every release. Owners below are proposals
until Codex answers in the coordination log and the author agrees.
**Not checked for this file:** I did not open the live site or the editor in a browser today; state comes from the
repository, the running services (`systemctl --user`, `docker ps`), `python3 tools/records.py check` and the documents
named. The paper workspace document (`docs/DESIGN-2026-12-17-PAPER-WORKSPACE.md`) did not exist yet when this was written.

## Map

| # | Subsystem | State | Owner | Level 2 document |
|---|---|---|---|---|
| 1 | Learn | partial | Claude | needed (merge of six parts) |
| 2a | Research: projects, studies, cases | built, not merged | Claude | needed ("one page per study") |
| 2b | Research: paper reading pages, papers and questions index | partial (on a branch) | Codex | needed, by Codex |
| 2c | Research: paper workspace and editor | editor built; workspace designed | Claude | being written |
| 3 | Ideas | built for reading | Claude | needed (short) |
| 4 | Problems | built for reading | Claude | exists, needs an update |
| 5 | About and the public record | built as links | Claude | needed (short) |
| 6 | Identity, invitations, review, moderation | partial | Claude | needed (the most important gap) |
| 7 | Records store and API | partial | Claude | exists |
| 8 | Build, publish, hosting | built | Claude | needed (short, mostly a description) |
| 9 | Translation and Farsi | partial | Claude | needed (short) |
| 10 | Video | partial | Codex (landing film); Claude (pages, pipeline) | exists for pages; needed for the films |

---

## 1. Learn

- **Purpose.** Understand anything from where you are: plain first, deeper on request, in your language.
- **Users.** Readers with no account. Later: people who write or correct a topic.
- **Data it owns.** `site/learn/` (`paths.yml` courses and words, `levels.yml`, `fields.yml`, `education.yml`,
  `history-of-science.yml`, `checks/`); `site/wiki/` (about 100 topic pages); the basics pages (`site/what-is-science.md` and
  three more); `site/people-of-science.yml` (54 people); topics in `site/map/graph.yml`. Builders: `tools/learn_pages.py`,
  `tools/people_of_science.py`, `tools/history_timeline.py`, `tools/tree.py`.
- **Interfaces.** Reads topics, claims and works from the records store. Links to video pages (subsystem 10) and to
  studies (2a). Should show "what is still open" by linking to Ideas and Problems (designed). Addresses: `/en/learn/`,
  `/en/learn/<course>/`, `/en/wiki-<topic>/`, `/en/people/`, `/explore/#/knowledge`. JSON: `/api/tree.json`,
  `/api/people-of-science.json`.
- **State: partial.** Each part is built and live. They are six places with three looks (`docs/SYSTEM-REDESIGN-2026-12-17.md`
  2.2). The merge into one place with one topic page (slice 5) is designed in two paragraphs only.
- **Main gaps.** No single topic page (plain text, deeper text, video, people, what is open). No life strip on topics.
  Lessons are AI drafts no teacher has read. The knowledge view still lives in the Explorer with its own toolbar.
- **Owner.** Claude.
- **Level 2.** Needed: "Learn, merged". `docs/DESIGN-2026-12-16-EDUCATION.md` covers courses only.

## 2a. Research: projects, studies, cases

- **Purpose.** See the work behind a claim: the question, the answer so far, the evidence, the doubts, the cost.
- **Users.** Readers; researchers who own a project.
- **Data it owns.** `site/projects/<slug>/` (pages, `case.yml`, `story.yml`, `deliverables.yml`, `research/`); project rows
  in `site/map/graph.yml` (25) and `site/map/projects-view.yml`; `projects/repos.yml` (which paths belong to which
  repository); `site/proposals/`. Builders: `tools/project_pages.py`, `tools/doors.py`, `tools/variant_data.py`,
  `tools/new_project.py`.
- **Interfaces.** Reads records. Each project has a repository on the Git host (8). A project home links to its paper
  (2b), its problem (4), its ideas (3) and its videos (10). Addresses: `/en/projects/`, `/en/projects/<slug>/`,
  `/en/case/<slug>/`. JSON: `/api/projects.json`, `/api/projects-rows.json`, `/api/doors.json`.
- **State: built, not merged.** 25 projects, one finished study with a case page. Slice 6 ("one page per study") is not
  started and is held until Codex's paper pages are integrated (coordination log, PAPERS-01).
- **Main gaps.** A study is spread over a project home, a case page, a paper and problem pages, with no first page. Life
  strip not on studies. The cases list holds one item.
- **Owner.** Claude.
- **Level 2.** Needed: "Research, merged: one page per study", written around Codex's pages.

## 2b. Research: paper reading pages, papers index, questions

- **Purpose.** Read a paper first, in proper publication form (I-068); find papers; go from a question to the papers that
  answer it and back.
- **Users.** Readers; researchers deciding whether to open the workspace.
- **Data it owns.** `site/projects/<slug>/paper.yml` (title, type, status, source file, questions it answers);
  `site/map/papers.yml` (papers that keep an older address); `tools/papers.py`, `shell/papers.css`,
  `tools/build_hooks/zzzzzzzzzzz-papers.sh`, `tests/check_papers.py`. The Q and A files `site/qa/` stay as they are.
- **Interfaces.** Reads the paper's Markdown from the project folder (2a) and its Git history (8). Must show the entry to
  the workspace (2c) and its counts (contract C1). Adds `/en/papers/` to the Research door (contract C4). Addresses:
  `/en/papers/`, `/en/papers/<slug>/`, `/en/questions/`, `/en/questions/research/<slug>/`.
- **State: partial.** On branch `codex/papers` (commits 7db2e89..d6021f3), marked READY for review, not merged into
  main, not live. `/en/questions/` is live from earlier work. The manuscript of the first paper is being rewritten by
  Claude at the author's direction; the pages and routes stay Codex's.
- **Main gaps.** No PDF or print view yet. No Farsi. The plain "wiki page" of a paper (I-068) has no home decided: a Learn
  topic, or a tab of the reading page (question for the author).
- **Owner.** Codex.
- **Level 2.** Needed, by Codex: "Paper reading page", including the publication format and how it places the contract
  elements of C1 to C3.

## 2c. Research: paper workspace and editor

- **Purpose.** Do the work on a paper together: write, comment, suggest, raise an issue finding, make your own copy and
  send a change request that states its claims (I-067, I-069). A GitHub-like experience for researchers, limited to what
  writing needs. Start manageable: an Overleaf-like editor, a paper view, a text view with comments (I-070).
- **Users.** Invited authors and reviewers first. Later: any reader, through the reviewed queue.
- **Data it owns.** Code in `editor/` (`server.py`, `review.py`, `auth.py`, `pseudonym.py`, `blind.py`, `collab/`, `src/`).
  Per paper: the paper's public repository (text without review marks) and a private review folder outside the repository
  (`osos-review/`: text with marks, threads, data requests). `tools/raise.py`, `tools/paper_export.py`,
  `tools/paper_blocks.py`. Private and never in Git: `editor/users.local.json`, `editor/pseudonyms.local.json`.
- **Interfaces.** Commits to project repositories with trailers `Doc:`, `Change:`, `Thread:`, `Made-by:`. Promotes a
  thread to a record through the record core (7). Uses invite sessions (6). Must write the activity file the reading page
  shows (C1) and use the same section anchors (C2). Addresses: `/edit/`, `/edit/collab/` (live typing).
- **State: editor built, workspace designed.** Running (`osos-editor.service`, port 8130; live typing container
  `osos-collab-8131`), invite only. Built: rich and source view, comments, suggestions with accept and decline, typed
  threads (comment, question, error, claim, idea), history, "who wrote this", pen names, blind projects, promote to a
  record. Real use so far is small: two reviewer walk-throughs by AI, no outside reviewer yet. Not built: commits of
  accepted text straight to the paper's public repository, one review repository per paper, issue findings from readers
  with no invite, your own copy (fork), change requests with claims, the paper's tabs (issues, questions, ideas, results,
  experiments, discussions), the PDF build.
- **Main gaps.** The fork and change-request flow is the new core object and has no data shape yet. Whether a change
  request lives as a record, on the Git host, or both (level 0, question 2). Blind review against a public change request.
- **Owner.** Claude.
- **Level 2.** `docs/DESIGN-2026-12-17-PAPER-WORKSPACE.md`, being written. Earlier: `docs/DESIGN-2026-12-16-EDITOR-ON-GIT.md`,
  `docs/DESIGN-2026-12-16-REVIEWERS.md`.

## 3. Ideas

- **Purpose.** Bring an idea, doubt one, carry one on; see each idea's life.
- **Users.** Readers; later contributors under a pen name.
- **Data it owns.** Idea records: text in `site/decisions.md`, rows in `site/map/graph.yml`, sentence and category in
  `site/map/ideas.yml`; `site/map/areas.yml` (five categories); `site/map/idea-problem-links.yml`;
  `site/map/life-strip.yml` (the strip's words). Code: `tools/ideas.py`, `tools/idea_map.py`, `tools/life_strip.py`,
  `explorer/src/`.
- **Interfaces.** Reads and writes through the records store (7). Each idea links to the problem or question it is for
  (4) and to the study that tested it (2a). The life strip function is shared with Problems. Addresses:
  `/explore/#/ideas`, `/explore/#/r/<id>`, `/en/item/<id>/`. JSON: `/api/graph.json`, `/api/records.json`,
  `/api/graph-views.json`.
- **State: built for reading.** 70 ideas, the life strip on idea pages in English and draft Farsi. The Add form exists and
  cannot send; its button is out of the bar.
- **Main gaps.** No "Doubt this" or "Carry this on" action. Ideas live in a second app (the Explorer) with another look and
  no Farsi records. An idea is stored in three files.
- **Owner.** Claude.
- **Level 2.** Needed (short): the idea page, the list and map as two views, the three actions and where each one goes in
  the queue. `docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md` draws the line between knowledge and ideas.

## 4. Problems

- **Purpose.** Work on what is wrong in the world: what is known, the views, the proposals, the decision, the result.
- **Users.** Readers; later anyone with a problem; the person who answers for a problem.
- **Data it owns.** `site/problems/<id>.yml` (7), `site/problems-words.yml`, `site/messages/problems/`, `site/proposals/`.
  Code: `tools/problems.py`, `shell/problem.js`, `shell/problem.css`.
- **Interfaces.** Reads records; links to its project and case (2a) and its ideas (3). Readers' messages would come in
  through the message service and the review queue (6). Addresses: `/en/problems/`, `/en/problems/<id>/`.
- **State: built for reading.** Seven problem pages with sourced facts, stages (raised, reactions, synthesis, answer) and
  the life strip. No reader has ever sent anything.
- **Main gaps.** No owner and no promised date on most problems. "Me too", views from people and the outcome book are
  designed only. The platform's own problems are not yet separated from the world's.
- **Owner.** Claude.
- **Level 2.** `docs/DESIGN-2026-12-16-PROBLEMS.md` exists; it needs a short update for the life strip and the four places.

## 5. About and the public record

- **Purpose.** Let a person trust the place: why it exists, who runs it, what it costs, who made what, every decision,
  every version.
- **Users.** Readers, funders, reviewers, anyone who doubts OSOS itself.
- **Data it owns.** `site/about.yml`, `site/vision.yml`, `site/landing.yml` (the landing; changes only when the author names
  it), `site/governance.md`, `site/decisions.md`, `site/roadmap.md`, `site/finances/`, `provenance/`, `site/pages.yml`,
  `site/versions.yml`. Code: `tools/about_page.py`, `vision_page.py`, `landing_home.py`, `finances.py`, `versions_*.py`,
  `dashboard_export.py`.
- **Interfaces.** Reads the records store, Git history and the stored releases (8). Links to the Git host and the editor's
  door. Addresses: `/en/`, `/en/about/`, `/en/vision/`, `/en/decisions/`, `/en/finances/`, `/en/provenance/`,
  `/versions/`, `/en/dashboard/`, `/git/`. JSON: `/api/finances.json`, `/api/status.json`, `/api/vision.json`,
  `/osos-versions.json`.
- **State: built as a page of links.** The About page, vision and landing follow the new vision. The pages behind the links
  keep their older looks; roadmap and status are still two pages; internal ids still show on some of them.
- **Main gaps.** Costs opens with "not measured yet" before any number. No one line on who the maintainer is. Slice 7
  ("About, merged") not started.
- **Owner.** Claude. The landing film inside the landing is Codex's (10).
- **Level 2.** Needed (short): "About, merged".

## 6. Identity, invitations, review and moderation

- **Purpose.** Know who did what without knowing more than needed; let invited people in; make sure nothing a stranger
  writes is public before a person has read it; keep blind review blind.
- **Users.** Everyone who writes; the maintainer as reviewer of the queue.
- **Data it owns.** Private, outside Git: invite links and sessions (`editor/users.local.json`), pen names
  (`editor/pseudonyms.local.json`), the queue of readers' messages, `.privacy-words.txt`. Public: `site/people/*.yml`,
  `site/code-of-conduct.md`. Code: `tools/invite.py`, `editor/auth.py`, `editor/pseudonym.py`, `editor/blind.py`,
  `say/server.py`, `tools/open_queue.py`, `tools/privacy_scan.py`, `tools/people.py`.
- **Interfaces.** The editor (2c) and the records API (7) check invite sessions here. The message service hands approved
  items to the record core. Build and publish (8) run the privacy check. Roles used by all: reader, invited reviewer,
  co-author, maintainer, AI worker (table in `docs/DESIGN-2026-12-16-DATA-AND-API.md` 3.3). Addresses: `/edit/` (invite
  link), `/say` (closed on the live site), `/en/people/`, `/explore/#/me`.
- **State: partial.** Built: invites, pen names, blind projects, roles inside the editor, the message service with limits
  and a queue (running, but the live site does not route to it), the privacy word check on publish. Not built: any
  account a person makes themselves, the public review queue in use, report and remove, the privacy text in English and
  Farsi. The threat model is a draft no person has signed. D-038 keeps public writing closed until a written checklist is
  met; most of its lines are not met (signed threat model, backup off the machine, a public site not served from a home
  connection).
- **Main gaps.** Identity is defined inside the editor, not as one thing the whole system shares. No design for who may
  review a change request on someone else's paper. One maintainer is the whole moderation team.
- **Owner.** Claude. Decisions here are the author's, not an AI's.
- **Level 2.** Needed, and first in line with the workspace: "Identity, roles and the review queue". Inputs:
  `docs/THREAT-MODEL.md`, `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, `docs/DESIGN-2026-12-16-REVIEWERS.md`.

## 7. Records store and API

- **Purpose.** One model and one validated way to read and change every record, so no page keeps its own copy and no
  writer skips the rules.
- **Users.** Every other subsystem; AI workers and the maintainer through the command line; programs through read-only
  JSON and the MCP server.
- **Data it owns.** `schema/record.schema.json` (30 kinds), `schema/rules.yml` (link table, status words, required
  fields), `schema/rules-ledger.yml`; the library `tools/osos_records/` (`loader.py`, `rules.py`, `core.py`, `api.py`,
  `threads.py`); `tools/records.py` (command line); `tools/api.py` (the generated JSON and its privacy filter);
  `mcp/server.py`. The records themselves stay in the files of subsystems 1 to 5.
- **Interfaces.** Reads all data files. Writes `site/decisions.md`, `site/map/graph.yml`, `site/map/ideas.yml` with one
  commit per change and trailers `Record:`, `Change:`, `Made-by:`. Serves `/api/*.json` (generated at build), `/mcp`,
  and, when switched on, `/api/v1/` (read; write as a dry run).
- **State: partial.** Built: schema, rules, loader and check (896 records, 1,327 links, 0 disagreements on 2026-12-17);
  the record core for question, problem, idea and decision, which refuses an AI that sets "accepted"; the generated JSON;
  the MCP server (running). Built but not switched on: the HTTP records API (`deploy/osos-records-api.service` is not
  installed). Not built: one file per record (tickets B1 to B3), an index database, kinds for paper, change request and
  issue finding, writing by anyone but the command line. About 890 records carry no provenance field yet.
- **Main gaps.** The new objects of the workspace have no kind. Records are in English only. Status words still live in
  several files.
- **Owner.** Claude.
- **Level 2.** Exists: `docs/DESIGN-2026-12-16-DATA-AND-API.md`. Needs an addition for the new kinds (contract C5).

## 8. Build, publish and hosting

- **Purpose.** Turn the files in Git into the public site, safely and repeatably; keep every release; keep the history
  public.
- **Users.** The maintainer and AI workers; every reader, without noticing.
- **Data it owns.** `build-sites.sh`, `tools/build_hooks/` (run in file-name order; a failing hook fails the build),
  `publish.sh`, `tools/promote_staging.sh`, `postbuild.py`, `deploy/` (the web server file, service units, backup),
  `shell/` (shared styles, top bar), `reader/` (the page renderer), `explorer/`, `site/map/views.yml` (`doors:` for the
  bar and footer). Output: `site/_build/staging`, then `site/_build/html`, with stored releases.
- **Interfaces.** Everything is built from Git. Addresses it serves itself: `/` (language choice), `/versions/`, `/git/`
  (the Git host, Forgejo), `/llms.txt`, `/nav.json`. Rules other subsystems must follow: build into staging only;
  styles scoped to your own pages; every public page belongs to a door (`tools/doors.py --check`); no internal ids and no
  private words on public pages.
- **State: built.** Full build to staging with a local preview; publish with privacy check, push to the Git host and to
  GitHub, then promote. Running: the site server, the preview, the Git host, the MCP server. A backup runs and is tested,
  on the same disk.
- **Main gaps.** The site is served from a home connection (first item of the threat model). No backup off the machine.
  Three visual languages; slice 3 ("one look") is in progress. A full build is slow, and one build runs at a time.
- **Owner.** Claude, including every release. Codex adds hooks and scoped styles on its branch and never publishes.
- **Level 2.** Needed (short): a description of the build order, the hook rules and the release steps, so that two owners
  can add pages without reading the script.

## 9. Translation and Farsi

- **Purpose.** The same site in Farsi at the same addresses, right to left, with outdated text marked, never silently wrong.
- **Users.** Farsi readers; translators and native-speaker reviewers (none yet).
- **Data it owns.** `locales/fa/LC_MESSAGES/*.po` (191 files), `locales/fa/glossary.csv`, `i18n/`, `reader/src/i18n/fa.json`,
  the `_fa` words inside the data files (`label_fa` in `views.yml`, `case.fa.yml`, the `fa:` blocks of `vision.yml`,
  `landing.yml`, `life-strip.yml`, `paths.yml`). Code: `i18n/i18n.py`, `tools/translate.py`, `check-translations.py`,
  `tools/check_translations_sync.py`. Guide: `docs/TRANSLATING.md`.
- **Interfaces.** Every subsystem that makes a page must give it a Farsi twin or say plainly that it has none. Untranslated
  or outdated segments fall back to English with a notice. Addresses: `/fa/...` mirrors `/en/...`.
- **State: partial.** The pipeline is built. A rough count today: about 7,350 text segments, about 2,160 without a
  translation and about 250 marked outdated. Landing, vision, Learn, People, Problems and Projects have Farsi pages; idea
  and knowledge records, the Git host and Codex's paper pages are English only. All Farsi is an AI draft; no native
  speaker has checked it.
- **Main gaps.** Records have no translation field in use. No review path for a native speaker. Two ways of holding Farsi
  words (PO files and `_fa` keys) with no rule for which to use.
- **Owner.** Claude.
- **Level 2.** Needed (short): one rule for where Farsi words live, and what a new page must provide (contract C8).

## 10. Video

- **Purpose.** Explain an idea in a few minutes; every film has its script, its versions and a way to suggest a change.
- **Users.** Readers who would not read a page; Farsi listeners.
- **Data it owns.** `site/projects/video-explanations/videos.yml` and `scripts/`; `video/` (pipelines, `publish.txt` the
  allow-list of films the live site may serve, `out/` not in Git); the `video` block of `site/landing.yml`. Code:
  `tools/video_pages.py`, `shell/video.css`, `video/pipelines/`.
- **Interfaces.** Learn links to video pages. The landing shows one film chosen in `site/landing.yml`. A script is a text
  with versions, so it could be edited in the workspace (2c) later. Addresses: `/en/video/`, `/en/video/<id>/`. JSON:
  `/api/videos.json`.
- **State: partial.** 13 video records, video pages built, nine films on the allow-list, all AI drafts no person has
  watched to the end on record. The English landing film is version 4 by Codex; the Farsi one is version 3. The propaganda
  series are listening previews with placeholder pictures.
- **Main gaps.** No person's review recorded for any film. Farsi voice quality. "Suggest a change" on a script does not
  send.
- **Owner.** Codex for the landing film and its script; Claude for video pages, the allow-list and the other series.
- **Level 2.** `docs/DESIGN-2026-12-12-VIDEO-PAGE.md` exists for the pages. Needed from Codex: one page on the landing
  film (what it must say, its versions, how a new version is handed over).

## The core objects: where each is stored today

Moved here from level 0, which names the objects and how they relate.

| Object | Stored today as | State |
|---|---|---|
| Person / pen name | `site/people/*.yml` (1 public person); pen names in a private file outside Git | built |
| Idea | record, kind `idea` (70) | built |
| Claim | record, kind `claim` (140) | built for reading |
| Evidence | a link (`supports`, `cites`, `tested`) to a work, a fact or a study; not a kind of its own | built |
| Question | record, kind `question` (30); questions with answers in `site/qa/` | built |
| Problem | record plus `site/problems/<id>.yml` (7 pages) | built |
| Project | record, kind `project` (25); `site/projects/<slug>/`; one repository each | built |
| Paper | Markdown files in the project; `paper.yml` on Codex's branch; not a record kind | partial |
| Version | a Git commit; a named version in the editor; a stored release of the whole site | built |
| Change request with claims | nothing yet | designed (level 2, paper workspace) |
| Issue finding | in the editor a thread of type `error`; no public form | partial |
| Decision | record, kind `decision` (42) | built |

**The platform under its own process** (level 0, section 3). Built: the platform is a project with a public repository,
its decisions, costs, provenance and versions are public pages. Not built: any way for a person without an invite to
raise an issue or propose a change on it; sign-up on the Git host is off and the message service is closed on the live
site. This is subsystem 6's gap, and it applies to OSOS itself as much as to papers.

---

## Shared interfaces: the contracts two owners must agree on

Each needs a written "agreed" or an amendment from Codex in the coordination log before either side builds on it.
C1 to C3 were proposed in the log entry EDITOR-02 and are not yet answered.

| # | Contract | Between | Proposed shape | State |
|---|---|---|---|---|
| C1 | **Paper activity file** | workspace (Claude writes) and reading page (Codex reads) | One JSON per paper, written at build and by the editor: `/api/papers/<slug>/activity.json` with `open_issues`, `open_questions`, `open_change_requests`, `versions`, `last_change` (day only), `edit_url`, `propose_url`. Counts only: no names, no thread text | proposed |
| C2 | **Section anchors** | both | Every heading of a paper has a stable id taken from the manuscript's own label, the same in the reading page, the editor and the PDF, so an issue finding can point at `/en/papers/<slug>/#<id>` | proposed |
| C3 | **The entry buttons** | reading page (Codex) to workspace (Claude) | The reading page shows "Edit" (invited people) and "Propose a change" and "Report an issue" (when open), with targets from C1. When writing is closed the page says so in one line and offers no dead button | proposed |
| C4 | **Doors and routes** | Codex's pages and the top bar | Codex only extends the Research `match` list in `site/map/views.yml` and adds one row each in `site/map/graph.yml` `projects:` and `site/map/projects-view.yml`. Claude does not edit project rows while Codex's task is open. A new route gets a row in `docs/PAGE-MAP.md` | agreed (PAPERS-01) |
| C5 | **Paper metadata** | Codex's `paper.yml` and the records store | `site/projects/<slug>/paper.yml` is the one description of a paper (title, type, status, source, questions). The store reads it as it is. New kinds `paper`, `change-request`, `issue-finding` are added to the schema by Claude, with Codex reviewing the fields the reading page needs | proposed here |
| C6 | **Build hooks and styles** | both | One hook per owner area, named to run after the hooks it depends on; styles scoped to a class prefix (`rp-` for papers); no edits to shared `shell/*.css` by Codex; a failing hook fails the build | agreed (PAPERS-01) |
| C7 | **Honesty lines** | both | One wording, "AI draft, not reviewed by a person", from one shared place; a paper's `status` never names a degree or a place that could identify a pen-named author; no internal ids on public pages | partly agreed; the shared place is not built |
| C8 | **Farsi** | both | A new public page either has a `/fa/` twin or is listed as English only in one file the language switch reads, so the switch never leads to a missing page | proposed here |
| C9 | **Landing film** | Codex (film, script) and Claude (landing) | Codex changes only the `video` block of `site/landing.yml` and `video/publish.txt`, and says so in the log first; Claude changes the other blocks and does the same | agreed (PAPERS-01) |
| C10 | **Questions** | Codex's questions pages and the Q and A records | `/en/questions/` and existing answers keep their addresses; a question links to papers and a paper to questions from one source (`paper.yml` `questions:`), not typed twice | agreed in the log; one source is proposed here |
| C11 | **Release** | both | Codex hands over a commit range marked READY; Claude reviews, merges, builds and publishes; READY is never permission to publish | agreed (PROTOCOL.md) |
| C12 | **Mockups (level 3)** | Codex makes, Claude checks | Images in `dev/shots/<date>/mockups/`, invented text only, each at 375 and 1366 wide, one Farsi right-to-left version of each key screen; the level 2 document is the reference when image and text differ | proposed (SYSDESIGN-01) |

## The order to write the level 2 documents

| Order | Document | Writer | Why now |
|---|---|---|---|
| 1 | Paper workspace (2c) | Claude | In progress; it defines the new objects |
| 2 | Paper reading page (2b) | Codex | The other half of C1 to C3; the two should be reviewed together |
| 3 | Identity, roles and the review queue (6) | Claude | Every "open" button in 1 and 2 depends on it; holds the author's hardest decisions |
| 4 | Records: the new kinds (addition to 7) | Claude | Fixes the data shapes of 1 to 3 before anything is built |
| 5 | Research, merged: one page per study (2a) | Claude | Needs 1 and 2 to know what a study page links to |
| 6 | Learn, merged (1) | Claude | The largest merge; independent of papers |
| 7 | Ideas (3) and Problems update (4) | Claude | Short; the actions depend on 3 |
| 8 | About, merged (5); build and release (8); Farsi rule (9) | Claude | Short, mostly description |
| 9 | Landing film (10) | Codex | Independent; any time |

Level 3 mockups follow each document: first the paper reading page, the workspace's paper view and text view with comments,
and the change request with claims.

## Open questions for the author (level 1)

1. Do you agree with the owners above, in particular Codex for the paper reading pages and Claude for the workspace
   behind "Edit"?
2. The plain "wiki page" of a paper: a topic in Learn, or a tab on the reading page?
3. Identity before or after the workspace build? I propose the design before, the build in step with it.
4. May the records API be switched on for reading on the live site, so that C1 can be served from it later?
