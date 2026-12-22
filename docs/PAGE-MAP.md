# Page map: where content goes

AI draft (claude-fable-5-2, 2026-12-16), not reviewed by a person.

Read this before you add or move any content. It exists because content was put on the wrong page more than once. The last
time (2026-12-16): the author described the first problem OSOS works on, and it was added as a block on the landing page.
The author: "not the first problem in landing page, that is in the problems page... fix this from the future too".

## The three rules

1. **Content has a kind, and each kind has one home.** A problem goes to the problems page, an idea to Ideas, a project to its
   project home, a video to its video page, a decision to the decisions record. Find the kind first, then the page (section 3).
2. **The landing page changes only when the author names it, and only the part named.** "Put this on the landing", "change the
   vision line" name it. "The first problem OSOS works on is..." does not: that is a problem. If the author does not name a
   page, the kind decides, never the landing.
3. **Other pages link, they do not copy.** The record lives once, in its data file. A second page may link to it, and the
   landing may link to it only if the author asks for that link.

If no page fits, do not pick the nearest or the most visible one. Save the content as a record (site/map/graph.yml) or ask the
author one question: "which page?".

## 1. The pages

| Page (address) | Its one job | Belongs there | Data, builder | Must NOT go there |
|---|---|---|---|---|
| **Landing** `/en/`, `/fa/` | Introduce Open Science and what readers can check and correct | See section 2: a fixed list of blocks | `site/landing.yml` (`home`; its `video` and `schools` are read by `tools/landing.py` and `tools/vision_page.py`), `tools/landing_home.py`, `shell/landing-home.css` (the Landing V3 files are kept only as the stale fallback shell) | Any single problem, idea, project, video series, decision, news, status, counts, lists of parts |
| **Vision** `/en/vision/`, `/fa/vision/` | The world OSOS wants, in a minute: the points of the vision, each as an end state | Per point: the world today, the world we want, one quiet "how we get there" line, one honest line of what exists today; how to take part. The vision sentence itself is the objective record, shared with the landing | `site/vision.yml` (the vision sentence is typed there since 2026-12-17; the older wording is history in `site/vision-2026-12-16.yml`), `tools/vision_page.py`, `shell/vision.css`, `shell/vision-draft.css` (`site/vision.md` and its PO file are written by `vision_page.py --text`) | Implementation ideas as headings (they are Ideas). AI process rules, record ids, status lists. A point the vision sentence does not have |
| **Roadmap** `/en/roadmap/` | Follow work on OSOS | Milestone dates and completion, the current ISO week in UTC by status, owners and open bugs. Static area and type filters include matching counts and keep the same timeline scale. Enter from How OSOS works under Where to read it or the Code footer outside the landing. | `tools/build_hooks/roadmap.sh` runs `roadmap.py` over the English overview. `shell/roadmap.css`, `docs/board/inventory.yml` and Forgejo numbers from `docs/board/issues.yml`. Run board sync apply and export before release. New rows link to issue search until exported. | Live writes, internal task IDs, credentials and GitHub API calls. The Farsi overview stays separate. |
| **How it works** `/en/how-it-works/`, `/fa/how-it-works/` | Explain corrections, open methods and Git at `#method`, linked from About, then the open design | What open science means in the author's definition; how people and open questions feed projects, how proposed changes reach review and release, and how results raise new questions; free pen-name sign-up without email, the first-week limit of 5 proposals, comments or replies per day in total, private copies of the released Open science paper, first look, numbered revision rounds, invitation-only co-writing and disabled pilots; **the system, part by part** (since 2026-12-18 this page is the system design page for readers: the seven kinds of infrastructure and the technical layer, per part what it does for a person, what it runs on today, what is missing, in plain words from `docs/system/02-infrastructure.md` and `03-infrastructure-kinds.md`, with links to the four design documents); where to read the design, the weekly roadmap (English), the decisions and the code, and how to raise an issue or propose a change today; "make it better together". Plain first, deeper on request | `site/how-it-works.yml`, `tools/how_page.py` (the landing shares its ordered list and `shell/how-system.css` in English), hook `tools/build_hooks/how-page.sh`, `shell/how.css` (`how_page.py --text` updates the English text copy and preserves the paused translation catalogue) | The design documents themselves (they stay in `docs/system/`, linked). Internal ids. The vision (Vision page) and the governance rules (`/en/governance/`). A state typed as built when it is not: check `docs/system/01-subsystems.md`. The older content of this address (principles, levels grid, planned workflow, MCP set-up) is history in Git since 2026-12-17 |
| **Search** `/en/search/`, `/fa/search/` | Find public material | Released pages and public feed entries | `tools/site_search.py`, `tools/search_shards.py` | Private copies, held reports, account data, drafts |
| **Questions** `/en/questions/`, `/en/questions/research/<slug>/` | Find a question by what it asks about | Existing Q&A and paper links | `site/qa/`, `tools/papers.py`, `tools/build_hooks/browse_previews.py` | Proposal threads |
| **Contribute** `/en/contribute/`, `/en/contribute/review/` | Explain available actions | Paper copy entry, review guidance and links to tasks. Applications and practice at `/account/reviewers/` are off | `site/contribute.yml`, `tools/contribute_page.py` | Promises of open comments, reports or offers |
| **Developer tasks** `/en/contribute/code/`, `/en/contribute/tasks/`, `/en/contribute/tasks/send/` | Reproduce an issue locally | English starter cards link to public evidence and numbered passages. Setup, task list and patch preparation | `tools/starter_tasks.py`, `tools/tasks.py`, `CONTRIBUTING.md` | Patch upload or push instructions presented as live |
| **Account** `/account/signup/`, `/account/` | Register, recover access and check contributions | Pen name, recovery codes, return to the chosen paper, saved copies and decisions. Notifications are off | `editor/account_ui.py`, `editor/accounts.py` | Shared editing grants implied by signup |
| **First look** `/account/inbox/` | Screen held submissions | Paper-author admission or dismissal | `editor/contributions.py` | Decisions about individual words or the optional review inbox |
| **Editor** `/edit/` | Work on a private copy or a granted manuscript | Saved edits, private proposal rounds, decisions | `editor/proposals.py`, `editor/proposal_page.py` | WLF collaboration, public copies or public review threads |
| **Problems** `/en/problems/`, `/en/problems/<id>/` | What is wrong or unknown in the world or the research, and what answers it | One file per problem: plain words, facts with sources, owner, stage, proposals, the case it belongs to. Four open science problems come first. World problems follow by area. Project problems appear on the project home under What this needs | `site/problems/<id>.yml`, `site/messages/problems/`, `tools/problems.py`, `tools/build_hooks/browse_previews.py`, `shell/problem.js/css` | Bugs of the site or code (dev workbench). The platform's problems mixed in with the world's. Ideas for features. The story of a study (case page) |
| **Projects** `/en/projects/` | Find a project by what it works on | Public projects grouped by linked problem or idea. The full finder includes proposals | `site/map/graph.yml` (projects), `site/map/projects-view.yml`, `tools/project_pages.py index`, `tools/build_hooks/browse_previews.py`, `shell/projects.js` | Text about one project. Hand-written rows. Problems or ideas as rows |
| **Papers** `/en/papers/`, `/fa/papers/`, `/{en,fa}/papers/<slug>/` | Academic view of research projects, with links to the questions each paper addresses | Section navigation, references, figure viewing and a return link for existing copies. The optional logic map is off. Link existing manuscripts in `site/map/papers.yml` or add a project’s `paper.yml` and manuscript. Questions live under `/en/questions/` alongside existing Q&A. | `tools/papers.py`, `shell/papers.css`, `site/projects/<slug>/paper.yml` | Duplicated manuscripts, replacement project homes, or claims that an open question is resolved |
| **Project home** `/en/projects/<slug>/` | One project: its doors (read, case, paper, data, method, costs...) and what it connects to | Overview, proposal, method, data, deliverables, research notes of that project | `site/projects/<slug>/*.md`, `deliverables.yml`, `story.yml`; `tools/doors.py`, `tools/project_pages.py homes` | Another project's content. Platform-wide rules. The problem statement itself (link to the problem) |
| **Case pages** `/en/case/`, `/en/case/<slug>/` | One real study told in short parts, plain first | The question, the story steps, figures, the paper's blocks | `site/projects/<slug>/case.yml` (`case.fa.yml`), `tools/variant_data.py --case-pages`, `shell/case.html/js`, check: `tools/check_case.py` | The general problem (problems page). Explaining OSOS. Video scripts |
| **Video pages** `/en/video/`, `/en/video/<id>/` | One video: watch it, read its text scene by scene, suggest a change, see its versions | Videos, series, scripts, rejected versions, the pipeline | `site/projects/video-explanations/videos.yml`, its `scripts/`, `video/`, `tools/video_pages.py`, `shell/video.css` | The facts research behind a series (project `research/`). The topic's problem statement |
| **Versions** `/versions/`, `/versions/compare/` | Every stored version of every main page; try, compare, history | Only what Git and the stored releases say | `site/pages.yml`, `site/versions.yml`, `site/versions-words.yml`, `tools/versions_page.py`, `versions_compare.py`, `versions_history.py` | Hand-written notes, decisions, plans |
| **Dashboard** `/en/dashboard/` (read-only) | What waits for the steward, what was decided | Only fields on the allow-list of the export | `dev/options.yml`, `tools/dashboard_export.py`. The working tool is local: `dashboard/` | Public content of any kind. Anything not on the allow-list |
| **People / profile** `/en/people/`, `/en/people/<handle>/` | Who is here and what each person brought | Public members and credited work at `#members`. Historical profiles and the timeline at `#science` | `site/people/<id>.yml`, `tools/people.py`, `tools/people_index.py`, `tools/people_pages.py`, `site/people-of-science.yml`, `site/map/views.yml` (profile), `explorer/src/Profile.tsx` | Text not tied to a person. Content typed into the profile instead of into a record |
| **Platform: OSOS as a project** `/explore/#/osos`, home `/en/projects/osos/` | OSOS itself as one project among the others, from the reason it exists down to what is built, and what it still has to solve | Vision, principles, decisions, features, requirements, stories, infrastructures, things tried, status. **Its own open problems and questions, and its design research** (what it read to design itself): every record with `subject: platform` (`docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md`) | `site/map/vision.yml`, `principles.yml`, `features.yml`, `stories.yml`, `infrastructures.yml`, `site/projects/osos/` (and `osos-ideas/`) `research/`, `graph.yml` records of scope `osos`, `views.yml` (`ladder`), `explorer/src/Ladder.tsx`, `Status.tsx` | Research content about the world (propaganda, WLF, cognitive load). Ideas not about the platform |
| **Education** `/en/learn/`, `/fa/learn/`, `/en/learn/level/<id>/`, `/en/learn/subject/<id>/`, `/en/learn/<course>/` | Learn by question, by subject or by level: 4 levels, 15 subjects, courses of lessons (read, watch), questions to check yourself, move on. Every platform, level, subject and course shows the idea, the objectives and the implementation (state and counts computed from the data) | `site/learn/paths.yml` (courses: `field`, `levels`, `objectives`, lessons; the words of all pages en and fa), `education.yml` (platform idea and objectives), `levels.yml`, `fields.yml` (idea, objectives, next, ISCED codes), `checks/<page>.yml` | `tools/learn_pages.py`, `shell/learn.js/css`, hook `tools/build_hooks/zzzzzzzzz-learn.sh`; check: `learn_pages.py --check`, `tests/pw_learn.py`; design `docs/DESIGN-2026-12-16-EDUCATION.md` | Lesson text (stays in Basics, Wiki and video pages: Education orders and links them). A typed state or count (the build computes them). Points, badges, accounts. Lessons from other sites picked by the builder (a person picks them; none yet) |
| **Knowledge** `/explore/#/knowledge` | What people know about the world, where it comes from, and how sure we are | Topics, theories, findings and claims with their sources, cited works, case studies, how an idea changed; the wiki text of a topic. Only records with `subject: world`. Test: it would still be true and worth reading if OSOS did not exist | `site/map/graph.yml` (topics, works, claims, case studies), research files with `subject: world`, `site/wiki/`, `views.yml` (lens `knowledge`), `tools/tree.py`, `tools/ideas.py`, `explorer/src/Outline.tsx` | **The platform's design research, UX questions, AI work notes, features, decisions** (they go to the platform project). Opinions, ideas, plans, problems. Lessons in order (Education) |
| **Ideas** `/en/ideas/` | What people propose, for the world and for OSOS, grouped by the problems they address | Public ideas with their areas and explicit links | `site/map/graph.yml` (records), `site/map/ideas.yml`, `areas.yml`, `views.yml` (view `ideas`), `tools/items_index.py`, `tools/build_hooks/browse_previews.py`, `tools/ideas.py`, `explorer/src/Views.tsx`, `Workspace.tsx` | Problems and questions (Problems, or the platform project). Proposals (they hang on a problem). Features, requirements, decisions. Ideas turned into built features without the author saying so: ideas are saved, not built |
| **Add** `/explore/#/add` | A reader adds one thing: idea, problem, feature, comment | The form and its four choices only | `site/map/views.yml` (`add_choices`, `propose_form`), `explorer/src/Add.tsx`, `Propose.tsx` | Content. Explanations longer than a hint |
| **Science through time** `/en/science-through-time/` | Follow an idea through history | Tree opens first. The dated list works without scripts. Story at `design/story/` returns to the same moment on Tree. New moments link to sources and science profiles. | `site/map/history.yml`, `tools/time_view.py`, `tools/time_variants.py`, `tools/time_story.py` | Build with `OSOS_TIME_VIEW=1`, add guided readings with `OSOS_TIME_STORY=1`. Lanes and Metro remain design trials |
| **Wiki** `/en/wiki/` | Long-form reading on one science topic, plain words | One page per topic | `site/wiki/wiki-<topic>.md`, `site/wiki.md`, MyST (`site/myst.yml`) | Anything about OSOS or its projects. Structures (trees, graphs: those are Explorer views) |
| **Decisions** `/en/decisions/` | The public record of what was asked, decided and tried | Q, P, I, D records with their text | `site/decisions.md` (text), `site/map/graph.yml` (records and links); validated by `tools/idea_map.py` | Designs and plans (docs/). A decision the author has not made, written as decided |
| **About** `/en/about/`, `/fa/about/` | Introduce Open Science, link to the technical name on How it works and show the public record | One paragraph on what OSOS is, then grouped links: vision, how it works, governance, roadmap (Farsi only), status of the data, decisions, take part, costs, who made what, versions, who is here, the editor, Git, for programs. Links only, no copies | `site/about.yml`, `tools/about_page.py`, hook `tools/build_hooks/about-page.sh`, `shell/about.css` | The text of any linked page. Counts or status typed by hand. The governance text (it is `/en/governance/`, `site/governance.md`, the old About page) |

### Browsing the four lists

On 22 December 2026 Claude chose the grouped directories under the author's direction to make the decisions
you can. The final browse hook writes `/en/problems/`, `/en/ideas/`, `/en/questions/` and `/en/projects/`.
The four cards count each public item once per problem, including links to narrower problems. Ideas use
`addresses`, questions use `asked_about` and projects use `works_on`. An item's parent, topic or area supplies
no link. Items without a public target appear under **No link yet**. The AI draft notice stays in the footer.

The corresponding Farsi lists use translated records and mark English destinations. Project rows have no
Farsi titles, so `/fa/projects/` keeps its existing finder. The English `-preview/` addresses, including group
and pagination links, redirect to their replacements with `noindex`. Grouped results live under
`by-subject/` to keep record slugs and existing `page/` links free. **Search and all filters** opens the
original finder at `browse/all/` or `view/kind-all/` for Projects. Old queries and finder fragments go there
with their filters and scroll targets. Keep the existing feeds, area, topic, tab and project view paths.

**Access check, 20 December 2026.** See [current settings](system/02-infrastructure.md#1-today).
Keep conditional destinations out of static navigation while disabled. These include
`/account/projects/` for project proposals, `/account/following/` for personal updates
and `/edit/inbox/` for sequential review. Keep private submissions, receipts, safety
appeals and optional design attachments out of generated pages and search.

The rows for Knowledge, Ideas, Problems and the platform project state the line drawn on 2026-12-16
(`docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md`). It holds for where new content goes from now on. The field `subject` and the
filters that make the pages follow it are designed, not built: until then the pages still show the old mix.

The top bar has seven sections (Learn, Research, Papers, Ideas, Problems, People and About) plus Contribute.
Their names and destinations come from `site/map/views.yml`. The footer groups are in `shell/topbar.js`.
A new page gets a door or footer entry only at the author's request.

The English bar and search already use the two directories above. Explorer provides other views of the same records.
`/explore/#/ideas` groups ideas by area and opens the record workspace. `/explore/#/people` connects profiles to
the records each person brought. Keep both fragment routes. The proposed primary indexes for Versions and the
footer are the standalone directories, pending author approval. Unless the build sets `OSOS_STANDALONE_INDEXES=1`,
Versions still opens Explorer and the footer links to People of science under Learn. The preview switch adds the
directory addresses to Versions and groups People of science under People. Older comparisons keep their Explorer links.

## 2. The landing page

What it holds today, top to bottom (`page()` in `tools/landing_home.py`). Redesigned on 2026-12-18; the author: "the landing page is
not good, we are repeating different things, and the style and everything is bad". One story, each thing said once. This is the
whole list:

1. Hero: the small label "Vision" (links to `/en/vision/`, `/fa/vision/`), the headline `h1` (the head of the vision sentence, read
   from the objective record, site/map/graph.yml, goals), `lead` (what OSOS is, one sentence) and the "What is OSOS" video with
   `script_link`. The parts of the vision sentence are on the vision page, not here.
2. What open science means here: the author's four parts. The heading, the opening line, the name and the sentence of each part and
   the link to the author's words are read from `open` in `site/how-it-works.yml` (the single source); `open.parts` in
   `site/landing.yml` adds, per part, what exists here today and one link.
3. `idea`: how an idea lives here. The four steps, once (names from `design.idea_steps` in `site/how-it-works.yml`), each shown
   on one real idea from history, with the source line.
4. `system` shows the parts of OSOS and the work that passes between them. The English landing and How page share
   `design.flow` in `site/how-it-works.yml`, `diagram()` in `tools/how_page.py` and `shell/how-system.css`.
   [The system diagram](design/how-system.md) explains the default and `?how=b` comparison. The existing Farsi pages
   retain `design.cycle` and `shell/how-cycle.css` during the translation pause. Keep the links to How it works and
   The system design (`/en/how-it-works/#parts`).
5. `close`: where this stands today (two sentences), and the links to the open record.

Each thing has one block: what you can do here is in block 2 and nowhere else; the steps of an idea are in block 3 and nowhere else;
the system as a whole is block 4 and nowhere else;
what exists today is a line per part in block 2 and the two sentences of block 5. Before adding a sentence, check that no block
says it already.

Look (`shell/landing-home.css`): one column (every block on the same two edges), one heading style, one accent colour (`--ol-accent`
of `shell/look.css`), one link style, body text at the shell's size, no separate illustration. The English diagram uses linked text and CSS arrows.

The page of 2026-12-17 (vision parts as links, four cards, "How it works" with a diagram, the Wegener timeline, the "today" box and
the quiet links) is history in Git. Codex's `vision_story` words stay in `site/landing.yml`, not shown.
The older landing (picture of the five schools, three doors) is history in `site/landing-2026-12-16.yml`.

Rules:

- It changes only when the author names the landing, and only the block named. A request about the vision line changes the
  vision line, nothing next to it.
- No new block without the author asking for a block on the landing in those words.
- A problem, idea, project, video or decision never becomes landing text. At most a link, and only if the author asks.
- A redesign is shown to the author as a preview before publishing (the five-block version of 2026-12-12 was published on
  checks alone and rejected).
- The `problem` block added on 2026-12-16 is not on the list above. Its content lives in `site/problems/propaganda.yml`.

## 3. "I have new content X: which page?"

1. Did the author name a page? Then that page, and only the part named. Stop.
2. What kind is X? Problem in the world or research: Problems. Fault in the site or code: dev workbench, not public. Idea:
   Ideas (record plus `site/map/ideas.yml`). Decision by the author: Decisions. Fact or topic about the world: Knowledge or Wiki. About one
   project: that project's folder. A video or script: Video pages. About how OSOS works, what it read to design itself, or what it still has to solve: the platform project (`subject: platform`), never Knowledge. About a person: profile.
3. X has two kinds (a problem with a case study and a video series)? Split it. Each part goes home; they link to each other.
4. Does the home page read its words from a data file? Edit the data file, never the builder or the HTML.
5. Still no page? Save it as a record and ask. Never the landing by default.

Worked examples from this project:

| Content | Goes to | Not to |
|---|---|---|
| "The first problem is propaganda; first case study Woman Life Freedom" (2026-12-16) | `site/problems/propaganda.yml`, with `case: wlf-propaganda`; the story stays on `/en/case/wlf-propaganda/` | A landing block |
| The vision sentence reworded, labelled "Vision:" (2026-12-16) | The objective record plus `vision_word` in `site/landing.yml` (`home`): the author named the landing | Any other landing block |
| "Language switch crashed" (2026-12-10) | Dev workbench and the decisions log: "technical problem, not a Problem about the idea" | Problems, idea map, Explorer |
| "Papers are written on the platform, not in Overleaf" (D-042) | A D record in `site/decisions.md` and graph.yml, linked from its principle | A landing claim, a project page paragraph |
| Ideas in five categories: education, open science, platform, digital democracy, computational propaganda | `site/map/areas.yml` and `ideas.yml`, shown in Ideas | Landing tiles (rejected 2026-12-12) |
| The propaganda video series, five parts, and the rejected part 1 | `videos.yml` and scripts: Video pages. Facts: `site/projects/explaining-propaganda/research/` | The "What is OSOS" landing video slot |
| The knowledge tree (2026-12-11) | The Knowledge view in the Explorer | MyST pages and a list ("MyST is not a tree") |
| "A tree or a web? How the shape of a map of knowledge affects beginners": a note read to design the map (2026-12-16: "that is an idea about implementation... it is not knowledge") | The platform project, "Design research", with `subject: platform`. Its sourced finding about learners may later become a claim in Knowledge | A "written" card on Knowledge |
| "Which writing and review editor?", "ORCID login", "Level-tab explainers are bad UX" | The platform project, "Problems and questions" | The Ideas list |
| "The What is OSOS video must explain the ideas, not our projects" (2026-12-11) | The landing video's script; the WLF study stays on its case page | Leading the landing with a case |
| A list of every part of the site | The top bar footer (`PARTS`) | The landing ("the landing no longer repeats it") |
| A design for invited reviewers | `docs/DESIGN-*.md`, and a D record once the author decides | Any public page |

## 4. A check that could be automated (suggestion, not built)

- Add `allowed_blocks:` to `site/landing.yml`: the keys of section 2 (`title, description, h1, vision_label, vision_links,
  vision, lead, ai, why, script_link, schools, doors, quiet, honest, source*, foot_note` and the small word keys).
  `tools/landing_v3.py` or `tools/ux-lint.py` stops the build when the `v3.en` or `v3.fa` block has a key that is not on the
  list, with the message "new landing block: did the author name the landing? See docs/PAGE-MAP.md".
- A commit check: a commit that touches `site/landing.yml` or `tools/landing_v3.py` must say in its message which words of
  the author named the landing, as the existing "(the author, date)" notes already do.
- Count the sections `body()` writes; a change in the count fails `tests/` until the expected number is changed by hand.
