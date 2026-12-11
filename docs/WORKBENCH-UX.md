# AI dev workbench: UX design (Fable, 2026-12-11)

Task 3 of `docs/WORKBENCH-REVIEW.md`. Design only; nothing was built, published or clicked. The author approves this before any code.
Looked at today (read-only, 1440x900 and 390x844, all writes blocked): 11 flat tabs; Overview 3,753 px tall; Results "647 results (showing 150)", 9,032 px; Try & compare 14,008 px; Decisions 8,270 px. "Working now" showed 7 running, stream-C twice, none with a ticket. The header said "1 needs you" while 13 reviews waited. Screenshots are in `/tmp/claude-1000/s/999184848974/scratchpad/fable-dux/` (scratch folder; copy what should be kept).

## 1. Information architecture: 5 areas instead of 11 tabs
| Area | Holds | Replaces | Why |
|---|---|---|---|
| **Now** (home) | Needs you (questions + results to review), Working now, Since you were here | Overview, `#ask`, Activity | The daily ten-minute sitting happens on one screen |
| **Decisions** | Segments: Questions · Compare · Instructions | Decisions, Try & compare, Instructions | All three are "what I told the agents"; one card model for all |
| **Results** | Results grouped by stream and ticket; research and comparisons | Results, Research | A result is a deliverable, not a file |
| **Plan** | Roadmap (phases) on top, tickets under it, ticket page, Stories | Roadmap, Tickets | The roadmap is the tickets seen from further away |
| **System** | Architecture in three layers; every node opens a page | Architecture | The map of everything, and a door into each part |

- **Cut from the core:** Messages and "Open a project" become plugins. When switched on, Messages is a group in Now ("Messages to approve"); "Open a project" is a button in Plan. Also cut: the Activity tab. The raw log is "Full history" at the foot of Now. The Research tab's documents become results of kind `research`.
- **Navigation:** desktop, five tabs in the header; phone, a fixed bottom bar with the same five (no sideways scroll). The header pill counts questions plus reviews ("14 need you") and opens Now.
- **Addresses:** every item has one: `#decisions/A-021`, `#results/R-0412`, `#plan/t42`, `#system/p_wiki`. Old hashes redirect. A filter never survives leaving its area.
- **Instruct** button in the header on every screen: opens a small sheet whose target is pre-filled from where you are (this ticket, this node, this agent).

```
Desktop, Now                                              Phone, Now
+--------------------------------------------------+     +----------------------+
| Workbench  [14 need you]     as of 09:13 [Instruct]|   | Workbench  [14]      |
| Now | Decisions | Results | Plan | System          |   | NEEDS YOU            |
+------------------------------+-------------------+     | [question card A-021]|
| NEEDS YOU                    | WORKING NOW  5 live|    | To review (13)       |
| [question card A-021]        | stream-E  t42 2 min|    | [thumb] Finances  >  |
| To review (13)               | stream-C  -   8 min|    | [thumb] Editor    >  |
| [thumb] Finances page  j1  > | Quiet (1)  Stopped (2)| | WORKING NOW  5 live  |
| [thumb] Writing editor j4  > +-------------------+     | stream-E t42 2 min   |
| SINCE 10 Dec 08:14: Went live 6 · Decided for you 3 |  | SINCE 10 Dec ...     |
+--------------------------------------------------+     | Now Dec Res Plan Sys |
```

## 2. The six jobs (clicks counted from the open workbench)
| # | Job | Flow | Clicks |
|---|---|---|---|
| 1 | Answer what needs me | Now: the question card is the first thing → pick an option → **Save**. Note only: type → Save | 2 (1 with a note) |
| 2 | Review a result | Now: "To review" row (thumbnail, title, ticket) → result page with desktop and phone screenshots, live link, report → **Accept**; or Send back → type → Send | 2 (3 to send back) |
| 3 | See what agents do, and steer one | Now: Working now is visible with no click → Redirect on a row → type → Send | 0 to see, 2 to steer |
| 4 | See and change a decision made for me, or compare built options | Decisions (opens on "Decided for you", newest first; Compare is the same card with a screenshot and "Try it" per option) → pick another option → Save. Take it back later: Decisions → "Take back my answer" | 3 (2 to take back) |
| 5 | Understand the system and open a part | System → node → node page → Open on a view or page | 3 |
| 6 | Where are we, what is next | Plan: phases with progress, current phase open → ticket → its results | 1 to see, 3 to a result |

## 3. The decision card: one interaction model
One component renders questions, AI decisions and compare items (today there are two: one with Save, one that "saves at once" plus "Save note" under a lead that says "press Change").

```
[Area] [Needs you | Decided by AI | Answered by Al]  A-021 · asked 11 Dec
Question text
Context, at most 3 lines, then "more"
( ) Option A  [Recommended]         (o) Option B              ( ) Option C
    detail · Why? · Try it · shot       detail                    detail
Your note (can be the whole answer)  [..............................]
[ Save ]  [ Cancel ]   Not saved yet                 <- bar shows only when something changed
Saved 09:05 by Al · Undo · Take back my answer · Earlier (2)
Next: read by the agents at their next cycle  ->  Read by stream-C 09:12
```

1. **Picking never writes.** A click on an option, a tick or typing only marks the card "Not saved yet". Single choice and "choose any" follow the same rule.
2. **Save is the only write**, one button per card. It is enabled when an option or the note differs from what is stored. On a phone the bar sticks to the bottom of the screen.
3. **A note alone is a full answer.** The card then shows a tile "Your own answer" with the note as its text. No "Something else (note)" option exists; that label let A-020 save with an empty note.
4. **Saved means read back.** The server returns the stored record and the card redraws from that record, never from the draft. Failure shows "Not saved: reason. Your text is kept." Drafts live in localStorage and survive the 30-second refresh, a reload and an outage.
5. **Change** is the same action: pick another, Save. The earlier value moves to "Earlier (n)" with name, time, choice and note.
6. **Undo and Take back are one call.** "Undo" appears next to "Saved"; "Take back my answer" stays on every card answered by a person, for ever, and returns the card to its previous state (the AI decision, or open).
7. **Why?** opens the reason and sources under the option the AI chose.
8. **One help line per page, none on cards:** "Pick, then Save. Nothing is stored until you save; everything can be taken back."
9. **Compare items** add "Drop" and "More like this" as marks on an option; they are also stored only by Save. Picked and dropped items collapse to one line. The item's state is derived from the option in use, never stored twice.
10. **Order and filters:** Needs you, then Decided for you (unseen), then the rest, newest first. Filters: Needs you · Decided by AI · Answered by me · All. Withdrawn questions show only under All.

## 4. Results
- **A result is one deliverable an agent declares**: `{id, ticket, stream, title, kind: build|research|comparison, shots[], links[], by, at}`. Screenshots are attachments of a result, never results themselves (today 565 screenshots and every Markdown file are listed as results).
- **Segments:** To review (default) · Accepted · Sent back · Research and comparisons · Everything.
- **Grouping:** stream → ticket → results, newest first at every level. A group header shows stream, ticket title, count and the newest date. Groups after the first three are closed.
- **Result row:** up to three thumbnails (desktop and phone side by side), title, who, when, Live link, Report, verdict. A result without a screenshot says "No screenshot" in the thumbnail's place.
- **Result page** (`#results/<id>`): large screenshots with previous and next, the report in the document viewer, ticket and decision links, **Accept** / **Send back** (only on finished work, both with Undo).
- **Comparisons** open as one table (options as columns, criteria as rows, sources linked) with the decision card it led to underneath.
- **Everything** keeps today's search and filters; files with no ticket sit under "Unfiled", grouped by name prefix. It never loads more than 60 items at a time.

## 5. Working now
- **Derived from `activity.json` only**: one row per agent (`who`), showing its newest open entry. An agent can never appear twice.
- **Row:** agent, ticket as a link (or "no ticket"), what, started, last report. Buttons: **Redirect** and **Ask to stop**. Both write an instruction aimed at that agent, and the row shows "Sent 09:14, not read yet" until the agent acknowledges. The label says "Ask to stop" because the workbench cannot stop a process.
- **Stale:** no report for 30 minutes turns the row grey with "quiet for 45 min". After 2 hours it moves to a closed line "Probably stopped (2)" with **Clear** (Undo available). The pill counts live rows only.
- **Empty:** "No agent is running. Last finished: stream-A, 08:40, Versions page" with a link to that result.
- The panel states its data time ("as of 09:13"). If the data is older than 2 minutes, it says so in the same place.

## 6. System (architecture) with openable nodes
- Three layers stay: Platforms → Technology → Infrastructure, with the cross-cutting rules as a strip. First click selects a node and highlights what it uses and what uses it; the side panel gets one primary button, **Open page**. On a phone the layers are three lists, and a tap opens the page directly.
- **Node page** (`#system/<id>`), sections in this order, each hidden when empty: what it is and for whom · **Views and pages** (each with a thumbnail and a link that opens it) · Built on / Used by (links to other node pages) · Results (newest three) · Tickets (open first) · Decisions that touch it · Research. A node with nothing to open says "Nothing to open yet" and has no button.
- Node, ticket, result and decision link to each other by id, so the trace (S6) is one click in any direction.

## 7. Plan, Stories, and never blank
- **Plan:** a strip of phases with done/total, the current phase open; under it the tickets as a list (the board stays as a desktop option). The ticket page shows results, activity, cost, decisions and instructions. A status change gets the same Undo as everything else.
- **Stories:** a segment of Plan reading `stories.yml`: `{id, as, want, done_when, steps: [{text, shot}], tickets[], status}`. A story page shows its steps as a row of screenshots with pass or fail from the last smoke run. This is how a multi-step UX flow is specified, checked and shown.
- **Never blank:** the page shell is cached, so a reload during a restart draws the last data under a bar "Showing data from 09:13, reconnecting". A first visit with no server says "Cannot reach the workbench server" with Retry. Every area has an empty-state sentence. A panel that fails to draw shows "This panel could not be drawn" and the rest keeps working.

## 8. What "collaborative later" requires now
- **Identity from config:** `user: {id, name, role}`. No literal "author" in `server.py` or `index.html`. The interface writes names ("Answered by Al") and works out "me" by comparing ids. Agents are identities too: `{id, kind: agent}`.
- **Every write records** `by` (id) and `at` (ISO time with offset): answers, option marks, verdicts, instructions, ticket changes, clears.
- **Stable ids on everything addressable:** questions `A-`, compare items `O-`, results `R-`, instructions `I-`, stories `S-`, tickets, nodes, events `E-`.
- **One append-only event log** (`events.jsonl`: `{id, at, by, kind, target, prev, next}`). Undo, Earlier, "Since you were here" and later notifications all read it.
- **"Seen" lives on the server per user id**, not in one browser. Unreviewed results stay listed until they have a verdict.
- **Shapes that allow several people:** verdicts are a list per result, instructions carry `by` and `to`, filters say "mine", and `role` is stored but grants nothing yet.

## 9. Build tasks (Sonnet)
All tasks edit `dashboard/index.html` and `dashboard/server.py`, which are free **only after stream C hands off**, and after review task 5 (the Origin check). One task at a time, in this order. Screenshots at 375 and 1366 go in `dev/shots/<date>/workbench/`. Fable reviews each (at most five defects, one fix round).

| # | Task | Done when | Screenshot |
|---|---|---|---|
| B0 | Save test first (new file, can start now): type a note with no option, save, read it back from `questions.yml` on demo data | The test fails on today's defects or passes, and runs before every later task | terminal output in the report |
| B1 | Identity and event log: `user` in config, `by` and `at` on every write, `events.jsonl`, ids for results and instructions, "seen" on the server | `grep -n '"author"'` on both files returns nothing; every write endpoint adds one event with `prev` | `b1-events` (Full history listing names) |
| B2 | Shell: five areas, bottom bar on phone, item addresses, old hashes redirect, Instruct sheet, cached shell and the three empty or offline states | No sideways scroll at 375; a reload with the server stopped shows last data; first visit without a server shows the honest message | `b2-nav-375`, `b2-nav-1366`, `b2-offline` |
| B3 | Decision card (section 3) for questions, AI decisions and compare items; delete both old card functions | B0 passes; a pick alone writes nothing (file unchanged); Take back restores the AI decision after a reload; a draft survives a refresh | `b3-card-dirty`, `b3-card-saved`, `b3-note-only-375`, `b3-compare` |
| B4 | Now: Needs you (questions and reviews), Working now (section 5), Since you were here | The header count equals questions plus unreviewed results; one row per agent; a 3-hour-old row sits under "Probably stopped"; reviews stay across browser sessions | `b4-now-375`, `b4-now-1366`, `b4-stale` |
| B5 | Results (section 4): results model, segments, grouping, result page, verdict with Undo | "To review" lists only results without a verdict, grouped by stream and ticket; no bare screenshot is a result; the first screen holds at most 60 items | `b5-review`, `b5-result-page-375`, `b5-comparison` |
| B6 | System: Open page and node pages (section 6) | Every node opens a page; no dead Open button; node, ticket, result and decision link both ways | `b6-system`, `b6-node-wiki`, `b6-node-375` |
| B7 | Plan: phase strip, ticket list and page, status Undo, Stories from `stories.yml` (the 14 workbench stories as first data) | A status change can be undone; a story page shows its steps with screenshots | `b7-plan`, `b7-ticket`, `b7-story` |

Not in these tasks: the `log.py` fixes, schemas, README and the OSOS removal (review tasks 1, 2, 4, 9). B1 here replaces review task 11's event log; B3 is task 6; B4 and B5 are task 7; B2 covers tasks 8 (tab groups) and 10.
Open question for the author, the only one: should a compare item and a question share one list under Decisions (as designed here), or stay two separate areas?
