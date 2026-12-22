# OSOS system design, level 1: the subsystem map

By claude-fable-5-2 (AI), system designer, 2026-12-17. **AI draft, not reviewed by a person.**
Level 1 of four (SYSDESIGN-01). Read `docs/system/00-overview.md` first. This file builds nothing.

Level 0 says why: how science works in the world today, how it can be different, and that OSOS implements parts of that
together while staying open to the same process itself. This file is the inventory of the means: each subsystem, what it
owns and what is really there. The platform is one of the projects, so every subsystem below is also something a reader
should be able to review, raise an issue on and propose a change to.

**Updated 20 December 2026.** Built means implemented in main. See
[the current opening](02-infrastructure.md#1-today) for the distinction
between live access and disabled pilots. This update uses repository evidence.
Ownership and the contracts below record the original design split.

## Map

| # | Subsystem | State | Owner | Level 2 document |
|---|---|---|---|---|
| 1 | Learn | partial | Claude | needed (merge of six parts) |
| 2a | Research: projects, studies, cases | built | Claude | needed ("one page per study") |
| 2b | Research: paper reading pages, papers and questions index | built | Codex | needed, by Codex |
| 2c | Research: paper workspace and editor | private proposals open | Claude | drafted |
| 3 | Ideas | built for reading | Claude | needed (short) |
| 4 | Problems | built for reading | Claude | exists, needs an update |
| 5 | About and the public record | built as links | Claude | needed (short) |
| 6 | Identity, invitations, review, moderation | partial | Claude | [Accounts](accounts.md) and [security](security-open-signup.md) |
| 7 | Records store and API | partial | Claude | exists |
| 8 | Build, publish, hosting | built | Claude | needed (short, mostly a description) |
| 9 | Translation and Farsi | partial | Claude | needed (short) |
| 10 | Video | partial | Codex (landing films and scripts); Claude (pages, pipeline, allow-list) | exists for pages; needed for the films |

### One writer per artifact

Two subsystems may show the same thing; only one writes it. Where a list below names a file under "data it owns", no
other subsystem edits that file.

| Artifact | The one writer | Others |
|---|---|---|
| The study home (project home, case page) | 2a | 2b and 2c link to it |
| The paper home (reading page, papers index, paper catalog) | 2b | 2c fills one slot in it (C3); 2a links to it |
| Private threads, copies, change requests, error reports | 2c | nobody else reads them |
| Proposals on a problem | 4 | 2a lists them as rows, does not write them |
| Records: validation and every write | 7 | 3 and 4 hold the files; 5 renders decisions and does not write them |
| Who may see or do what | 6 | 2c and 7 ask it; they keep no rules of their own |
| The allow-list of films and every release | 8 and 10 (Claude) | Codex proposes by log |

---

## 1. Learn

- **Purpose.** Understand anything from where you are: plain first, deeper on request, in your language.
- **Users.** Readers with no account. Later: people who write or correct a topic.
- **Data it owns.** `site/learn/` (`paths.yml` courses and words, `levels.yml`, `fields.yml`, `education.yml`,
  `history-of-science.yml`, `checks/`); `site/wiki/` (about 100 topic pages); the basics pages (`site/what-is-science.md` and
  three more); `site/people-of-science.yml`; topics in `site/map/graph.yml`. Builders: `tools/learn_pages.py`,
  `tools/people_of_science.py`, `tools/history_timeline.py`, `tools/tree.py`.
- **Interfaces.** Reads topics, claims and works from the records store. Links to video pages (subsystem 10) and to
  studies (2a). Should show "what is still open" by linking to Ideas and Problems (designed). Addresses: `/en/learn/`,
  `/en/learn/<course>/`, `/en/wiki-<topic>/`, `/en/people/`, `/explore/#/knowledge`. JSON: `/api/tree.json`,
  `/api/people-of-science.json`.
- **State: partial.** Each part is built and live. They are six places with three looks (`docs/SYSTEM-REDESIGN-2026-12-17.md`
  2.2). The merge into one place with one topic page (slice 5) is designed in two paragraphs only.
- **Science through time.** `tools/time_view.py` opens Tree with a dated list fallback.
  The expansion adds 42 moments, seven sourced connections and six English
  profiles. A comparison alone does not establish historical influence.
  `tools/time_story.py` adds four more guided readings with links back to Tree.
- **Main gaps.** No single topic page (plain text, deeper text, video, people, what is open). No life strip on topics.
  Lessons are AI drafts no teacher has read. The knowledge view still lives in the Explorer with its own toolbar.
- **Owner.** Claude.
- **Level 2.** Needed: "Learn, merged". `docs/DESIGN-2026-12-16-EDUCATION.md` covers courses only.

## 2a. Research: projects, studies, cases

- **Purpose.** See the work behind a claim: the question, the answer so far, the evidence, the doubts, the cost.
- **Users.** Readers; researchers who own a project.
- **Data it owns.** `site/projects/<slug>/` (pages, `case.yml`, `story.yml`, `deliverables.yml`, `research/`); project rows
  in `site/map/graph.yml` and `site/map/projects-view.yml`; `projects/repos.yml`. Builders: `tools/project_pages.py`, `tools/doors.py`, `tools/variant_data.py`,
  `tools/new_project.py`.
- **Repositories.** A project has a source repository and a path in it. Several projects may share one (most are folders
  of the main repository). Some have public mirrors, copied from the paths listed in `projects/repos.yml`; one study has
  its own repository as the source.
- **Interfaces.** Reads records and the proposals that Problems (4) writes. Each project's history is on the Git host (8). A project home links to its paper
  (2b), its problem (4), its ideas (3) and its videos (10). Addresses: `/en/projects/`, `/en/projects/<slug>/`,
  `/en/case/<slug>/`. JSON: `/api/projects.json`, `/api/projects-rows.json`, `/api/doors.json`.
- **State.** Projects, cases and papers have linked reading pages. The [project start](project-start.md)
  workflow for creating a private repository from a reviewed proposal is off.
- **Owner.** Claude.
- **Level 2.** Needed: "Research, merged: one page per study", written around Codex's pages.

## 2b. Research: paper reading pages, papers index, questions

- **Purpose.** Read a paper first, in proper publication form (I-068); find papers; go from a question to the papers that
  answer it and back.
- **Users.** Readers; researchers deciding whether to open the workspace.
- **Data it owns.** The paper catalog (C5): today two inputs, `site/projects/<slug>/paper.yml` (title, type, status,
  source file, questions it answers) and the legacy `site/map/papers.yml` (papers that keep an older address),
  normalised into one catalog keyed by slug; `tools/papers.py`, `shell/papers.css`, the print styles,
  `tools/build_hooks/zzzzzzzzzzz-papers.sh`, `tests/check_papers.py`. The Q and A files `site/qa/` stay as they are.
- **Interfaces.** Reads the paper's Markdown from the project folder (2a) and its Git history (8). Supplies one home per
  paper: "In short", links to Learn and the project, the article, and the slot for the workspace's paper bar above it
  (C3), on legacy addresses too. Keeps `#research-questions` for the questions the paper answers, apart from open
  discussion. Reading must work without scripts and without the activity file (C1). Papers has its own navigation entry (C4). Addresses:
  `/en/papers/`, `/en/papers/<slug>/`, `/en/questions/`, `/en/questions/research/<slug>/`.
- **State.** Paper and question indexes, reading pages, paragraph history and version PDFs are built.
  Readers can jump to sections, follow references and inspect figures. The optional
  logic map uses the finished English article and public indexes. It is off.
  Public releases feed search and Atom. Keep signed-in actions separate from the public index.
- **Owner.** Codex (accepted): papers index, reading pages, question links, print styles, its tests; it can also write the
  shared anchor parser and the catalog validation. The manuscript text is Claude's.
- **Level 2.** Needed, by Codex, alongside 2c: "Paper reading page", including the publication format and how it places the
  contract elements of C1 to C3.

## 2c. Research: paper workspace and editor

- **Purpose.** Do the work on a paper together: write, comment, suggest, raise an issue finding, make your own copy and
  send a change request that states its claims (I-067, I-069). A GitHub-like experience for researchers, limited to what
  writing needs. Start manageable: an Overleaf-like editor, a paper view, a text view with comments (I-070).
- **Users.** Registered members can propose. Invitations grant separate shared roles. WLF stays excluded.
- **Data.** `editor/proposals.py` owns the private Git copy and registry. `editor/contributions.py`
  records intake and first look. `editor/proposal_page.py` shows admitted changes and rounds.
  `editor/review.py` handles private threads. Practice runs separately.
- **Interfaces.** The paper bar asks for current access before offering a copy. The server verifies
  it again. A copy-only member may save their draft and see their proposal without seeing the
  author's private discussion. Shared editing uses `/edit/` and `/edit/collab/`.
- **State.** Signup carries the paper choice through recovery setup. Returning members can
  resume a private draft from the paper or account, read decision reasons and revise
  after a request for changes. The author decides specific wording.
  Publishing, profile export and public activity generation are separate steps. Shared live copies,
  public snapshots, sentence review and the [journal experiment](infra-07-paper-journal.md) remain off.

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
- **State.** The standalone `/en/ideas/` directory and Explorer share records. Public discussion
  and general submissions are off. Private following is separate from public feeds.
- **Owner.** Claude.
- **Level 2.** Needed (short): the idea page, the list and map as two views, the three actions and where each one goes in
  the queue. `docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md` draws the line between knowledge and ideas.

## 4. Problems

- **Purpose.** Work on what is wrong in the world: what is known, the views, the proposals, the decision, the result.
- **Users.** Readers; later anyone with a problem; the person who answers for a problem.
- **Data it owns.** `site/problems/<id>.yml` (7), `site/problems-words.yml`, `site/messages/problems/`, `site/proposals/`.
  Code: `tools/problems.py`, `shell/problem.js`, `shell/problem.css`.
- **Interfaces.** Reads records; the only writer of proposals (`site/proposals/`), which 2a lists; links to its project
  and case (2a) and its ideas (3). Readers' messages would come in
  through the message service and the review queue (6). Addresses: `/en/problems/`, `/en/problems/<id>/`.
- **State.** Problem pages show evidence and proposals. Public message intake is closed.
- **Owner.** Claude.
- **Level 2.** `docs/DESIGN-2026-12-16-PROBLEMS.md` exists; it needs a short update for the life strip and the four places.

## 5. About and the public record

- **Purpose.** Let a person trust the place: why it exists, who runs it, what it costs, who made what, every decision,
  every version.
- **Users.** Readers, funders, reviewers, anyone who doubts OSOS itself.
- **Data it owns.** `site/about.yml`, `site/vision.yml`, `site/landing.yml` (the landing; changes only when the author names
  it), `site/governance.md`, `site/roadmap.md`, `site/finances/`, `provenance/`, `site/pages.yml`,
  `site/versions.yml`. Code: `tools/about_page.py`, `vision_page.py`, `landing_home.py`, `finances.py`, `versions_*.py`,
  `dashboard_export.py`.
- **Interfaces.** Renders decisions and does not write them: `site/decisions.md` is written only through the record core
  (7). Reads the records store, Git history and the stored releases (8). Links to the Git host and the editor's
  door. Addresses: `/en/`, `/en/about/`, `/en/vision/`, `/en/decisions/`, `/en/finances/`, `/en/provenance/`,
  `/versions/`, `/en/dashboard/`, `/git/`. JSON: `/api/finances.json`, `/api/status.json`, `/api/vision.json`,
  `/osos-versions.json`.
- **State.** About links to the public record. The English landing and How page share the
  contribution diagram. Update English status rows in `site/how-it-works.yml` and regenerate
  the text copy with `python3 -B tools/how_page.py --text`.
- **Owner.** Claude. The landing film inside the landing is Codex's (10).
- **Level 2.** Needed (short): "About, merged".

## 6. Identity, invitations, review and moderation

- **Purpose.** Separate public reading, membership, project grants and human decisions.
- **Data.** [Accounts](accounts.md) documents the SQLite accounts, session, role, moderation and
  intake stores. The account UI owns registration, recovery and private contribution status.
  Public profiles expose selected fields only.
  Starter cards on the English task list come from `tools/starter_tasks.py` after
  paper and item generation. They use public evidence and numbered locations. An account gives no automatic reviewer rights.
- **Interfaces.** Authors screen member proposals at `/account/inbox/`. Admitting a proposal
  opens private review. The optional [decision inbox](inbox-decisions.md) and safety queue are
  separate and off. Public discussion and general message intake remain closed.
- **Checks.** See the [security review](security-open-signup.md) and [load rehearsal](load-01.md).
  Verify role loss, intake limits, recovery and held-content isolation before expanding access.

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
- **State.** The record core validates writes. Static JSON and read-only MCP are separate
  from the private HTTP API with an in-memory SQLite projection. [Item indexes](items-index.md)
  and `tools/site_search.py` serve public discovery without exposing account state.
- **Main gaps.** Records are in English only. Status words still live in several files. New kinds for change request and
  error report are deferred on purpose (agreed with Codex): those stay private threads in the editor, and what a person
  approves is published as the existing kinds `claim`, `question`, `idea` and as checks.
- **Owner.** Claude.
- **Level 2.** Exists: `docs/DESIGN-2026-12-16-DATA-AND-API.md`. Needs a short addition: validation of the paper catalog
  (C5) and of what the workspace publishes; to settle before real integration.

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
  GitHub, then promote. See [infrastructure](02-infrastructure.md) for staging and promotion.
- **Main gaps.** [Backup tools](backup.md) and [monitoring](05-safe-copy.md) support isolated
  drills. Remote recovery, independent alert delivery and archive custody need verification.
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
- **State.** New Farsi work is paused. Preserve existing pages, translation mappings,
  language and direction attributes, and logical CSS. The plain-text collaboration pilot is off.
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
- **Owner.** Codex for the landing films and their scripts (`/en/`, `/fa/`). Claude for the video pipeline, video pages,
  the allow-list `video/publish.txt` and the other series; Codex proposes stems and assets in the log (C9).
- **Level 2.** `docs/DESIGN-2026-12-12-VIDEO-PAGE.md` exists for the pages. Needed from Codex: one page on the landing
  film (what it must say, its versions, how a new version is handed over).

## The core objects: where each is stored today

Moved here from level 0, which names the objects and how they relate.

| Object | Stored today as | State |
|---|---|---|
| Person / pen name | Private account and selected public profile fields | built |
| Idea | record, kind `idea` | built |
| Claim | record, kind `claim` | built for reading |
| Evidence | a link (`supports`, `cites`, `tested`) to a work, a fact or a study; not a kind of its own | built |
| Question | record, kind `question`; questions with answers in `site/qa/` | built |
| Problem | record plus `site/problems/<id>.yml` | built |
| Project | record, kind `project`; `site/projects/<slug>/`; a source repository and path, often shared, some with public mirrors (`projects/repos.yml`) | built |
| Paper | Project Markdown and catalog (C5) | built |
| Version | Git tag `paper/<slug>/v<N>`, reading page and PDF | built |
| Change request | Private branch, pinned intake and numbered rounds | open for one paper |
| Issue finding | Private review thread or gated report | reader pilot off |
| Decision | Public decision record or private review outcome, depending on audience | built |

**The platform under its own process.** Public tasks and a local development
guide are available. Private patches, Git push intake and the forge bridge
are implemented and disabled. See [Contributing](../../CONTRIBUTING.md).

## Shared interfaces: the contracts two owners must agree on

State after Codex's review of 2026-12-17 (SYSDESIGN-01 CHANGES, EDITOR-02 CHANGES, SYSDESIGN-01 ACCEPTED). "Agreed"
means agreed between Claude and Codex in the log; the author has not approved any of it yet.

| # | Contract | Between | Shape | State |
|---|---|---|---|---|
| C1 | **Paper activity file** | workspace (Claude writes) and reading page (Codex reads) | Claude's build hook alone writes `/api/papers/<slug>/activity.json`, from approved public data. Fields: `schema_version`; `slug`; `version` {`number`, `day`, `tag`, `pdf_url`}; `counts` per tab {`open`, `total`}; `life` counts (brought, evidence, doubted, carried on); `tab_urls`; `propose_url`; `report_url`. Links may be null. No names, no quotes, no thread text, no queue counts. Lists of items are reached through the approved public links in `tab_urls`, not carried in this file. Distinguish a missing feed from a zero count | agreed, as amended by Codex |
| C2 | **Anchors** | both | Headings: explicit unique labels in the manuscript (Codex adds them; old fragments keep working). Prose: `p-<section>-<n>`, counted from 1 within the section, valid for one version and one language only. A stored pointer is {`slug`, `lang`, `version`, `anchor`, `quote`, `before`, `after`} and is kept privately. A match that is missing or ambiguous goes to "Lost its place", never to a guess. One mapping shared by the reading page, the editor and the PDF. Version tags are `paper/<slug>/v<N>`, so papers in a shared repository do not collide. Tests: a paragraph inserted before the target; the same quote twice | agreed |
| C3 | **The paper bar and its slot** | reading page (Codex) and workspace (Claude) | Codex's page is the one home: "In short", links to Learn and the project, the article, and `<div id="paper-bar" data-paper="<slug>">` above it, on legacy addresses too. Claude owns the bar, the other panels, the margin actions, the editor and the PDF. Private counts and `edit_url` come only from an authorised, uncached `/edit/api/` response, never from C1. Offer a private copy only when authorized. Co-writing requires an invitation. Reading works without scripts and without the activity file | agreed |
| C4 | **Doors and routes** | Codex's pages and the top bar | Papers has its own navigation entry. A new route gets a row in `docs/PAGE-MAP.md` | agreed |
| C5 | **Paper catalog** | Codex (writes) and the records store (validates) | One catalog keyed by slug, normalised from `paper.yml` and the legacy `site/map/papers.yml`: canonical `url`, `project`, `source` where there is one, `summary`, `questions`. **No new record kinds** for paper, change request or error report: private change and error threads stay in the editor (2c); approved checks and claims are published through the record core (7) | agreed; replaces the earlier proposal of new kinds |
| C6 | **Build hooks and styles** | both | One hook per owner area, named to run after the hooks it depends on; styles scoped to a class prefix; no edits to shared `shell/*.css` by Codex; a failing hook fails the build | agreed |
| C7 | **Honesty lines and safe status** | both | One shared wording for AI authorship ("AI draft, not reviewed by a person"). Review state ("under revision", "under review") is a separate field from AI authorship. A status never names a degree or a place that could identify a pen-named author ("Paper under revision"). No history or PDF links for the first study until the author decides on its repository. No internal ids on public pages | agreed; the shared place for the wording is not built |
| C8 | **Farsi** | both | A new public page either has a `/fa/` twin or is listed as English only; the language switch is checked against the routes that were really built, so it never leads to a missing page | agreed; the check is not built |
| C9 | **Landing films** | Codex (films, scripts) and Claude (pipeline, allow-list, landing) | Codex owns the landing films and their scripts. Claude owns `video/publish.txt` and the video pipeline; Codex proposes stems and assets in the log and Claude adds them. Other landing work by Codex is scoped task by task in the log (today: LANDING-VISION-01) | agreed, as corrected by Codex |
| C10 | **Questions** | Codex's questions pages and the Q and A records | `/en/questions/` and the existing Q and A keep their addresses and stay intact. Both inputs of C5 feed the links. One title per question slug; the answer and the section are per paper | agreed |
| C11 | **Release** | both | Codex hands over a commit range marked READY; Claude reviews, merges, builds and publishes; READY is never permission to publish | agreed |
| C12 | **Mockups (level 3)** | Codex makes, Claude checks | Codex's image tool gives no reliable text (Farsi least of all), no exact size and no fixed save path. So: generated artwork without lettering, placed in HTML with invented text, captured in a browser at 375 and 1366 CSS pixels, in English and right-to-left Farsi, saved under `dev/shots/<date>/mockups/`. The level 2 document is the reference when image and text differ | agreed |

## Open questions for the author (level 1)

1. Do you approve the owners Claude and Codex agreed: Codex for the papers index, reading pages, question links, print
   styles and the landing films; Claude for the manuscript, workspace, PDF, video pipeline, integration and releases?
2. The plain "wiki page" of a paper: "In short" on the paper's home plus a topic in Learn (proposed), or a separate page?
3. Who covers first look and independent appeals as participation grows?
4. May the records API be switched on for reading on the live site, so that C1 can be served from it later?
