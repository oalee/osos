# Plan 2026-12-11 (pm): /en/projects/ becomes a finder, not a list; one cost number everywhere

Spec by claude-fable-5-2 (AI) as product lead. Not built. Source, the author on 2026-12-11: "projects page doesn't
make sense, it's not scalable, bruh". Follows VISION 4.5 (no global numbers), VISION 5 (lifecycle), DESIGN 7
("projects are found, not listed") and DESIGN 11a (the project package). **[decided]** = the author can overrule.

## 1. Diagnosis

1. `site/projects.md` is a hand-typed list. It grows by one line per project, so it is wrong at 200 and useless
   at 2,000. The ten Taiwan parts and the Farsi videos sit beside whole projects, although the graph already says
   `nested_in` for all ten.
2. A row says nothing a visitor can act on: not which problem the project answers, not where it stands, not what
   it needs. The lifecycle of VISION 5 is invisible.
3. The reader treats the list as if it were a project: label "Project · active" (the page is bound to graph item
   `qa`), "Changes (9)", map, timeline and discuss widgets. All of it describes the list, not a project.
4. Three navigation rows before the title: the top bar, the old section row, the Explore sub-row.
5. A second finder exists at `/explore/#/projects`, with a topic sidebar. Two places, neither is the entry.

## 2. What /en/projects/ becomes

**One page, generated, the same structure at every size.** Nothing on it is typed by hand and it never shows
more than ten project rows at once. Top to bottom:

1. **Title and one sentence.** "Projects" / "Every project here answers a problem or a requirement with a
   proposal, delivers something you can try, and is checked by a person."
2. **Find a project** (first control, focused on desktop). One text field, placeholder "A problem, a topic or a
   name, for example propaganda". Results replace block 4 as project rows.
3. **Three ways in.** These are lists of entries, never lists of projects:
   - **By the problem it answers.** Rows are problems and requirements (titles from `site/problems/`, graph
     records of kind problem, goals, stories), each a link that sets the filter `meets`. Shown: at most seven,
     those with the most recent activity; then "Search problems" (the same field, scoped).
   - **By what is needed now.** Four fixed links from the lifecycle: "Proposals looking for funding" ·
     "Open for your view" (consultation) · "Ready to be checked by a person" · "Approved lately".
   - **By topic.** The top-level topics of the graph as links (they exist: natural sciences, social sciences,
     ...). A topic with more than thirty projects shows its narrower topics first.
4. **Rows** (block title depends on state, see the table). Ten rows, then "Ten more".
5. One status line: "Made from the project records. The records are AI drafts, not yet reviewed by a person."
   Then "Have an idea? Start a project" (existing page).

| Size | Block 3 | Block 4 by default | Search |
|---|---|---|---|
| 20 | the problems that exist (few), four lifecycle links, top topics | "All projects": the nine top-level projects, parts folded | pagefind, as today |
| 2,000 | seven most active problems, lifecycle links, topics with narrower topics | "Near <the project you last opened>" (its graph neighbours: same problem, depends-on, supports); first visit: "Changed lately" | pagefind with filters |
| 2,000,000 | the same; every way in must be combined with a topic or a word before rows show | the same neighbourhood block; no "Changed lately" for first visits, the three ways in stand alone | pagefind, one index per top-level topic, merged in the browser (`mergeIndex`); still static files |

**[decided]** The default block is one rule, not three designs: top-level projects sorted by last change, ten at
a time, replaced by the neighbourhood of the last opened project (kept in `localStorage`, no account) once more
than ten top-level projects exist. The 2,000,000 column is a design limit to respect now, not something to build.

**Top-level and parts [decided].** A project with `nested_in` never gets a row of its own in any browse block.
Its parent row ends with "9 parts ›" (a `<details>`): the parts as indented one-line rows, at most ten, then
"All parts on the project's page". In search a part may match; its row then ends "part of <parent title>".
Today: nine Taiwan parts under "Taiwan's digital democracy", "Farsi video explanations" under "Video
explanations with AI". Proposals under `site/proposals/` are rows in the same form, state "Proposal".

**One row, one line** (wraps to two on a phone; no card, no chips, no codes, no buttons):

> **Title** · answers: *problem or requirement title* · *state* · needs: *funding / a person to check it / your view*

- `answers`: first entry of the proposal's `answers` (title, linked). Missing: "problem not written yet".
- `state`, derived, one of: Idea (no proposal file or a placeholder) · Proposal (no funding entry committed or
  paid) · In delivery, k of n approved · Ready to check (a deliverable is `ready`) · Changes requested
  (`sent_back`) · Done (all approved and the project set to `done`) · Paused.
- `needs`: funding (state Proposal) · a person to check it (Ready to check) · your view (`consultation.open`).
  Nothing needed: the part is left out. Never a guessed value; a project without a package shows what is missing.
- The whole row links to `/en/projects/<slug>/`. Map, repository and doors live there, not in the row.

**Data and reuse [decided]. No new service.**
- `tools/project_pages.py` gets `rows` (one record per project and proposal from the graph, the proposal front
  matter, `api/deliverables.json`, `nested_in`, topics, last change) and `index` (writes the static
  `/en/projects/index.html` with blocks 1 to 5; default rows and parts are in the HTML, so it works without
  JavaScript). `site/projects.md` shrinks to the title and the one sentence (it only feeds the old menu).
- Search and filters are pagefind: project pages already carry `kind:project` and their id. The row fields go in
  as pagefind filters (`needs`, `state`, `topic`, `meets`, `top`) and meta (the row text), sort key last change.
  A way in is `pagefind.search(null, {filters})`; the page keeps its state in the address (`?q=&needs=&topic=`).
- Graph neighbours come from `api/graph.json` as the Explorer reads it. `/explore/#/projects` redirects to
  `/en/projects/` with the same `q`, `topic` and `status`; its topic sidebar goes away with it.

**Goes away:** the typed lists ("Current projects", "Proposals and ideas"); "Project · active"; "Changes (9)";
the language button (no Farsi version exists); map, timeline and discuss widgets; "the seven doors" sentence;
the link "Find projects in Explore"; both sub-navigation rows; the Explorer's own project finder.

## 3. Navigation rows

**[decided]** One bar: the shared top bar with "All parts". The generated page is not a reader page, so it has
no `#sitenav` and no `.subnav`; on this page the two rows disappear with no change to the top bar.
Sitewide the same must hold, and that is a **hand-off to the home builder** (`dev/handoff/home.md`, written by
this builder, applied after the home build is accepted): in `shell/topbar.js` delete the block "keep what the old
headers offered, as a thin second row"; in `shell/topbar.css` add `nav.subnav{display:none}`; add two rows to
`PARTS` so nothing becomes unreachable: "Decisions and records" (`/en/decisions/`) and "Take part"
(`/en/contribute/`). Roadmap and goal stay linked from those pages and the footer.

## 4. Cost: one method, one number [decided]

**Canonical: money spent = the author's active time × his rate + the subscription fee + AI billed per token;
server "not given yet".** Source: `site/finances/tasks.yml` (`projects[].total_eur_excl_server`, in
`api/finances.json` as `tasks.projects`). Today: **OSOS platform 344 EUR** (203.89 author time + 140 fee), all
projects 385 EUR. The dashboard already shows this and does not change.

Why: the Git-history figure (878.51 EUR) multiplies the author's hourly rate by session time in which AI agents
were committing round the clock. `tools/finances.py` says so itself: "not hours the author worked". Nobody paid
that money, so publishing it as cost breaks VISION 4.10 and 4.11. Active-message time is what the author spent.
AI work is already shown separately as tokens covered by the fee, and is not added.

The Git-history hours stay, as activity, never as money: "Activity in the repository: 27.2 hours (author and AI
agents, estimate)". `tools/finances.py` methods, `tasks.yml` and the ledgers are not changed; only readers:

| File | Change |
|---|---|
| `tools/home_plots.py` (`costs`) | bars from `tasks.projects[].total_eur_excl_server`; caption "Money spent so far per project, EUR: the author's active time and the subscription fee. AI use covered by the fee is not added. Server: not given yet." |
| `reader/src/pages/[lang]/finances.astro`, `reader/src/components/Finances.astro` | headline per project = the canonical number with its three parts; the Git hours shown as activity without EUR; the monthly table keeps hours, loses the EUR column for kind `hours` |
| `reader/src/lib/ui.mjs` (finances strings), `reader/src/i18n/fa.json` | "Author hours" for the Git figure becomes "Activity in the repository"; intro names the method above |
| `tools/doors.py` (Costs door fact) | the canonical number |
| `tools/variant_data.py` (`total_amount`, the `finances:` cost links in cases) | the canonical number; "hours" in case text means active hours |

A project that is not in `tasks.projects` shows "not measured yet", never the Git figure. Every number keeps a
link to the method text. If another reader of `total.amount` turns up (`mcp/server.py`, `tools/people.py`), it
gets the same change and is named in the report.

## 5. Builder items

Shots in `dev/shots/2026-12-11/pm/projects-page/`, staging http://127.0.0.1:8094, each at 375 and 1366.

| Item | Owns | Done when | Shots |
|---|---|---|---|
| P1 rows and page | `tools/project_pages.py` (`rows`, `index`), new `shell/projects.css` and `shell/projects.js`, `site/projects.md`, `tools/build_hooks/zz-doors.sh`, `tests/test_projects_index.py` | the page has one bar, title, field, three ways in, at most ten rows; no "Project · active", no "Changes", no widgets; no Taiwan part and no Farsi videos as a top-level row; "9 parts" opens nine rows; every row has title, answers, state, needs or the honest "not written yet"; works with JavaScript off; light and dark; no sideways scroll at 375; `ux-lint.py` and `click-test.py` pass | `projects-375.png`, `projects-1366.png`, `projects-1366-dark.png`, `parts-open-375.png`, `nojs-1366.png` |
| P2 find and filter | the pagefind spans for project and proposal items in `reader/src/components/Article.astro` (those lines only), `shell/projects.js` | typing "propaganda" shows the WLF project first; typing "vtaiwan" shows the part with "part of Taiwan's digital democracy"; each lifecycle link and one topic link change the rows and the address, and Back restores; an empty result says so and offers "Start a project"; a test with 2,000 generated projects renders the page under 100 KB of HTML with ten rows | `search-propaganda-375.png`, `search-part-1366.png`, `needs-check-1366.png`, `topic-1366.png`, `empty-375.png`, `scale-2000-1366.png` |
| P3 one finder | `explorer/src/App.tsx`, `explorer/src/router.ts` (the redirect only), `dev/handoff/home.md` (section 3) | `/explore/#/projects?q=x` lands on `/en/projects/?q=x`; the map still opens; the hand-off text is written | `explore-redirect.png` |
| P4 one cost number (may be a second builder) | the files in the table of section 4, those functions only | home plot, `/en/finances/`, the Costs door of `/en/projects/osos/`, the WLF case cost line and the dashboard Plan show the same OSOS number; no public page shows 1,019 or 878; `grep` for `total.amount` readers is in the report | `cost-home-plot.png`, `cost-finances-375.png`, `cost-door.png`, `cost-dashboard-plan.png` |

Order: P1 → P2 → P3; P4 independent. One fix round, then ship or cut P3.

**Must not touch.** Home: `shell/index.html`, `shell/shell.css`, `shell/shell.js`, `shell/topbar.js`,
`shell/topbar.css`, the Basics pages (P4 touches `tools/home_plots.py` `costs()` only). `video/**`, `editor/**`.
Deliverables builder: `site/projects/*/deliverables.yml`, `tools/deliverables.py`, `tools/check_project.py`,
the Deliverables sections and `package:chain` blocks of project pages; P1 only reads `api/deliverables.json` and
front matter. `tools/finances.py`, `site/finances/**`, the dashboard cost code. `site/map/graph.yml` (coordinator).
If a field is missing in the data, the row says so; the builder does not write proposals, `answers` or problems.

## 6. For the author (does not block)

1. At 20 projects most rows will read "problem not written yet", because only the two video projects have a
   package. That is the honest state; filling it is the deliverables stream, not this page.
2. Is "Changed lately" acceptable for a first visit at 2,000, or should a first visit show only the ways in?
