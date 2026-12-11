# Plan 2026-12-11 (pm): proposal → funding → delivery → test & approve, and the project package

Spec by claude-fable-5-2 (AI). Not built. Sources, the author on 2026-12-11: "so that project has deliverables, now
I can test the deliverables, and approve it and it's done like that"; "it's a project that has to have a git repo in
our system, explanations, ideas, citations etc"; "plus a proposal ... that gets connected to a requirement/problem";
"that's a feature of the platform, like if someone makes a proposal, someone funds it, then they deliver, it needs to
be verified etc and maybe changes requested, and always there could be the consultation process etc".
Marks: **[decided]** = decided here by the architect, the author can overrule; **[author]** = needs the author.

## A. The platform model (for anyone, not only the author)

**Roles.** Proposer; funder; deliverer (a person or an AI agent, always named as such); verifier (a person, never
the deliverer); the public (consulted). One person may hold several roles; the record says which.

**Lifecycle.** Each step is a versioned file in the project's own Git repository, so the history is public.

| Step | Record | Reuses | New |
|---|---|---|---|
| 1 Problem or requirement | `site/problems/<id>.yml`; graph records of kind problem; stories (`dev/stories.yml`); goals (VISION 3) | all exist | link form `goal/<n>`, `story/<id>` |
| 2 Proposal | `<slug>-proposal.md`, front matter `answers:` (at least one link to step 1) | `docs/proposal-template.md`, proposal pages | `answers:`, checked |
| 3 Consultation | open at every step; never blocks unless the proposal sets `consultation.blocking: true` | Say box and `site/messages`, problem reactions and synthesis (`tools/problems.py`), editor comments; Pol.is later | fields + display only |
| 4 Funding | pledges and commitments, public, no payment processing | finances ledger and page | `funding:` list in the proposal |
| 5 Delivery | `deliverables.yml`, status `building` → `ready` with evidence and test steps | tickets, agent results, shots, commits | the file, section B1 |
| 6 Verification | a person other than the deliverer tries it; pseudonym shown where the review rules ask for double-blind | review rules, `tools/people.py` pseudonyms, editor suggestions for text | Test & approve, B2 |
| 7 Approve / changes requested | `approved`, or `sent_back` with a note → back to step 5 | Accept / Send back / Undo pattern, events log | applied to deliverables |
| 8 Done | every deliverable approved → the project may be set to `done` by a person | graph status, decisions log | progress line |

**[decided]** B is the single-user case of A: today the author is proposer, funder and verifier, agents deliver.
Role fields are in the data from day one; multi-user later is configuration (`people`, roles), not a redesign.
**[decided]** Builder item B0 adds the table above (shortened to 12 lines) to `docs/VISION.md` section 5 and the
file formats of B1 and B3 to `docs/DESIGN.md`. **[author]** Is "verifier is never the deliverer" a hard rule when one
person does both (for example the author records the native-speaker ratings himself)? Until answered: allowed, and
labelled "delivered and approved by the same person" everywhere.

## B1. One source of truth: `site/projects/<slug>/deliverables.yml` **[decided]**

Per project, in Git, inside the folder that is already mirrored to `osos/<slug>`. Written by `tools/deliverables.py`
and by the dashboard (file lock, atomic write, as for `plan.csv`). A header comment, then a list:

```yaml
- id: F1                      # unique in the project; cited as video-explanations-farsi/F1; no global numbers
  title: "Voice comparison with licences"
  criterion: "Every candidate voice has its licence read from the model card and a program check on the same script"
  due: null                   # the old "Due" column, verbatim (M1, "done in draft; final at M1")
  glance: null                # wording of the "at a glance" bullet, verbatim, if the page had one
  meets: [{ref: "problem/<id>", part: "which part of it this delivers"}]   # every ref must be in the proposal's answers
  test: {open: "<url or repo path>", steps: ["Open ...", "Listen to ..."], minutes: 5}
  status: building            # planned | building | ready | approved | sent_back
  status_note: "done for 9 voices (AI draft)"    # the old status wording, verbatim
  delivered_by: []            # ids from config people; kind agent or person
  evidence: [{shot: "2026-12-11/..png"}, {link: "doc:video/RESULTS.md"}, {commit: "338ac32"}]
  tickets: []                 # ids in dashboard/plan.csv
  results: []                 # ids in dev/deliverables.yml (agent work results, R-6101 ...)
  approved: null              # {by: al, at: "<ISO time>"}; only written by the dashboard for a person
  history: []                 # {at, by, from, to, note, prev}: one entry per change; prev allows Undo
```

- **Table on the page.** `tools/deliverables.py render` rewrites what is between `<!-- deliverables:table -->` and
  `<!-- /deliverables -->` (and `deliverables:glance` for the bullet lists) in the file named by `project.parts.
  deliverables_in` in the project page's front matter. Columns: ID, Deliverable, Acceptance criterion, Due (if any),
  Meets, Status. `render --check` runs in a build hook (`tools/build_hooks/deliverables.sh`) and in `publish.sh`
  through it: the build fails if page and file differ. Nobody edits the table by hand.
- **Status as the public reads it.** planned: "Planned" · building: "In progress, AI draft" (plus status_note) ·
  ready: "Ready to test, AI draft, not checked by a person" · sent_back: "Changes requested on <date>" · approved:
  "Approved by the author on <date>" (name from config `user.public_name`, default "the author"). Under the table:
  "<n> of <m> approved by a person". The same numbers go to `dist/api/deliverables.json`.
- **Truth guard.** `tools/deliverables.py check` fails if `approved.by` is not a person in the dashboard config, if
  no `deliverable.approve` event with the same id and time is in `dev/events.jsonl`, or if a `ready` item lacks
  `test.open`, at least one step, `minutes`, or evidence. An approval typed into the file by hand does not pass.

## B2. Dashboard: "Test & approve" **[decided]**

- **Where.** Results gets a new first segment "Test & approve" (`#results/test`; per project `#results/test/<slug>`
  with one chip per project that has items). Now gets a panel "Test & approve <count>" above "To review", with the
  first three cards and "All". One tap from Now. "To review" stays as it is and gets the sub-line "work results from
  agents"; the two lists are never mixed. Config key `project_deliverables` (the key `deliverables` is taken).
- **One card.** Project and id (`video-explanations-farsi/F1`), title; "Meets: <problem or requirement title>" (one
  line, linked); the criterion; a "Try it" button (`test.open`, new tab) with "about 5 minutes"; the numbered steps;
  evidence shots as thumbnails (enlarge as elsewhere), links and commits; "Delivered by <agent> (AI)"; the linked
  tickets and results. Buttons: **Approve**, **Send back** (opens a note field, note required), then **Undo** in
  place and in "Since you were here". Segments: Ready to test, Sent back, Approved, All; planned and building items
  are listed under All without buttons.
- **Approve** (`POST /api/deliverable {project, id, verdict: approve}`): status `approved`, `approved {by, at}`, a
  history entry, a `deliverable.approve` event, an activity line; then `render` for that project so the page in the
  working copy changes at once. It goes live with the next publish, as other dashboard writes do.
- **Send back** (`verdict: sendback, note`): status `sent_back`, history entry with the note; every linked ticket
  is set to To do with "Sent back by <name>: <note>" in front of its note (same code path as `review()`); with no
  linked ticket a new ticket "Rework <slug>/<id>: <title>" is created and linked. **Undo** restores status, tickets
  and note from `prev`, and removes a ticket that the send back created.
- The server refuses approve for an item that is not `ready` (a sent-back item must be made ready again first),
  and for a caller that is not the configured person. No endpoint sets `ready`: that is the agents' tool (B4).
- Funding and consultation are shown on the card's project line only as text ("Funding: the author's own money and
  time", "Consultation: open, 0 messages"). No buttons.

## B3. The project package: one layout, one checker **[decided]**

A project is a complete unit in `site/projects/<slug>/` of the main repository, mirrored to `osos/<slug>` on our
code host by `tools/mirror_projects.py`. File names carry the slug because page addresses come from file names.

| Part | File | On the site | Required |
|---|---|---|---|
| Home and manifest | `<slug>.md`, front matter `project:` (existing) plus `parts:` (file per part, when a name differs) | `/en/projects/<slug>/` | yes |
| Proposal | `<slug>-proposal.md`; front matter `answers: [refs]`, `proposer`, `funding: [{funder, what: money or time, amount, currency, state: pledged, committed or paid, at}]`, `consultation: {open, blocking, where}` | own page; chain shown on the home | yes |
| Explanations | `<slug>-idea.md` (30 s), `<slug>-1min.md`, `<slug>-explanation.md` (5 min), `<slug>-details.md` (deep) | own pages, each ending in one "Go deeper" link | yes |
| Records | `<slug>-records.md`: ideas, problems, questions and decisions of scope `<slug>`, in the format of `site/decisions.md`, indexed in `site/map/graph.yml` | own page; the map | yes, may say "none yet" |
| Citations | `references.bib`, one per project, listed in `site/myst.yml` once it has an entry; keys unique across projects | cited with the existing MyST citations | yes, may be empty |
| Deliverables | `deliverables.yml` (B1) | generated table | yes |
| Finances | `site/finances/<slug>.yml` (stays there; added to the project's paths in `projects/repos.yml`) | finances page | yes |
| Provenance | `provenance.yml`: per file `made_by`, `prompt`, `human_reviewed`, `reviewed_by`, `at` | provenance page | yes |
| Code and data | as listed in `projects/repos.yml` | repository | no |

- **Chain on the home**, generated between `<!-- package:chain -->` markers: "Problem or requirement: <titles> →
  Proposal → <n> deliverables, <k> approved by a person", then one line per part with a link or "not written yet".
- **Placeholders.** A part that does not exist yet is a file with front matter `placeholder: true` and the one line
  "Not written yet." It is not added to the site menu. Nobody, person or agent, fills a part with invented text or
  invented citations to make the checker pass.
- **`tools/check_project.py <slug>`** (`--all`, `--json`): per part `ok`, `placeholder` or `missing`. Exit 1 when a
  required part is missing, when the proposal's `answers` is empty or names a record that does not exist, when a
  deliverable has no `meets` ref inside `answers`, when `deliverables.py check` fails, or when a listed part is not
  in the mirror paths. Placeholders are counted and only fail with `--strict`. Accepted `answers` refs:
  `problem/<id>` (`site/problems/`), `<scope>/P-nnn` of kind problem, `story/S-nn`, `goal/<n>`. A record of kind
  `issue` (a platform or code problem) is not accepted.
- `tools/new_project.py` creates the whole layout from `tools/project_template/` (placeholders, empty lists).

**Pilot, state today.**
- `video-explanations`: has home, 5 min (`-explanation.md`, 4 citations taken from other bibliographies), deep
  (`-details.md`, table D1 to D7 without a status), repository. Lacks: a proposal file (the three pages together are
  the proposal; `parts.proposal` points to the home, no text is moved), `answers` (it addresses `osos/P-005`, which
  is typed issue, and `osos/Q-016`, a question), 30 s, 1 min, records of its own scope, `references.bib`,
  `deliverables.yml`, a ledger in `site/finances/`, `provenance.yml`.
- `video-explanations-farsi`: has home with table F1 to F6, ledger (one empty entry), repository. Lacks: proposal,
  `answers`, all four explanation levels as files, records, `references.bib`, `deliverables.yml`, `provenance.yml`.
- Both therefore fail the chain check after the build, and that is the honest result. **[author]** Which problem or
  requirement do the two video projects answer? Options the builder puts in `dev/questions.yml` (one question): a
  new problem record written from the Farsi page's own "The problem" section; `osos/P-005` retyped as a problem;
  a goal of VISION 3. The builder creates no problem record on its own.
- **[author]** Funding: pledges as a new entry kind in the ledger needs a change in the finance code (not touched
  now). Until then `funding:` lives in the proposal and the ledger keeps real costs only.
- Other projects: `check_project.py --all` report in `dev/handoff/package-report-2026-12-11.md`, nothing changed.

## B4. Agents' side **[decided]**

- `tools/deliverables.py ready <slug>/<id> --open <url> --step "..." [--step ...] --minutes N --evidence <shot,
  link or commit> --by <agent id> [--ticket t] [--result R-n]` is the only way to `ready`; it refuses without all of
  them, and refuses to touch an `approved` item. `start <slug>/<id> --by` sets `building`. No `approve` command.
- Sent-back items: `tools/deliverables.py list --status sent_back` (note, who, when, tickets), the same list in
  `/api/status` under `project_deliverables.sent_back`, and the To do tickets in `plan.csv`. One line is added to
  `dev/handoff/coordinator.md` and `dev/instructions.md`: read this list each cycle, before new work. After rework
  the agent runs `ready` again with new evidence; the history keeps the earlier round.

## B5. Migration **[decided]**

`tools/deliverables.py migrate [--dry-run]` over every folder in `site/projects/` (cross-checked with `projects/
repos.yml`). It reads tables with a header starting `| ID |` and "Deliverables" bullet lists with bold ids, and
writes `deliverables.yml` with title, criterion ("Measure" and "Acceptance criterion" both map to it), due and
glance verbatim, then replaces the table with the markers and renders. Found today: `video-explanations-farsi` F1
to F6, `video-explanations` D1 to D7 (details) plus glance, `collaborative-editor` D1 to D5 plus glance,
`dev-dashboard` D1 to D3 (bullets, criterion empty and reported). `explaining-propaganda` has "Possible
deliverables" without ids: reported, not migrated. Projects without a table get an empty list.
Status mapping: no status, "not started", "not published", a bare month → `planned`; "started, unreviewed", "in
progress", "done in draft", "done for 9 voices (AI draft)" → `building` with the wording in `status_note`; anything
unknown → `planned` and listed in the report. Nothing becomes `ready` (no test steps exist) or `approved`. `meets`
stays empty. After migration the rendered table differs from the old one only by the Meets and Status columns;
the script prints the diff per page.

## B6. Builder items

All shots in `dev/shots/2026-12-11/pm/deliv/`. Dashboard shots are taken on a copy of the data (the demo config),
never by approving a real deliverable.

| Item | Owns | Done when | Shots |
|---|---|---|---|
| B0 docs | `docs/VISION.md` section 5, `docs/DESIGN.md` (additions only) | lifecycle table and file formats are there; no other section changed | none |
| B1 data and tools | `tools/deliverables.py`, `tools/check_project.py`, `tools/project_template/`, `tools/build_hooks/deliverables.sh`, `tests/test_deliverables.py`, `site/projects/*/deliverables.yml`, the marked blocks in project pages, `tools/new_project.py`, `projects/repos.yml` (added paths only) | migrate is idempotent (second run changes nothing); old and new tables differ only as stated; `render --check` fails on a hand edit; `check` rejects a hand-typed approval and a `ready` without steps; the site builds | `page-farsi-table.png`, `page-video-details-table.png`, `migrate-diff.png` |
| B2 dashboard | `dashboard/index.html`, `dashboard/server.py`, `dashboard/README.md`, `dashboard/config.example.json`, `dashboard/demo/`, `tests/test_workbench_deliverables.py`; one key in `dashboard/config.json` | from Now, one tap reaches a ready card; the card shows Meets, criterion, Try it, steps, shots; Approve, Send back with note and Undo each round-trip in file, ticket, events and page; approve of a non-ready item returns 400; usable at 375 px; the Try & compare tab, the cost views and "To review" render as before (existing tests and `tools/check_workbench.py` pass) | `now-panel-1366.png`, `now-panel-375.png`, `card-ready-1366.png`, `card-ready-375.png`, `sendback-note.png`, `approved-undo.png`, `sentback-ticket.png`, `try-tab-unchanged.png`, `page-approved-label.png` |
| B3 pilot package | new files in `site/projects/video-explanations/` and `site/projects/video-explanations-farsi/` (not `scripts/`), their `package:chain` blocks, `site/myst.yml` (hidden pages only), one question appended to `dev/questions.yml`, `dev/handoff/package-report-2026-12-11.md` | every part of both projects is `ok` or `placeholder`, none `missing`; no sentence or citation was written that was not already on a page; the chain check fails only for the missing `answers`; `--all` report exists | `check-farsi.png`, `check-video.png`, `home-chain-farsi.png` |
| B4 agents | `dev/handoff/coordinator.md`, `dev/instructions.md` (one line each) | `ready` refuses without evidence or steps; `list --status sent_back` shows a sent-back demo item | `cli-ready-refused.png` |

Order: B1 → B2 and B3 in parallel → B4, B0. **Must not touch:** `shell/**`, the home, `site/what-is-*.md`,
`site/open-source-open-science.md` (home builder); `video/**` (Farsi video); `editor/**`; `tools/finances.py` and
`site/finances/**`; in the dashboard the Try & compare code (`renderTry`, options endpoints), the cost code
(`read_costs` and its views) and `review()` / `review_undo()`, which are called, not changed.

## C. Needs the author (collected)

1. Which problem or requirement the two video projects answer (B3). Until then their chain check fails.
2. May one person deliver and approve the same deliverable (A)? Now: yes, labelled.
3. Pledges in the ledger (B3) and who may be a funder: later, with the finance owner.
4. Public wording of an approval: "Approved by the author on <date>" (now) or the author's name.
5. Is consultation ever blocking by default? Now: never, unless a proposal says so.
