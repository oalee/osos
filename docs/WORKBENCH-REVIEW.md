# AI dev workbench: review (Fable, 2026-12-11)

Walked read-only with Playwright at 1440x900 and 390x844, every tab, all writes blocked; code and data read alongside.
Screenshots: `/tmp/claude-1000/s/999184848974/scratchpad/fable-dash/` (called `S/` below; a scratch folder, copy what you want to keep). No console errors, no horizontal overflow on any tab.
Not tested: every write path (answer, option, ticket, review, instruction, message) and a real server restart; those rows rest on code reading and a simulated outage.

## Stories

| # | Status | What I saw |
|---|---|---|
| S1 since you were here | Partial | Card exists, grouped and counted (13 to review, 6 live). "Seen" is a timestamp in this browser: a second visit showed "Nothing new" with 13 reviews still open. No per-device or server memory. |
| S2 working now | Fail | Shows 11 "running"; 12 open entries in `activity.json`, 11 with no ticket, two streams listed twice, one from yesterday 18:31. Redirect/Stop only write an instruction. |
| S3 review a result | Partial | Accept / Send back exist, but `dev/reviews.yml` does not exist (never used) and they also show on a To do ticket (`S/d-ticket-detail.png`). |
| S4 compare options | Partial | 15 items, 46 tiles, 16 without a screenshot; Undo works by code. No "mix: take this part". |
| S5 steer | Partial | Target select works; 0 `Read:` acknowledgements in `instructions.md`, no link to the work caused. |
| S6 trace | Partial | Ticket detail shows activity, commits, cost. No path from a commit or decision back to a ticket; 25 of 87 activity entries have no ticket. |
| S7 go back | Fail | No version list or diff in the workbench. |
| S8 change decisions | Partial | One click saves, Undo toast, history kept. Defects 3 and 4 below. |
| S9 ask why | Partial | "Why?" on decisions with a reason; none on tickets; options only where a reason was written. |
| S10 cost | Partial | Cost per ticket with breakdown; no per-project line, server cost "not given yet". |
| S11 phone | Partial | Readable, nothing overflows. 11 tabs scroll sideways (1130 px in 390), Results is 50,000 px tall, Try & compare 29,700 px, board scrolls sideways. |
| S12 collaborator view | Fail | No identity; `by: "author"` is hard-coded in `server.py`. |
| S13 agents report | Partial | `dev/log.py` is used (87 entries) but leaves stale "running" rows and loses the ticket. |
| S14 never blank | Partial | Open tab with cache: passes, bar shown (`S/d-s14-api-down.png`). First visit with the API failing: empty page that says "showing the last data" (`S/d-s14-nocache.png`). A reload while the server is down gets the browser error page (no offline shell). |

## Top 10 defects, by harm to the author

1. **Any web page can write to the workbench.** POST checks only the Host header; a request with a foreign `Origin` and `Content-Type: text/plain` reached validation (tested with a non-existent id, got "unknown question id"). An instruction written this way steers the agents. Fix: reject POSTs whose Origin is not the workbench and require `application/json`.
2. **"Working now" is wrong** (`S/d-overview-fold.png`). `log.py` closes a running row only on the same who + ticket, and streams log without a ticket. Fix: a new entry from the same `who` closes its earlier running row; show rows older than 2 h as "stale?".
3. **Review items vanish without being reviewed.** "Since you were here" resets on every new browser session. Fix: "Ready for your review" lists everything without a verdict, regardless of time; only the other groups use last-visit.
4. **Decisions page contradicts itself** (`S/d-decisions-fold.png`, `S/m-decisions-fold.png`). Lead says "pick another option and press Change"; cards say "it saves at once"; multi-choice cards need Change. A-017 is "Answered by you" with no option marked. Fix: one rule for both kinds (select, then one Save bar with Undo), and show "Answered with a note" as its own tile.
5. **A stray click overrides an AI decision, and Undo lasts 8 seconds.** After that the card cannot return to "decided by AI". Fix: a permanent "Take back my answer" on every card answered by you.
6. **Ticket status select saves on change with no undo** (`S/d-tickets.png`); easy to trigger by scroll wheel or keyboard. Fix: same toast with Undo as options, and the previous status in the request.
7. **Results is a dump, not a review queue** (`S/d-results-fold.png`): 608 results, 150 shown, every Markdown file counted as a "Report" (`site/projects.md`). Fix: default view "Waiting for your review" grouped by ticket; move the full list behind "Everything".
8. **Lost updates on `activity.json`.** `log.py` and the server both read, change and replace the file with no shared lock; with 6 streams logging, entries can disappear. Fix: one `flock` on `activity.json.lock` in both writers (the pattern already exists for messages).
9. **Try & compare shows contradictory state** (`S/d-try-fold.png`): first item is "dropped" yet has a tile "In use, picked by Fable"; 13,000 px of always-open items. Fix: collapse picked and dropped items to one line; derive the item pill from `current`.
10. **Tabs do not match the job.** 11 flat tabs; "Messages" (an OSOS site feature) sits between Decisions and Instructions; `#ask` silently sets a filter that then stays on Decisions. Fix: four groups (Now, Decide, Plan, Look up) and clear the filter on leaving.

Smaller: header says "Nothing needs you" while 13 reviews wait; hundreds of controls under 32 px high; `/api/status` sends 174 kB every 30 s and stores it in localStorage; unselected architecture cards fade to low contrast; README still lists the old tabs and `#ask`.

## To become an open-source project others can run

- **Its own folder and name** (for example `workbench/`), with a licence file (none today), a changelog and a version.
- **No OSOS in the code**: `say_path()` defaults to `/home/al/claude/osos-say/pending.jsonl`; messages write to `site/messages/`; localStorage keys are `osos.*`; 10 "OSOS" strings in `index.html`. Messages and "Open a project" become optional plugins switched on in config.
- **Config**: every key documented with its default; `data_dir` instead of nine separate paths; `user` (name and role) so `by` is no longer hard-coded; start with a clear error when a file is missing or malformed (today a bad `activity.json` silently reads as empty).
- **Install**: `pipx install` or `python3 -m workbench init` that creates an example data folder; one command to run; a demo data set so a newcomer sees a full board in a minute.
- **README**: what it is in three sentences, a screenshot, a 5-minute start, the loop an agent must follow (read which files, write which files, call `log`), and a ready block to paste into an agent's instructions file.
- **Data model docs**: one page per file (questions, options, instructions, activity, tickets, architecture, results, reviews, costs) with a JSON Schema and a `workbench check` command; today the model lives in file-header comments and in the README, and the two differ.
- **Agent side as a first-class part**: `log.py` becomes `workbench log / ask / result`, so any agent tool (not only Claude Code) can report and ask.
- **Tests**: API tests on a temp data folder and one Playwright smoke per story; none exist.
- **Collaboration readiness**: `by` on every write, one identity file, append-only event log (who, when, what, previous value) that Undo, history, "since you were here" and later notifications all read.
- **Safety note** in the README: local only, what the Origin check does, never expose the port.

## Build plan

"Waits" = touches `dashboard/server.py` or `dashboard/index.html`, which stream C is editing; start only after C hands off.

| # | Task | Model | Waits for C | Done when |
|---|---|---|---|---|
| 1 | `log.py`: close earlier running rows per `who`, file lock, ticket required or `-` explicit | Sonnet | No | Two parallel loggers lose no entry in a 200-write test; "Working now" equals the real number of agents |
| 2 | Data model page and JSON Schemas for the nine files, plus `check` script as a new file | Sonnet | No | `check` passes on `dev/` and fails on a broken copy with the line named |
| 3 | UX design for the "ask me" flow, review queue and four tab groups: wireframes for desktop and phone | Opus | No | Author approves the wireframes before any code (design first, per earlier lesson) |
| 4 | New README, licence, config reference, demo data set | Sonnet | No | A fresh clone runs with demo data in under 5 minutes, checked by a second agent following only the README |
| 5 | Origin and content-type check on POST; lock shared with `log.py` | Sonnet | Yes | Foreign-origin POST returns 403; existing buttons still work in a Playwright write test on demo data |
| 6 | Decisions rebuild from task 3: one save rule, permanent take-back, note-only answers | Sonnet | Yes | S8 smoke test passes; author answers three questions on a phone without a wrong save |
| 7 | Review queue: unreviewed results by ticket, Accept / Send back only on finished work, header counts reviews | Sonnet | Yes | S1 and S3 pass; 13 waiting items remain visible across sessions until judged |
| 8 | Undo for ticket status; collapse picked/dropped in Try & compare; tab groups | Sonnet | Yes | Every write in the UI has an Undo; Try & compare under 3 screens on desktop |
| 9 | Remove OSOS from code: plugins for messages and new project, `data_dir`, `user`, neutral storage keys | Sonnet | Yes | `grep -i osos` on the code returns nothing; OSOS runs unchanged from its own config |
| 10 | Offline shell (cached page) and honest empty state | Sonnet | Yes | Reload with the server stopped shows last data and "reconnecting"; first visit with a failing API says "cannot reach the server" |
| 11 | Event log and `by` from config; trace links commit to ticket to decision; "mix" in compare; versions list | Opus plans, Sonnet builds | Yes | S6, S4, S7 pass; every write appears in the event log with name and previous value |
| 12 | API tests and one Playwright smoke per story S1 to S14 | Sonnet | No (tests in new files; rerun after C) | CI script green; a table of 14 stories generated from the run |
| 13 | Verification of each task before it is shown to the author | Opus | After each | Reviewer reproduces "done when" itself, with screenshots |

Order: 1, 2, 3, 4 and 12 now; 5 first after C's handoff, then 6, 7, 8, then 9, 10, 11.
