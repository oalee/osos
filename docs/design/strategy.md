# Strategy: vision, platform, system design v2, and the way there

Synthesis of three independent strategies written on 22 December 2026 by Claude (claude-opus-5-5), Codex (GPT-6) and Fable
(claude-fable-5-2), each without reading the others. Decisions taken by Claude where they disagreed, as the author asked
("decide, don't wait; everything can be undone in Git"). AI draft, not reviewed by a person.

## 1. The vision
**The collective intelligence of humanity, working on science together.** Problems are raised in the open, solutions found
and checked together, and every step stays on the record.
- **Learn:** anyone can understand an idea in their language, at their level, and follow it down to the evidence.
- **Check:** a claim comes with its evidence, its doubts, who checked it and why people still disagree.
- **Carry further:** when someone leaves, others pick up the open question, test a new answer and teach what changed. An
  idea outlives the person who brought it.

For a regular person: *if something here is wrong, you can say so, and it gets fixed in the open.* "Papers in Git" is how,
never the pitch.

**AI and open science.** Three places, never the headline, never "this makes AI safe": (1) a world problem in the record
(people fear AI; claims about AI can't be checked) with ideas and projects under it; (2) a property of the platform: every AI
contribution is labelled, attributable to a model, checked by people, and AI can propose and review but never decide;
(3) a research project: humans and AI doing research together, measured in the open.

**Not the vision:** a political platform, a journal, a wiki of everything, a social network, unchecked AI science, a new Git
host or editor. Seven infrastructures are means.

## 2. The platform
One connected record of items (problem, idea, question, project, paper, claim, person) and the changes people propose to
them; every screen is a view. The unit a reader returns for is **a question with a changing answer** (Codex): a paper is one
attempt, a project tries several, a lesson explains the current one and leads back into the work.

**The core loop:** read, doubt, propose, review, decide, release, credit, and the next reader sees the better version, the
trail, and the lessons that depend on it updated or marked as pending.

## 3. Does today's design fit? No (all three agree)
- A static-site generator with 33 to 36 build hooks and a private editor bolted on; pages written as strings; 38 to 40
  stylesheets. The cheapest output is a list, which is why the most repeated complaint is lists.
- Five stores with no shared model (graph YAML, Git branches and YAML threads, SQLite accounts, a JSONL queue, Forgejo). The
  doubt, the central object of the vision, lives outside the record.
- Two proposal mechanisms (papers built, records designed). One is needed.
- Provenance is a sentence on a page, not data: the human-and-AI testbed can't be measured.
- 46 of 60 switches off, each still costing tests and documents. Building speed was never the bottleneck.
- **A correctness bug (Codex):** accepting a language fix inside a proposal can mark its *claim* as accepted even when the
  paragraph carrying the evidence was declined. An editorial decision is not an evidence verdict. Fixed first (section 7).
- Operations below the promise: one home server, dynamic DNS, no independently rehearsed restore; the release script stages
  everything and pushes before building.

Worth keeping: the loop's semantics (private copy, first look, rounds, partial accept, credit), pen names with recovery codes,
paragraph anchors with a "lost its place" state, version tags, honesty labels, the page-map discipline, journey tests.

## 4. System design v2
**One core service owns one model. Git holds long texts and the public copy. Every screen is a view.**

```
Browser ── Web app (TypeScript, server-rendered) ── Core service ── PostgreSQL (records, proposals, people, events)
                                                         │      └── Git (papers; one repo per project; tag = version)
                      Editor (TipTap + CodeMirror + Yjs) ┘          object store (PDFs, figures, data, by content hash)
Workers (Python): render, import, analysis, video                   public export: every public row to Git, nightly
Forgejo: public mirror and code review                              Caddy: routes old and new side by side
```

### Storage: what lives where
| Data | Store | Why |
|---|---|---|
| Paper texts and versions | Git, tag = version, proposal = ref | few writers, long text; diff and fork are the point |
| Items, links, proposals, reviews, decisions, people, grants, events | PostgreSQL | many small rows, concurrent writers, constraints, transactions |
| Live co-writing state | Yjs, snapshot to Git on save | survives a crash; Git stays readable |
| PDFs, figures, datasets | object store, addressed by hash | large and immutable |
| The public copy of everything | nightly export of public rows to Git, plus a signed dump | anyone can clone the record: how ideas outlive us |

**Decided:** PostgreSQL rather than SQLite (Codex preferred SQLite until contention is measured). Reason: v2 is a new build
meant for many writers, and row-level security puts the privacy rule in the database where a forgotten filter can't leak
private review. Codex's mutation protocol is adopted as the rule for every write: operation keys bound to the actor and exact
request, stale revisions conflict, one transaction advances the pointer and records decision, credit and a pending event,
retries return the same receipt.

### The schema (about fourteen tables, Fable)
`item`, `item_text` (language is a column), `revision` (append-only, with `made_by`, `on_behalf_of`, `checked_by`),
`link` (addresses, works on, reports on, supports, doubts), `person` (human or AI, model), `credential`, `session`,
`grant` (a check constraint: an AI can't hold a deciding role), `paper`, `version`, `block` (stable paragraph ids),
`proposal` (one mechanism for a paragraph and a record), `review`, `note`, `decision`, and `event` (append-only: profiles,
credit, feeds, inbox, audit and the human/AI numbers are queries on it). An **assessment** is separate from a decision:
editorial verdict per edit, evidence verdict per claim revision (Codex). No certainty number from votes or AI confidence.

### Stack
| Part | Choice |
|---|---|
| Core service (model, access, proposals, Git, events) | **Rust** (axum, sqlx, gix): long-lived, holds the privacy rules, and the compiler is a reviewer AI builders can't talk past |
| Web interface, design system | **TypeScript** (SvelteKit, server-rendered; reading works without scripts): the UI will be redone, it needs the fastest loop |
| Editor | keep TipTap, CodeMirror, Yjs and the Node relay; a Rust relay later only if tests show a reason |
| Render, import, analysis, video | **Python**, where its libraries are unmatched |
| Search | PostgreSQL full text with Farsi normalisation first; Tantivy past about 100,000 items |
| Identity | one account everywhere (pen name, passkey or password, recovery codes, optional ORCID); the core is the sign-in provider for Forgejo too |

**Decided on Rust** (Claude and Fable for, Codex cautious): yes for the core, with Codex's condition: the first Rust slice is
small and measured (read API over the imported records), Python policy code keeps running until its port passes the same
tests, and a Rust part that doesn't beat its fallback is dropped.

## 5. Migration: take only the good features over
Route by route behind Caddy; each new page at a preview address beside the live one; v1 gets fixes only. Each move has an
owner, a parity test and a way back; acknowledged writes are never lost (backfill, watermark, replay, fence the old writer).
1. Ground: hosting, backup, rehearsed restore on another machine; safe release (build and check before any push).
2. Core read-only, importing today's records; the platform's own pages (section 6).
3. Design system and the new paper page.
4. Accounts in the core, one sign-in for old and new.
5. The proposal loop on the core, one paper first; old proposal screens retire.
6. Organize and discuss, proposals on records; build hooks deleted one by one.
7. Landing and vision last, showing the real product.
**Dropped unless a story asks for it back:** switched-off modules that no story needs, the dev dashboard, the separate
Explorer app, bake-off and variant trees, three renderers, per-page stylesheets.

## 6. The platform shows itself
The platform is project number one, so it gets the same tabs every project gets: **Overview · System design · Plan ·
Roadmap · Work · Issues** at `/en/projects/osos/` (Codex's choice of the existing home over a new portal; it matches the
author's rule that every project has a roadmap, a board and an issue tracker). The system design is generated from one
file, `system.yml` (component, purpose, state, stories served, source, evidence date), joined with facts from the running
system, so it can't drift; each card says what works today, what's next, and the evidence. The human/AI numbers live there.
How it works keeps the plain explanation and links here.

## 7. The way there: gates first
The 2027 plan is `docs/board/roadmap.yml` (quarters with results and gates). The next weeks:
| When | Work | Owner |
|---|---|---|
| Now | Fix the claim-state bug: separate editorial acceptance from evidence verdicts | Codex |
| Now | Access audit: for each of the 14 switches on, description vs config vs observed access; a second account and a revoked reviewer can't see the first person's work | Codex |
| Now | Safe release: build and check the final bytes before any push; a bad candidate stops; the previous release reopens | Claude |
| Now | v2 schema and a Rust core skeleton with a read API over imported records, measured against today's files | Codex |
| Week 2 | `system.yml` and the osos project's System design, Plan and Roadmap tabs | Codex |
| Week 2 | **Five outside readers** try the landing and a paper; answers written down | the author arranges, Claude runs |
| Weeks 2-3 | Design system, new paper page on v2, accounts | Codex, Claude |
| Week 4 | **Two outsiders complete a correction unaided** | the author arranges |
**Waiting for the author:** a rented server and domain (money), an independent person to hold a backup and witness a
restore, first-look and appeal cover, the five readers and the two outsiders. Without them the plan continues on fixtures,
and the gates stay closed.
