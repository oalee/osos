# Plan for the afternoon of 2026-12-11 (about three hours)

Written by claude-fable-5-2 (AI) as product lead. Not reviewed by a person. Follows `docs/VISION.md`; where they disagree, this file is wrong.
Read for it: VISION, UX-DIRECTIONS, CONNECTIONS (K9), all five reviews in SUPERVISION-2026-12-11, REHEARSAL-2026-12-11, the sweep, `dev/questions.yml`, `git log --since=12.hours` (60 commits), `shell/case.js`, `shell/case.html`, `tools/variant_data.py` (case pages), `tools/check_case.py` (head), the built `content.json`, and two phone shots of the editor (`dev/shots/2026-12-11/n3/02`, `03c`). Nothing was built, run in a browser, committed or published for this plan. One request went to the local code host (see "Checked for this plan").

## The idea of the afternoon

Since last night the reader side is consistent (one name, one Me too, one total, one caption, cases that answer their question). What is still unmeasured is the same as yesterday: no real person has used anything. Three people come next, and each gets one item that removes what would waste their first ten minutes:

- **the phone reader** (goal 1): the case page shows nothing for 3.45 s on slow 4G, 11.9 s on slow 3G;
- **the supervisor** (goal 2), the first real person in the editor: on a phone her first screen is 230 px of buttons, then Markdown with line numbers;
- **the author** (goal 3): every page opens with "no person has checked it yet", and the rehearsal reader "wondered why to read on". Nothing lets him check a case in one sitting.

No new surface for readers, no new service, nothing newly public. `/say` stays closed (A-018).

## The three items

### 1. The case draws before the big file arrives (Sonnet, about 1.5 h)

- **Goal.** Phone reader, goal 1. Last night's rule: split when the play button takes more than 3 s. Measured 3.45 s (slow 4G), 191,854 bytes, because the page is empty until `content.json` (129 KB on the wire) is in.
- **How.** `variant_data.py --case-pages` writes that one case's story (from `cases` / `cases_fa`, about 10 to 16 KB) into its own page as `<script type="application/json" id="case-data">`. `case.js` builds the story from it at once; `content.json` and `doors.json` are fetched afterwards and only feed the panel, the doors and the links. `/en/case/` (the list) gets the questions inline the same way.
- **Three small leftovers in the same files** (end-of-night review, "can follow"): the invitation sentence of part 7 ("Tell us… the author reads every message") moves in `case.yml` / `case.fa.yml` to its own field that shows only when the box is open; after a tap with count zero the button reads "You said me too" with no "be the first"; "Cost per task" and the ledger link in the cost sheet are relative, not the live host.
- **Files owned:** `shell/case.js`, `shell/case.html`, `tools/variant_data.py`, `tools/check_case.py` (only for the new field), the three `case.yml` / `case.fa.yml` (part 7 only), new `tests/perf_case.js`. May run `build-sites.sh --only shell` (staging only).
- **Done when:** `tests/perf_case.js` (Chromium, 375x667, CPU 4x, cold cache) reports for `/en/case/wlf-propaganda/`: title, part 1 and the watch link drawn in **2.0 s or less on slow 4G (1.6 Mbit/s, 562 ms)** and **6 s or less on slow 3G**, with `content.json` not among the requests before that moment; before and after numbers in the report. Shots in `dev/shots/2026-12-11/pm/case/`: `p-case-first-draw-375`, `p-case-1366`, `p-fa-case-375`, `p-taiwan-375`, `p-number-panel-375` (4.1% still opens 5.86 with the sentence marked), `p-part7-closed-375`, `p-metoo-after-tap-375`, `p-cost-sheet-375`, one dark. `check_case.py` passes for 3 cases; no page error in the console.
- **Must hold:** a project under blind review shows no History or Source link, not even for a moment before `doors.json` arrives (draw those links only once the doors are known). The page with JavaScript off is unchanged.
- **Not:** split or rename `content.json` itself, touch `shell/shell.js`, `topbar.js`, `say.js`, the home page, any wording of the cases outside part 7, the player or captions; server-side rendering of the story; publish.

### 2. The supervisor's first screen on a phone (Sonnet, about 2 h; own worktree, scratch service only)

- **Goal.** Supervisor, goal 2. VISION: "opens one link and leaves a comment in two taps", "no Markdown", "often on a phone". Shot `n3/02`: fourteen controls fill the first 230 of 667 px, the file name reads "n··", "Invite a guest" and "Save version" are offered to her, and shot `03c` shows a brown Git message over three lines of text.
- **How.** Under 700 px the bar is one row: file name (opens Files), the people circles, Rich text / Source. Comments, History, Resolved, Save version and Invite a guest go into one "More" sheet (Invite and Save version only for a role that may use them). The suggest buttons show only while text is selected. Status messages ("already had changes in Git", "Changed by … Dismiss") become one line under the bar in plain words, never over the text, and the Git one is not shown to a reviewer at all. The bar's project name opens the project home (the Write door's way back, K9 journey 3).
- **Also, same folder:** pin `osos-editor-view` to `rich` in `editor/test/roles.js`, `roundtrip.js`, `access.js`, `source.js` (night-3 re-review); they point at scratch ports by default, never 8130 or the public address.
- **Files owned:** `editor/**` in a new worktree (branch `pm-editor-phone`). Scratch service on 8230/8231 and a made-up chapter (`run-stage1.py` default).
- **Done when:** at 375x667, as a **reviewer** and as an **author** invite: the first line of chapter text starts at **130 px or higher on the screen**, and the file name is readable; a reviewer selects a sentence, taps Comment, types, sends: two taps and a sentence, and the author's window (1366) shows the card. Shots in `dev/shots/2026-12-11/pm/editor/`: `e-reviewer-landing-375`, `e-author-landing-375`, `e-more-sheet-375`, `e-comment-two-taps-375` (three frames), `e-comment-seen-1366`, `e-status-line-375`, `e-landing-1366` (desktop unchanged), one dark. `phone.js`, `rehearsal.js` (19 of 19), `rich-source.js`, `live-putback.mjs` and the four pinned tests pass on scratch. The report lists, in at most five points, what a first-time person would still not understand.
- **Not:** `live.js` or the put-back rule, where a role lands (decided last night), live typing in Rich text, the real paper, the live service, a real invite, `reveal`, merging or deploying (Fable reviews the branch; deploy waits for a moment when nobody is in the editor), `FIRST-SESSION.md` beyond the "On a phone" bullet.

### 3. Exploration: the author checks a case against its sources in ten minutes (Sonnet, about 1.5 h)

- **Goal.** The author, goal 3 ("the core path is human-reviewed"; today nothing is) and hardest problem 2 ("AI drafts read as facts"). The case files already link every number to a paper paragraph or a source page, and `check_case.py` already resolves those links. Nobody has put the two texts next to each other for a person.
- **What to build.** New `tools/review_sheet.py <project>`: one static page per case, written to `dev/review/<project>.html` (local, never in the served build). One row per linked claim: on the left the case sentence (Simple level; Standard and Expert only where their claim differs), on the right the sentence of the paper paragraph or source page it points to, with the paragraph number and, for the Taiwan case, the address of the original source where our page names one. First on the page: sentences that state something and link nothing; then rows where the number is not found in the target. Rows are numbered so the author can answer "all right except 4 and 9". Light and dark, readable at 375 px.
- **The question it must answer** (this is why it is an exploration): can one person check the WLF case in ten minutes this way? Report the row count, the words to read, and which rows an honest reader could not judge from the two sentences alone. If it is more than about 1,500 words, propose the cut (for example Simple level only), do not build a second view.
- **Files owned:** `tools/review_sheet.py`, `dev/review/` (generated pages; add to `.gitignore` if they carry nothing new), `dev/handoff/review-sheet.md`. Reads `case.yml` files and the paper's Markdown from source, not from staging (item 1 rebuilds staging).
- **Done when:** sheets for `wlf-propaganda` and `taiwan-digital-democracy`; the WLF sheet has one row for every link in the case and shows, with the right paragraph text beside them, the five claims Fable checked last night (4.1 / 3.5 / 0.2% at 5.86, 75% at 5.127, seven weeks at 5.135, "seemed to be" at 5.138, "minimal influence" at 7.8). Shots in `dev/shots/2026-12-11/pm/review/`: `r-wlf-sheet-375`, `r-wlf-sheet-1366`, `r-wlf-unlinked-375`, `r-taiwan-sheet-375`, one dark. The hand-off holds the wording of one author question for the coordinator to add to `dev/questions.yml` ("I read the WLF case against the paper: all right / wrong rows in my note") and what setting `human_reviewed` would then change on the page.
- **Not:** set `human_reviewed` or `reviewed_by` anywhere (only the author's answer does), change any case text, edit `dev/questions.yml`, `dashboard/**`, `shell/**` or `tools/check_case.py` (import from it), put the sheet on the public site, judge the facts itself or write "checked".

## Order and parallel running

All three start at once. No file is shared:

| Item | Owns | Builds |
|---|---|---|
| 1 | `shell/case.js`, `shell/case.html`, `tools/variant_data.py`, `tools/check_case.py`, the case files (part 7), `tests/perf_case.js` | `build-sites.sh --only shell`, staging only |
| 2 | `editor/**` in worktree `pm-editor-phone` | `editor/build.sh` in the worktree; scratch ports |
| 3 | new `tools/review_sheet.py`, `dev/review/`, `dev/handoff/review-sheet.md` | none |

Two things to watch. Item 3 imports from `tools/check_case.py` while item 1 may add one field to it: item 1 adds, never renames, and commits that file first. Item 3 reads the part-7 text of the case files that item 1 edits: an invitation is not a claim, so the sheet leaves part 7's invitation out either way.

Rules as last night: shots in `dev/shots/2026-12-11/pm/<item>/`, never a temporary folder; each item commits only its own files and logs start and finish with `dev/log.py`; generated files (`site/finances/*.yml`, PO dates) are the coordinator's; nobody runs a full build or `publish.sh`; at twice the estimate, stop and report; a report says what was not checked.

**After the three (Fable, one pass, about 30 min):** review from shots, at most five defects each, one fix round. Item 1 may be published through `publish.sh` after that review (it opens nothing new). Item 2 stays on its branch until reviewed and until nobody is in the editor. Item 3 is not published; its result goes to the workbench "To review" with the two phone shots.

## Looked at and left out this afternoon

- **Farsi cards behind the case still English.** Real, but new Persian for paper text before a native listener has judged the case is breadth (principle 12, STOP list). After the listener.
- **`graph.yml` "WLF tweet data are not labelled", `title_fa` in `doors.json`, `finances.py` title from `graph.yml`, Forgejo cost line in English.** Shared registries, each a few lines: one Haiku hand-off through the coordinator, not a stream. The first one changes a claim's wording, so Fable words it (one line) before Haiku applies it.
- **254 pages referenced nowhere.** Waits for the spine decision (O-016), as the night plan said. The one thing that does not wait: the five Farsi pages no data file names (`/fa/wlf-propaganda/`, `/fa/osos/`, `/fa/qa/`, `/fa/osos-overview-fa/`, `/fa/osos-explainer-fa/`) belong to the old site-wide Farsi that VISION says to unlink; removing them from the build is a deletion of public pages, so it goes to the author as one line, not to a builder.
- **Captions cannot be turned off.** A real trade-off (burned in means one caption everywhere, and no choice for the viewer). It only matters when a second video or a Farsi video is rendered; decide then, with the per-video `burned` flag the caption review asked for.
- **"History of this chapter".** Not a defect by what was checked (below). One look on the live address after the next publish is enough.
- **Workbench as its own repository (goal 8).** `dashboard/` already has a README, demo data and no OSOS strings. The remaining step is making a new public repository, which is the author's yes, not a builder's afternoon.

## For the author (nothing here is assumed by the items)

- **Check 3 of the phone test cannot pass while `/say` is closed.** A-018 keeps it closed and asks for guest names; the scratch box exists only on the preview. So T7 on the live site can show checks 1 and 2 only. Either T7 runs on the preview on your own phone at home, or check 3 waits for your yes. This is yours to pick.
- **Reviewer or author invite for the supervisor.** The checklist makes her an author so you can type together, which lands her in Source (Markdown). Goal 2 counts her comments and suggestions, which need neither. Item 2 makes both roles usable on a phone; which invite she gets is your choice.
- **A-020** (4.1% of users or of tweets) was saved with an empty note, and **A-021** (problem owner and date) is open. Item 3's sheet will show the 4.1% row as "cannot be judged from the two sentences" until A-020 has an answer.

## Checked for this plan, and not

- Checked: `content.json` in staging is 476,149 bytes; the `case` object is about 10 KB and `cases_fa` about 48 KB, so a case's own data fits in its page. `case.html` holds only "Loading the case…". The case page is written by `write_case_pages` in `tools/variant_data.py`.
- Checked: the address the "History of this chapter" link builds (`…/commits/branch/main/paper/wlf-paper-5-propaganda-analysis.md`) answers 200 on the local code host at port 3001 (404 on port 3000, which is another service). The live address was not asked.
- Not checked: the timings (taken from the rehearsal, not re-measured); the editor on a real phone (two shots of last night's rehearsal only); whether `roles.js` and `roundtrip.js` really fail today (the re-review read them, did not run them); how many links the two cases hold, so item 3's row count is unknown until it runs.
