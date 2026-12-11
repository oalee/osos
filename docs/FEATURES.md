# OSOS features, roles, stories and flows (a map, not a build order)

By claude-fable-5-2 (AI), product lead, 2026-12-11. Not reviewed by a person. Asked by the author: "where can I start the project in the platform? ... that is a feature of the platform: make feature lists, user flows, user stories."

**Superseded as the source (2026-12-11, later the same day).** The features, roles, stories and flows below now live as data, and the data is what the platform shows:
- `site/map/features.yml`: the 42 features of section 1 as F-001 to F-042 (same numbers), the roles of section 2, and 10 features that research on similar platforms showed are missing (F-043 to F-052).
- `site/map/stories.yml`: the 15 stories of section 3 as U-001 to U-015 and the flows of section 4 as FL-001 to FL-004, plus stories and flows for the three personas and the seven infrastructures.
- `site/map/infrastructures.yml`: the seven infrastructures each feature belongs to. Research: `site/projects/osos/research/*.yml`.
- `python3 tools/check_views_data.py` fails on any dangling link; `--mint feature|story|flow` gives the next id.

Change the data files, not this page. This page stays as the record of the first map and for its reasoning (sections 4c and 5). Where the two differ, the data is right: on the cross-check F6 moved from IDEA to PLANNED (two projects with planned deliverables now exist) and the tools of F12 are now committed.

**Read this first.**
- This is a map of what exists and what does not. It orders nothing and builds nothing. The freeze in `CRITIQUE-2026-12-11.md` §6 stands; frozen items are marked ❄.
- It breaks one line of that freeze ("new plan documents"). The author asked for it; it adds no plan, only a status of the existing ones.
- Status was checked on 2026-12-11 (evening) against the repository, the preview (`http://127.0.0.1:8094`) and the live site. **BUILT** = it works where stated. **PARTIAL** = part works, the missing part is named. **PLANNED** = a plan document, no code. **IDEA** = a record only.
- BUILT does not mean used. No person other than the author has used any feature below. Every page is an AI draft.
- Short answer to the author's question: **you cannot start a project in the platform.** There is a page that explains a template and a command that agents run (F17).

## 1. Features, by the user's goal

42 features: 22 BUILT, 12 PARTIAL, 5 PLANNED, 3 IDEA.

| # | Feature | Status | Where, or what is missing |
|---|---|---|---|
| | **Learn and understand** | | |
| F1 | Home: the idea in 30 seconds, then deeper steps ❄ | BUILT | `/en/`, `shell/ladder.js`. Long page; the study is far down (critique §5) |
| F2 | Case page: question, findings, how we know, cost | BUILT | `/en/case/wlf-propaganda/`, also `/fa/` |
| F3 | Basics pages (science, open science, open source) | BUILT | `/en/what-is-science/` and two more |
| F4 | Narrated videos ❄ | PARTIAL | One 30 s draft on the home; a 59 s pilot not published; six withdrawn. No person has listened |
| F5 | Wiki topic pages ❄ | PARTIAL | `/en/wiki/`, 96 topic pages. The length and difficulty setting (DESIGN 1a) is not built |
| F6 | Knowledge tree: learn a topic with its prerequisites ❄ | IDEA | `osos/I-017` to `I-020`. Opened today as two projects with placeholders only (flow c) |
| | **Read research** | | |
| F7 | Paper reader | BUILT | `/en/wlf-overview/`, `reader/` |
| F8 | Full history of a paper and a project in Git | BUILT | `/git/osos/wlf-propaganda` (live). The only remote is on the same machine |
| F9 | Project page with the seven doors | BUILT | `/en/projects/<slug>/`, `shell/project.js`, `/api/doors.json` |
| | **Take part and criticise** | | |
| F10 | Message to the author ("Say something") | PARTIAL | `say/server.py`, `shell/say.js`. Live shows "opens soon"; open on the preview only |
| F11 | Problems: raise, "me too", synthesis, answer in four words | PARTIAL | `/en/problems/truth-about-iran-online/`. One problem, zero real reactions, no owner date, sending closed live |
| F12 | Chip in: an invited expert replies on a record ❄ | PARTIAL | Preview only: `/en/field/`, `/en/record/<id>/`, `tools/chipin.py`, `tools/field.py` (not committed). Missing: the author's approve and answer step in the dashboard; `site/chipin.yml` says `live: false`; three questions to the author open |
| F13 | Review a paper in the editor (comments, suggestions) | BUILT | `/edit/`, invite only. The supervisor has not used it yet |
| F14 | Deliberation to find common ground (Pol.is style) ❄ | IDEA | `osos/I-003`, `osos/I-012` |
| F15 | Accounts and open sign-up | IDEA | Open question `osos/Q-013` |
| | **Propose and run a project** | | |
| F16 | Proposal template (eight plain questions) | BUILT | `/en/start-a-project/`, `docs/proposal-template.md` |
| F17 | **Start a project** | PARTIAL | The template page (F16) plus `tools/new_project.py`, a command line that only agents and the author's terminal can run. No button, no form, no account |
| F18 | Three-question form, the author approves in the dashboard | PLANNED | `PROJECTS-FLOW.md` way 3; `osos/I-013` |
| F19 | Self-service: "Use this template" on the code host | PLANNED | `PROJECTS-FLOW.md` way 2; needs open sign-up (F15) |
| F20 | Project package (nine parts) and its checker ❄ | BUILT | `tools/check_project.py`, `tools/project_template/`. 18 of the 21 projects it checks fail today, which is the honest result |
| F21 | A proposal names the problem or requirement it answers ❄ | PARTIAL | The checker enforces `answers:`; five requirement records and one problem exist. Empty for most projects, including both knowledge tree projects |
| F22 | Consultation open at every stage ❄ | PARTIAL | A `consultation:` field in the proposal. It points at F10, which is closed |
| | **Fund** | | |
| F23 | Funding shown per proposal; "looking for funding" list ❄ | PARTIAL | `funding:` in the proposal front matter, a list on `/en/projects/`. One project has an entry. No way for a funder to add one |
| F24 | Pledges and commitments in the public ledger ❄ | PLANNED | `PLAN-2026-12-11-DELIVERABLES.md` B3, C3. No payment handling is planned at all |
| | **Deliver and verify** | | |
| F25 | Deliverables file and the deliverer's commands (start, ready with evidence and test steps) ❄ | BUILT | `tools/deliverables.py`, `site/projects/<slug>/deliverables.yml`, `tests/test_deliverables.py` |
| F26 | Public status of each deliverable | BUILT | Project pages, `/api/deliverables.json`. Today: 17 planned, 3 in progress, 5 ready, 0 approved |
| F27 | Approve, request changes (with a note), undo ❄ | PARTIAL | `dashboard/server.py` (`/api/deliverable`), buttons on the preview's project page only (`tools/deliverables-actions.js`). Never used on a real item: no approval event exists. The dashboard's own "Test & approve" list from the plan is not built; it links to the preview |
| F28 | Other people in the roles: a verifier who is not the deliverer, a named funder, "done" set by a person ❄ | PLANNED | `PLAN-2026-12-11-DELIVERABLES.md` A, C2. Today all roles are the author |
| | **Author and edit** | | |
| F29 | Collaborative editor, phone and desktop | BUILT | `/edit/`, `editor/` |
| F30 | Personal invite links, pseudonyms, double-blind review | BUILT | `tools/invite.py`, `editor/pseudonym.py` |
| F31 | Translation, English and Farsi ❄ | PARTIAL | `/fa/`, `tools/translate.py`. Some pages only; no Farsi speaker has checked any |
| F32 | The author's workbench (agents, results, costs, messages) ❄ | BUILT | `dashboard/`, local only |
| | **Find and navigate** | | |
| F33 | Search in the top bar | BUILT | `shell/topbar.js` |
| F34 | Projects finder (by problem, by need, by topic) ❄ | BUILT | `/en/projects/` |
| F35 | Explorer and map ❄ | BUILT | `/explore/`, `/en/idea-map/` |
| F36 | Machine access ❄ | BUILT | `/api/graph.json`, `/api/projects.json`, `/llms.txt`, `/mcp` |
| | **Transparency: costs and provenance** | | |
| F37 | Public costs (money, time, AI use) | BUILT | `/en/finances/` |
| F38 | Provenance: which model, which prompt | BUILT | `/en/provenance/`, `provenance.yml` per project |
| F39 | Decisions, and what was tried and dropped | BUILT | `/en/decisions/`, `/en/explorations/` |
| F40 | Earlier versions of the site | BUILT | `/versions/` |
| F41 | "Checked by a person" marks that are true | PARTIAL | Every page says "AI draft, not reviewed". How a page becomes reviewed is open (`osos/Q-011`) |
| F42 | Threat model and a backup off the machine | PLANNED | `CRITIQUE-2026-12-11.md` §6 item 5. Not frozen: it is one of the five things to do |

## 2. Roles

One person may hold several roles. Today the author holds all of them except deliverer.

| Role | Who | Needs an invite or account | Exists today |
|---|---|---|---|
| Visitor (layman) | Anyone with the link, on a phone | No | Yes, read only |
| Learner | A visitor who goes deeper on a topic | No | Partly (F3 to F5) |
| Expert or reviewer | A known person, invited by the author, shown under a pseudonym | Personal link | Editor: yes. Chip in: preview only |
| Contributor or proposer | Someone with a problem, idea or proposal | Planned: none, or an account | No way in (F17 to F19) |
| Funder | Pays or gives time for a proposal; public | Not designed | Only the author, by hand |
| Deliverer | A person or an AI agent, always named as such | Agents: repository access | Agents only |
| Author or maintainer | Owns a project; approves, answers, publishes | Local machine | Yes |

## 3. User stories

Status is the status of the feature for that story, not of the idea.

| # | Story | Acceptance | Feature | Status |
|---|---|---|---|---|
| U1 | As a visitor, I want to know in one screen what this is, so that I decide to stay | After the first screen I can say what OSOS is and what to tap next | F1 | BUILT, untested with a person |
| U2 | As a visitor, I want one study explained plainly, so that I can say what was found and how we know | Phone, unhelped, five minutes: I state the finding and one reason | F2 | BUILT, untested |
| U3 | As a learner, I want to choose how long and how hard an article is, so that I am not lost or bored | One setting on the same article; plain by default | F5 | PARTIAL |
| U4 | As a visitor, I want to say "me too" or write to the author, so that my problem counts | Sent in under a minute, no account; I see what happens next | F10, F11 | PARTIAL (closed live) |
| U5 | As an invited expert, I want to see what was decided, open and dropped in my field, so that I do not repeat it | Any record within three taps of my link; a dropped item gives its reason | F12 | PARTIAL (preview) |
| U6 | As an invited expert, I want to say what is wrong or missing on a record, so that it is corrected with credit | One useful reply within ten minutes; shown under my pseudonym after approval; an answer in one of four words | F12 | PARTIAL (no answer step) |
| U7 | As a reviewer, I want to comment and suggest on a paper without my name shown, so that I can be frank | Ten comments, none lost, name nowhere public | F13, F30 | BUILT, unused |
| U8 | As a proposer, I want to start a project from the site without a terminal, so that my idea has a page | A button on Projects; three questions; a page marked "unreviewed" after approval | F17, F18 | PARTIAL / PLANNED |
| U9 | As a proposer, I want my proposal tied to a problem, so that people see why it exists | The project page shows the problem it answers; the checker passes | F21 | PARTIAL |
| U10 | As a funder, I want to see what a proposal costs and commit to it in public, so that work can start | My commitment and its state (pledged, committed, paid) on the page and the ledger | F23, F24 | PARTIAL / PLANNED |
| U11 | As a deliverer, I want to mark a deliverable ready with evidence and test steps, so that someone can check it | The command refuses without a link, steps, minutes and evidence | F25 | BUILT |
| U12 | As a funder, I want to try a deliverable and approve it or ask for changes, so that "done" means I checked | Try it, Approve or Send back with a note, Undo; the page shows who approved and when | F27 | PARTIAL (never run for real) |
| U13 | As a deliverer, I want sent-back items listed first, so that rework comes before new work | `deliverables.py list --status sent_back` shows note, who, when | F25, F27 | BUILT, never exercised |
| U14 | As anyone, I want to see what a project cost and who or what wrote each part, so that I can judge it | Costs and model per project, linked from its page | F37, F38 | BUILT |
| U15 | As the author, I want nothing marked "reviewed" or "approved" unless a person did it, so that the site is honest | A hand-typed approval fails the check; pages say "AI draft" | F41, F27 | PARTIAL |

## 4. User flows

### a) A layman's first visit (phone)

1. Opens the link. Sees the name, 58 words and a 30 s video marked "draft, not yet heard by a person". Works.
2. Scrolls. Sees the five schools of open science as cards. **Breaks:** this explains the literature, not his question; the real study is far below.
3. Taps "Cases" or finds the case. Sees a question, three findings, how we know, the cost. Works; this is the strongest page.
4. Wants to react. Sees "Writing to the author opens soon". **Breaks:** the visit ends with nothing he can do (F10).
5. Opens "All parts" or the map. Sees "318 items", kinds such as Goal, Way, Claim. **Breaks:** a view for the makers, one tap from every page.

No person has walked this flow. Item 1 of the critique (the phone test) is the check.

### b) An invited expert chips in (`PLAN-2026-12-11-CHIP-IN.md`)

1. The author runs `tools/chipin.py create --field <topic> --question "..."`. Works, in a terminal.
2. The author sends the link in his own messenger. **Breaks:** the link only opens on the preview, on the author's machine; `live: false`.
3. The expert opens it. Sees "You are here as <pseudonym>", the field title, the author's question, three lists: Decided, Still open, Tried and dropped. Built on the preview (10 fields).
4. Taps a row, reads the record, picks "Something is wrong", "Something is missing" or "I agree", sends. Built on the preview; refused without an invite.
5. The author reads the reply with the record's title above it, approves, answers in one of four words. **Breaks:** not built; replies wait in a private queue.
6. The expert returns and sees "the author answered 2 of your 3 replies". **Breaks:** depends on step 5.

The plan's own objection holds: for two experts a 30-minute call is faster. Frozen.

### c) Propose → fund → deliver → verify → changes requested → done

Worked example: **Human knowledge tree** (`human-knowledge-tree`) and its first part **Knowledge tree: education science and open science** (`knowledge-tree-education-open-science`). The author is proposer, funder and verifier; AI agents deliver. Another agent is creating both now, so the state below is a snapshot of this evening.

| Step | What the person sees | Today, for the example |
|---|---|---|
| 1 Problem | A problem or requirement page | Five requirement records and one problem exist. The example names none yet |
| 2 Proposal | A proposal page: what, why, cost, deliverables, which problem it answers | The file exists and says "Not written yet"; `answers: []`. **Breaks:** `check_project.py` fails for both |
| 3 Consultation (any stage) | "Say something about this project" on the page | **Breaks:** "opens soon" (F10). Consultation is a field in the file, not something a person can do |
| 4 Funding | "Funded by <who>: <amount>, committed" | The page says "Funded by the author"; the proposal has `funding: []` and there is no ledger file. **Breaks:** the public claim has no record behind it; a funder other than the author has no way in |
| 5 Delivery | A table: deliverable, criterion, status | `deliverables.yml` is an empty list. Once filled, agents use `start` and `ready` (works) |
| 6 Verification | On the preview: "Try it", numbered steps, about n minutes | Works on the preview for other projects (5 items ready). **Breaks:** only on the author's machine; nobody else can be verifier |
| 7 Approve or changes requested | Approve; or Send back with a note; Undo | Built, with tests. **Breaks:** never used on a real item, so the round trip (note → rework ticket → ready again) is unproven |
| 8 Done | "n of n approved by a person"; project set to done by a person | The count is shown. Setting "done" is by hand in the file |

Pushing back on the example: the knowledge tree is `osos/I-017`, which the critique froze, and it is not on the path of the one thing to prove (a stranger understands one study). Starting it "for efficiency" is the pattern the critique names: a remark becomes a project. As a worked example it is fine; as work it competes with the phone test.

### d) Start a project yourself

| Step | In `PROJECTS-FLOW.md` | Exists today |
|---|---|---|
| 1 Find where | "Open a project" button at the top of `/en/projects/` | No button. `/en/start-a-project/` exists and says "Sending is not open yet" |
| 2 Say what you want | Three questions in a form (way 3), or "Use this template" with an account (way 2) | Eight questions to copy and send to the author by other means |
| 3 It becomes a record | A request in the author's dashboard; Approve runs the tool | The author or an agent runs `tools/new_project.py --title ... --summary ...` in a terminal |
| 4 The project exists | Its own repository with `project.yml`, found by the build | A folder in the main repository with nine parts as placeholders, registered in the map; a mirror to the code host is separate |
| 5 It is visible | Page marked "unreviewed" until approved | Visible on the preview after a build; live only after a publish |

What the plan needs from the author and never got: a token for the code host (A-011), open sign-up (A-012), a form route on the public server (A-013). The plan and the tool have also diverged: the plan says one repository per project, the tool writes a folder in the main repository.

## 5. The gap list for flows (c) and (d)

Ordered by how much of the flow each one blocks. One line each.

1. **F27 Approve and request changes, run once for real.** The whole verify loop is built and has never carried one real deliverable. ❄ frozen (deliverables lifecycle and approve flow).
2. **F17/F18 A way to start a project without a terminal.** One button, three questions, approval in the dashboard. Not named in the freeze, but it is a new surface and falls under "nothing new until a named person has used the last thing"; needs A-013.
3. **F21 Every proposal names what it answers.** 18 of 21 checked projects fail, both example projects included; without it "propose" has no start. ❄ frozen (lifecycle); filling `answers` for the example is data, and the author's call.
4. **F23/F24 A funding record that matches the page.** "Funded by the author" is shown with no entry behind it; pledges are not in the ledger. ❄ frozen (lifecycle), and needs the finance owner.
5. **F22/F10 Consultation a person can use.** The Say box is closed on the live site, so "consultation at any stage" is a field, not a feature. Needs the author's answer (A-018); the invited version is ❄ frozen (chip-in).

Not in the five, and the real limit: **F28**. Every role is the author, so the flow has been designed for people who are not here. The critique's answer stands: the first stranger comes before the platform.
