# Connections: one platform out of many parts

Written by claude-fable-5-2 (AI), 2026-12-11. Not reviewed by a person. It adds to `PLAN-2026-12-11.md` (streams A–F) and repeats none of it.
Evidence: my Playwright walk of the live site at 1366×768 and 375×667, frozen build `2026-12-11-87ce807`, plus the local editor (:8130) and dashboard (:8090). Shots: `dev/shots/2026-12-11/conn/walk-*.png` (`d-` desktop, `m-` phone). Not walked: a signed-in public editor session, `/mcp` with a client.

## 0. Where a person gets stuck today (20 findings)

1. **Three project lists, three targets.** Top bar "Projects" opens a shell list of 4; the footer "All projects" opens the old reader list of 17; the Explorer "Find projects" shows 22. `walk-d-shell-projects`, `walk-d-exp-projects`
2. **A project has no home.** `/en/wlf-propaganda/` redirects to the old overview page, which does not link to the case; the case does not link to the overview, the problem, the people or the map. `walk-d-map-focus`
3. **Number → editor is a dead end.** The paragraph panel says "Comment in the editor"; a visitor lands on one grey line ("private writing space, you need an invite link"), no top bar, no link, no way back. `walk-d-edit-denied`, `walk-m-edit-denied`
4. **Number → commit is missing.** The paragraph panel has no history link; the chapter panel links the whole file's commit list, in Forgejo, in a new tab. `walk-d-case-num`
5. **Commit → cost does not exist.** Hours are computed from commits (`*.hours.yml`) but a commit page shows no cost and the ledger shows no commit. `walk-d-git-commit`, `walk-m-fin-pertask`
6. **Cost panel → ledger changes site.** "The full ledger" opens the old reader (other menu row: Start here, Explore, Progress, Records, Take part), a page of 15,000 px (19,000 on a phone), no way back to the case. `walk-d-case-cost`, `walk-d-finances`
7. **Problem → proposal is one way.** The proposal page (old reader) names neither the problem, the case, the repo nor the ledger; its "Home" trail is another trail than the problem page's. `walk-d-proposal`, `walk-m-problem`
8. **Problem page: "the Taiwan case" links to the project list,** and the problem is not in search ("truth about iran" finds 8 other things). `walk-d-search`
9. **Search does not know paragraphs, cases or problems.** "5.86" finds a Taiwan page. Hits open three kinds of view: shell item, old reader page, item page.
10. **Git is another world.** Forgejo pages have no link to OSOS at all (0 found on the repo page); the site opens them in new tabs. `walk-d-git-wlf`, `walk-m-git-wlf`
11. **The editor is another world too.** No top bar, no project name beyond a file label, 60 site files in the list, no "see this paragraph on the site", History without cost. `walk-d-editor-local`, `walk-m-editor-local`
12. **Versions page:** no top bar; only "OSOS ›". `walk-d-versions2`
13. **Map panel of a project** offers "Git repository" and "Open page" (old overview). No case, costs, problems, people. `walk-d-map-focus`
14. **People page** links projects to old overviews and costs to the top of the whole ledger. `walk-d-people`
15. **History story** says "Back to the first case" but is reachable from nowhere on the case or the project. `walk-d-history-prop`
16. **Print page** "Read online" goes to the case top, not to the paper; the paper has no "print" door outside the chapter list.
17. **Old reader faults:** chapter 5's page is titled "Background Information and Related Work" (its first section); the record page's "Home" links `/en//`. `walk-d-reader-ch5`
18. **Farsi pages** have the old header, not the top bar. `walk-d-fa`
19. **Dashboard Messages** shows a message without a link to the part, problem or paragraph it is about. `walk-d-dash-msg`
20. **Two trails, four footers.** Breadcrumbs exist on reader and problem pages only, each with its own root; footers differ on shell, reader, problem and 404 pages.

## 1. The one mental model

**Everything belongs to a project. Every project has the same seven doors, in the same order, with the same words, everywhere.**

| Door | Answers | Where it leads today (WLF) |
|---|---|---|
| **Case** | What is this, in five minutes? | `/en/case/<slug>/` |
| **Read** | The documents: overview, plain explanation, paper, method, data, print | case panel `#doc:…`, `/en/print/` |
| **Write** | Work on the text together (invite only; says so before the click) | `/edit/#<Project>/<file>&p=<n>` |
| **Problems** | What is unsolved, who answers, which proposals address it | `/en/problems/…`, proposals, records `P-/Q-` |
| **Costs** | What it cost, who paid, per task and per work session | `/en/finances/#fin-<slug>` |
| **History** | What changed and when: commits, platform versions, the process log, the history of ideas | `/git/…/commits`, `/versions/`, `/en/history/` |
| **Code** | The repository; data; for machines `/mcp` and `llms.txt` | `/git/osos/<slug>` |

Rules: (a) a door a project does not have is shown grey with the reason ("no paper yet"), never hidden, so every project has the same shape; (b) a link between parts names its door ("Costs of this project", not "All finances ›"); (c) every page knows its project and says so in one strip under the top bar; (d) the platform itself is the project `osos`, with the same doors; (e) people are not a door: they are a line on the project home ("Who"), each linking to `/en/people/<id>/`.

## 2. The project home: `/en/projects/<slug>/`

One generated page per project in `site/map/graph.yml` (18 today), phone first, no scrolling needed for the doors on 375×667. `/en/projects/` stays the one list; `/en/<slug>/` redirects here when it was only a redirect.

1. **Head:** title, status, the goal sentence, "AI draft" line, Who (people with role), last change (date, link to the commit).
2. **Seven doors** as seven rows, each with one live fact from data that already exists: Case "7 parts, 5 minutes" · Read "8 chapters, overview, plain explanation" · Write "invite only · 2 open comments" · Problems "1 problem, 2 proposals, 1 open record" · Costs "<total> so far (estimate)" · History "13 commits, last on <date>" · Code "osos/wlf-propaganda".
3. **Connected projects** (depends on, supported by) from `related`, linking to their homes. "See on the map" opens `/explore/#/map?focus=<slug>`.
4. **Say something** (the same box, target `project:<slug>`), once stream C's write path is live.

Data: `api/projects.json` (goal, repo, related, deliverables, finance), `api/finances.json`, `api/people.json`, `site/problems/*.yml` (`case:`), `case.yml`. One new file ties them: **`api/doors.json`** = per project the seven doors (url, fact, state, reason when grey) and an index *path → project* (every page, case, problem, proposal, record, ledger anchor, repo). Every shared piece below reads only this file.

## 3. Cross-links (from → to; where the link sits; what it says)

| # | From | To | Where | Words | Today |
|---|---|---|---|---|---|
| 1 | Any page of a project | Project home and doors | strip under the top bar | "‹ <Project> · Case Read Write Problems Costs History Code" | missing |
| 2 | Case, a number | Paper paragraph | panel (exists) | "Paragraph 5.86" | works |
| 3 | Paragraph panel | Editor at that paragraph | panel head | "Suggest a change (invited reviewers)" | dead end for others |
| 4 | Editor refusal page | Back, and the Say box | the page itself | "This is the writing space for invited reviewers. ‹ Back to paragraph 5.86 · Say something instead" | missing |
| 5 | Paragraph panel | Commits that touched it | panel foot | "History of this paragraph" | missing |
| 6 | Commit (in the ledger's session list) | Its work session and cost | Costs door, per session row | "9 Dec · <h> hours · about <EUR> (estimate) · 5 commits" each linked | missing |
| 7 | Forgejo repo and commit pages | Project home, Costs | line above the repo title | "‹ OSOS project: <title> · Case · Costs" | missing |
| 8 | Case part 1 | Problem page | under the quote (C5 hand-off) | "See this problem and who answers for it" | planned |
| 9 | Problem, a proposal row | Proposal, its costs, its repo | the row | "Read the proposal · What it would cost · Code" | first only |
| 10 | Proposal page | Problem it answers, project home | status line | "Answers the problem: <title>" | missing |
| 11 | Problem page | Project home | trail | "<Project> › Problems › <title>" | own trail |
| 12 | Three project lists | Project home | each row | the title | 3 targets |
| 13 | Map panel of a project | The seven doors | panel, under the goal | door names | 2 links |
| 14 | Ledger section of a project | Project home; tasks → commits | section head; row | "‹ <Project>" | missing |
| 15 | People page | Project homes; that project's Costs | projects list | title; "Costs of this project" | old pages |
| 16 | History of ideas | Project home, History door | page head | "Part of: <Project>" | orphan |
| 17 | Print page | Read door | head | "Read online" | case top |
| 18 | Search hit | The item inside its project | result row | "<title> · <Project> · <door>" | 3 views |
| 19 | Dashboard message | The part, problem or paragraph it is about | message card | "About: <Project> › <door> › <place> ↗" | missing |
| 20 | Approved message on the site | Its thread in the editor (reviewers) | under the message | "Open as a comment" | missing |
| 21 | Versions page | Home, with top bar | page | top bar | no bar |
| 22 | Code door | `/mcp`, `llms.txt`, `/api/*.json` | project home | "For programs and AI tools" | unlinked |

## 4. Shared pieces

- **Top bar** (one, already on most pages): `OSOS · search · Projects · Problems · Map · theme`. "Projects" opens `/en/projects/` (the shell's own list goes). Also on `/versions/`, `/fa/…`, the editor (slim) and, as one link "‹ OSOS", in Forgejo.
- **Project strip** (new, second row): project name (to its home) and the seven doors, the current one marked, grey ones not clickable. Phone: "<Project> · <door> ▾" opening the list as a sheet; never a sideways-scrolling row. It replaces the reader's rows "Start here / Explore / Progress / Records / Take part" and "Explorer: map, projects, status" on project pages.
- **Trail:** one form everywhere, `<Project> › <Door> › <Place>` (e.g. "WLF propaganda › Read › Chapter 5 › 5.86"). Pages of no project: `OSOS › <Section>`. The strip is the trail's first two steps, so only the place is printed under it.
- **Search scope:** on a project page the box searches "In <Project>" first, with one tap to "All of OSOS". The index gains cases, problems and paragraph numbers ("5.86" opens the paragraph). A hit always shows project and door, and opens one view per kind of thing.
- **Identity.** Site: nobody signs in; a message may carry a name the person types. Editor: the invite link gives a random double-blind name (A-019) and a colour; that name, never another, is used in presence, comments, commit authors and on the site ("You are <name>, reviewer of <Project>" in the top bar, asked once from `/edit/api/me`). Public Git and the ledger show roles or these names only; a people page appears for such a name only when its owner asks. While a project is under blind review, its History and Code doors must show no other author names: check before D ships commits per person.
- **Footer:** one, five links (`Projects · Problems · Costs · About OSOS · Code`), the same on shell, reader, problem, 404.
- **Words:** always "Costs" (never Finances/ledger in links), "Code" (never Git/Forgejo/Source code), "History", "Write".

## 5. Build plan

Rules as in the day plan: owned files only, hand-offs in `dev/handoff/`, shots in `dev/shots/2026-12-11/conn/` (`d-`, `m-`), Fable reviews once. **Start now** = touches no file of streams A–F. K3 does not inject on `/en/case/*` or `/en/problems/*` today (A2 needs the WLF page pixel-equal; C owns its page), and no task builds while another stream holds the build lock.

| # | Model | Task | Files | Done when (+ shot) | Start |
|---|---|---|---|---|---|
| K1 | Sonnet | `doors.json`: seven doors per project and the path index; `--check` fails on a door whose address is missing from the build without a reason | new `tools/doors.py`, new `tools/build_hooks/zz-doors.sh` | check passes for 18 projects; every `/en/**/index.html` of a project page maps to a project; `d-doors-json.png` | **now** |
| K2 | Sonnet | Project home (section 2) for every project; `/en/<slug>/` redirects to it | new `shell/project.html`, `project.css`, `project.js`; `tools/project_pages.py`; the K1 hook | `m-project-wlf.png` shows seven doors without scrolling; `m-project-taiwan.png` shows grey doors with reasons; `d-project-wlf.png` | **now**, after K1 |
| K3 | Sonnet | Project strip and trail as one script, added by the hook to reader, ledger, people, history, print, Explorer and versions pages | new `assets/osos-doors.js`, `osos-doors.css`; the K1 hook | on six page kinds the strip marks the right door; phone sheet opens; no sideways scroll; `m-strip-reader.png`, `m-strip-costs.png`, `d-strip-map.png` | **now**, after K1 |
| K4 | Haiku | Explorer: project rows and the map panel link to the project home and show the doors | `explorer/src/Panel.tsx`, `Projects.tsx` | `d-map-panel-doors.png`, `m-find-projects.png` | **now**, after K2 |
| K5 | Sonnet | Costs ↔ commits: each work session lists its commits (links); `api/commit-costs.json` (commit → session, hours, estimate); project section head links home | `tools/finances.py`, `reader/src/components/Finances.astro`, `TaskCosts.astro` | from a commit id the session and its cost are found in one search on the page; `m-costs-session.png` | **now** |
| K6 | Haiku | Old reader: proposal pages say which problem they answer; people page links homes and "Costs of this project"; fix chapter titles (finding 17) and `/en//` | `reader/src/components/Article.astro`, `ItemPage.astro`, `RecordPage.astro`, `tools/people.py` (not `reader/src/lib/`, which F's script imports) | `d-proposal-problem.png`, `d-ch5-title.png` | **now** |
| K7 | Haiku | Top bar on `/versions/`; history pages say "Part of: <Project>"; print page "Read online" to the Read door | `tools/versions_page.py`, `tools/inject_topbar.py`, `variants/history/` | `m-versions-bar.png`, `d-history-part-of.png` | **now** |
| K8 | Haiku | Git pages link back: "‹ OSOS" in the Forgejo header and a project line on each repo (repo name = slug); README of each mirrored repo starts with its doors | Forgejo custom templates (new, under `deploy/forgejo/`), `tools/mirror_projects.py` | `d-git-back.png`, `m-git-back.png`. Restarting the Git service waits for the lead | **now** (files); restart later |
| H1 | Sonnet | Hand-off to **A**, after A5: bar gets "Problems", "Projects" to `/en/projects/`; search reads `doors.json` (cases, problems, paragraph numbers, scope); `case.js` takes repo and doors from `doors.json` (line 6 is hard-coded); paragraph panel gets links 3 and 5; cost panel says "Costs of this project"; strip on case pages; one footer | `shell/topbar.*`, `case.js`, `shell.js`, `index.html`, `build-sites.sh` | `m-case-strip.png`, `d-para-history.png`, `d-search-586.png` | after A |
| H2 | Haiku | Hand-off to **C**, after C5: trail 11, links 9 and 19, "the Taiwan case" link (finding 8), Say box target `project:<slug>`, strip on problem pages | `shell/problem.*`, `tools/problems.py`, `dashboard/index.html`, `say/` | `m-problem-trail.png`, `d-queue-about.png` | after C |
| H3 | Sonnet | Hand-off to **D**, after the merge: slim top bar and project name in the editor; file list limited to the project; "See on the site" per paragraph; refusal page as link 4; name chip from `/edit/api/me`; commit author = the random name; History rows show session cost from `commit-costs.json` | `editor/`, `deploy/site.Caddyfile` | `d-editor-project.png`, `m-edit-refused.png`, `d-editor-history-cost.png` | after D |
| H4 | Haiku | Hand-off to **F**, after F3: paragraph number menu (Copy link · Comment · History); `paper_blocks.py` also writes block → paragraph for H3 | `shell/paper.js`, `tools/paper_blocks.py`, `tools/shell_docs.mjs` | `m-para-menu.png` | after F |
| H5 | Haiku | Farsi: top bar and strip on `/fa/` pages, right to left, after A5 and E5 | `tools/inject_topbar.py`, `assets/osos-doors.*` | `m-fa-strip.png` | after A, E |
| K9 | **Fable** | One review: the three journeys below, 12 shots, at most five defects, one fix round | none | verdict per journey | last |

**The three journeys K9 walks (each must need no Back button and no new tab):** (1) case number 4.1% → paragraph 5.86 → its history → the session that paid for it → the project's Costs; (2) problem → proposal → what it would cost → its code → back to the problem; (3) project home → each of the seven doors and back, on a phone.
Order: K1 first (30 to 60 minutes), then K2, K3, K5, K6, K7, K8 in parallel (no shared files; only K2 and K3 share the hook, K2 owns it), K4 after K2. Nothing is published before K9.

## K9 review

By claude-fable-5-2 (AI), 2026-12-11, not reviewed by a person. Live site, build `438ccb7`, 1366×768 and 375×667. Shots: `dev/shots/2026-12-11/k9/01`–`12`. Not walked: a signed-in editor session; sending a message.

| Journey | Verdict | Where it holds and where it breaks |
|---|---|---|
| 1. 4.1% → 5.86 → history → session → Costs | **Fails at step 3** | Number opens the paragraph with the sentence marked (`01`); the number menu gives Copy link · Comment · History (`02`). History is the chapter file's commit list in Forgejo, which has no link to OSOS (`03`): the session is reached only by typing an address. On the Costs page the commit is found in one search, with hours and amount (`04`), and the section links home (`05`). |
| 2. problem → proposal → cost → code → problem | **Passes, weakly** | No Back needed: row links (`06`), strip on the proposal (`07`), cost anchor (`08`), repo (`09`), whose description links the proposal, whose strip leads to Problems. Three faults on the way, defects 2 and 4. |
| 3. home → seven doors and back, phone | **4 of 7** | Seven doors without scrolling (`10`). Case, Read, Problems, Costs carry the strip and its sheet. Write ends on one grey line (`11`, known, accepted). History and Code end in Forgejo with no way back (`12`). |

**Defects (five):**
1. Forgejo pages have no "‹ OSOS" line or project line; the K8 templates in `deploy/forgejo/` are not active. Breaks journeys 1 and 3. Needs the lead's restart of the Git service.
2. Costs disagree. WLF head: 4.2 h, €135.38. Its six sessions add up to 5.9 h, about €191 (the 10 Dec 1.0 h and 11 Dec 0.7 h sessions are not in the total). The proposal's cost box opens with "Its project's total so far: €7.94", above the real estimate (€3,600 to €7,500). Home and case repeat 135.
3. `/say` is not routed (GET and POST answer 404; the service runs on :8140). Every Say box, Me too, Raise a problem and paragraph Comment shows "Writing to the author opens soon", while the pages say "Anyone can raise one" and "correct it".
4. Proposal page: "Answers the problem" names another title and opens record P-001, not the problem page; the old "Explorer:" row and the "Home ›" trail still sit under the strip; no link to the proposal's own repo (strip Code is the parent's).
5. `/en/projects/` is still the old reader page: its rows open old overviews (`/en/wlf-overview/`, `/en/taiwan-digital-democracy/`), never a project home. Link 12 is not done.

Seen, not counted: `/versions/` has no top bar; the Farsi case has no strip and English bar words; case "History · Source" open a new tab; 5 of 18 WLF and 35 platform commit links on Costs (and "Last change" on the WLF home) answer 404 until the push and mirrors run; home says 18 commits, Forgejo 13.

**Fit to publish: PUBLISH AFTER FIXES.** Privacy: 0 identity hits in tracked and untracked files; no e-mail address. Every AI page I opened carries its "AI draft, not checked" line. Before `publish.sh`:
- Defect 2: one total per project, or mark the head "without the last two sessions". Numbers that disagree must not be mirrored.
- Defect 3: route `/say`, or change "Anyone can raise one" and "correct it" to say it opens soon.
- Problem page: "this is the rule that made vTaiwan work" is a causal claim in AI text; the Taiwan case itself says vTaiwan was never binding. Write "the rule vTaiwan used".
- `dev/shots/2026-12-11/D/d-guest-invite.png` shows an invite link of the test editor (:8230). Confirm it is dead or leave the shot out; 726 shots go public with this push (141 commits).
- After publishing, check that the 40 commit links answer 200 (the mirror step may fail without stopping the script).
Defects 1, 4, 5 can follow the publish; none shows a false fact.
