# Plan for the night of 2026-12-11 (until the reset, 12 Dec 06:00 Amsterdam)

Written by claude-fable-5-2 (AI) as product lead. Not reviewed by a person. Follows `docs/VISION.md`; where they disagree, this file is wrong.
Read for it: `git log -60`, VISION, SUPERVISION-2026-12-11 (both pre-publish reviews), CONNECTIONS (K9), CONCEPTS, WORKBENCH-UX, REVIEW-COLLAB-STAGE2, `dev/stories.yml`, `build-sites.sh`. Nothing was built, run or opened in a browser for this plan.

**The idea of the night.** Today was breadth: 60 commits, three cases, doors, problem page, live typing, staging. VISION section 6 says understanding is still unmeasured and section 8 says depth before breadth. So tonight adds no new surface. It (a) rehearses the two sessions that decide goals 1 and 2 (the phone test, the supervisor's first sitting), (b) removes what a reader would trip over on the path that exists, and (c) makes the next day cheaper (build time, a list of what is duplicated). Every item ends as a result with screenshots in the workbench, so the author can judge the night in ten minutes.

**Not planned, because the answer is the author's:** the spine concept (O-016: no Notebook, Square or Ask work), Farsi voices, A-020, A-021, the contract figure on Costs, stopping the 23 old containers, opening the message box to the public. No item may assume any of these.

## Rules for every item
- Shots at 375x667 and 1366x768, light and dark where a page changed, in `dev/shots/2026-12-11/night/<item>/` (never a temporary folder). Preview: http://127.0.0.1:8094.
- **Nobody runs `build-sites.sh` except the coordinator**, and not before item 1 has its shots: a build empties staging for about five minutes. Nobody runs `publish.sh`; see "End of the night".
- Each item commits only its own files, logs start and finish with `dev/log.py`, declares one result in `dev/results.yml`, and stops when done. At twice its estimate it stops and reports. Generated files (`site/finances/*.yml`, PO dates) are the coordinator's.
- A report says what was not checked. "Works" names the screenshot.

## Items, ranked

### 1. Phone-test rehearsal with a cold reader (Fable, about 1 h; starts first)
- **Why now.** Goal 1 is the only measure of the reader side and T7 has never been run. A real person cannot be had tonight; a rehearsal can remove the faults that would waste that person's ten minutes. It is **not** T7 and does not count toward goal 1. The page it produces opens with: "Rehearsal by an AI playing a reader. Not a real person."
- **How, honestly.** A fresh Fable agent gets only the address of the preview home and a persona (a retired non-academic, English as a second language, phone, five minutes, no one to ask). It has no repository and no docs, sees only 375x667 screenshots, scrolls and taps as a person would, and stops at five minutes of reading time (about 1,000 words). Then, from memory, it writes what the study found. Only afterwards does a second pass compare that sentence with `case.yml`. Three runs: WLF case, Taiwan case, Farsi case (right to left and leftovers only; whether the Farsi reads or sounds right stays with a native speaker).
- **What it cannot show**, stated in the result: it cannot hear the video (it checks that play is on the first screen, that the video loads, that captions exist and match the transcript); an AI reads better than a tired person on a bus; the message box is closed on live, so check 3 can only be tried on the preview once item 4 gives it a scratch box.
- **Also measured** (answers the 469 KB `content.json` question with a number instead of a guess): bytes transferred and seconds until the play button on a slow phone profile for one case page.
- **Files owned:** `docs/REHEARSAL-2026-12-11.md`, shots folder `night/rehearsal/`. Edits nothing else.
- **Done when:** per run, the three checks marked pass, fail or not testable, each with a shot (`r-wlf-01-first-screen.png` … `r-wlf-say.png`, same for `tw`, `fa`); the reader's own sentence quoted next to the case's; at most five defects ranked. The top defects in `shell/` go to item 2 as its one fix round.
- **Not:** fix anything; test with knowledge of the site; call it a phone test; a second persona.

### 2. One name, one "Me too", Farsi case without English leftovers (Sonnet, about 2 h)
- **Why now.** Pre-publish review 2, points 5 and 6, still open; principles 5 (nothing hard-coded), 10 (honest) and 12 (right to left must be real). These are exactly what a first reader notices.
- **Scope.** (a) Project name: the title in the graph ("Propaganda on Twitter around Woman Life Freedom") is the one name; `site/finances/wlf-propaganda.yml`, the two literals in `tools/variant_data.py` (lines 473-474) and `tools/llms_txt.py` take it from data, not from a typed copy. Decided by Fable, undoable. (b) "Me too": case part 1 shows the problem page's own state and wording ("Be the first", never "· 0"); a case without a problem shows no count. (c) Farsi case page only: top bar words, search hint, "History · Source", the cost line, footer row and project name in the strip in Persian, all marked as AI draft; the `/fa/` home no longer links `/variants/a/` in English. (d) After item 1: its top defects in these files, one round.
- **Files owned:** `shell/topbar.js`, `shell/case.js`, `shell/shell.js`, `shell/project.js`, `tools/variant_data.py`, `tools/llms_txt.py`, `tools/problems.py`, `site/finances/wlf-propaganda.yml`, `osos-projects/wlf-propaganda/paper/case.fa.yml`. Anything in `locales/`, `graph.yml` or `repos.yml`: hand-off to the coordinator.
- **Done when:** `grep -rn "propaganda research"` on `site tools shell` finds no typed project name; shots `c-name-costs`, `c-metoo-wlf`, `c-metoo-taiwan`, `c-fa-case-375`, `c-fa-case-1366`, `c-fa-sheet-375` from the coordinator's build; no Latin-letter interface word on the Farsi case except names and numbers.
- **Not:** translate any other page; new Persian for the findings (only fix what is wrong); new buttons; touch the message service.

### 3. The supervisor's first session, rehearsed (Sonnet, about 2 h; own worktree)
- **Why now.** Goal 2. Live typing was merged today with one known gap and a checklist whose step 3 (rehearsal) nobody has run. She will land in Rich view, where nothing says that Source is the shared one.
- **Scope.** On the scratch service (ports 8230/8231) and a scratch file only: a scripted two-browser rehearsal of checklist step 3 (type together, close and reopen, one minute offline, service restart, phone width for the second person); the follow-up fix in `startAfresh` (keep the old document until the sync answer) with its case in `live-reconnect.js`; one plain line in Rich view when someone else is in the document ("<name> is typing in Source. Open Source to see it live").
- **Files owned:** `editor/**` in the worktree.
- **Done when:** the rehearsal script passes three times in a row and the file equals what was typed; shots `e-two-cursors-1366`, `e-second-person-375`, `e-after-offline`, `e-after-restart`, `e-rich-hint`; the report lists what a first-time person would not understand, at most five points.
- **Not:** touch the live editor, the real paper or the live service; live sync in Rich text; run `reveal`; create a real invite; merge (Fable reviews first, the restart waits for a moment the author picks).

### 4. A build that takes seconds for shell work, and a scratch message box on the preview (Sonnet, about 2 h)
- **Why now.** The five-minute build was today's bottleneck and each run empties the preview; every later item pays for it. And "say something" cannot be tested anywhere without the live queue.
- **Scope.** `build-sites.sh --only shell`: steps 5b to 5d, hooks, top bar, on the existing staging, under 30 seconds, same lock, same exit 1 and no marker when a hook fails. A full build writes to `staging.new` and swaps, so the preview never goes empty. The preview serves `/say` from a scratch message service with its own empty queue, bound to 127.0.0.1.
- **Files owned:** `build-sites.sh`, `deploy/run-site.sh`, `tools/promote_staging.sh` (read; change only if the swap needs it). Develops against a copy of staging in the scratch folder until item 1 has its shots.
- **Done when:** timings of both paths in the report; `diff -r` of `en/_app` and the case pages between a full and a fast build is empty; a seeded failing hook gives exit 1 and no `.build-ok`; shot `b-preview-say-375` showing "Received at …" on the preview and the scratch queue holding the message; live `/say` still answers as before.
- **Not:** route `/say` on the live site; change what `publish.sh` does; split `content.json` (decided from item 1's number, see below); rewrite the MyST or reader steps.

### 5. Sweep: orphan and double pages, and facts typed twice (Haiku, about 1 h; read-only)
- **Why now.** VISION section 6 ("no orphan pages") and the supervision rule "a number has one home". The spine decision is open, so tonight produces the list, not the clean-up.
- **Scope.** Crawl the staging copy: every `/en/` and `/fa/` address with how many pages link to it; pages that tell the same story twice (old reader overviews against case pages and project homes); dead links. Then every number and finding sentence that appears in more than one of `case.yml`, `site/problems/*.yml`, `site/map/graph.yml`, with "agree" or "differ".
- **Files owned:** `dev/handoff/sweep-2026-12-11.md` only.
- **Done when:** the three tables exist with counts; ten rows spot-checked by opening the address; pages with no inbound link are named.
- **Not:** delete, unlink or redirect anything; move data; judge which page should win (Fable does, in the morning review, in at most ten lines).

### 6. Workbench: from an instruction or a commit to the work (Sonnet, about 2 h)
- **Why now.** The author's pass line is "steers many agents without reading logs". In `dev/stories.yml` the failing steps that block it are S-05 (an instruction links to the work it caused) and S-06 (a commit leads to its ticket). Tomorrow he will ask of each item above: who asked for this, and what came of it.
- **Files owned:** `dashboard/**`, `dev/stories.yml`, `tests/test_workbench_*.py`. Demo data only for shots.
- **Done when:** the save test and the existing tests pass first and last; both steps read `pass` after a smoke run; shots `w-instruction-to-work-375`, `w-instruction-to-work-1366`, `w-commit-to-ticket`; tonight's six results appear under "To review" with thumbnails.
- **Not:** S-04 "Mix" (principle 6), S-12 per-person view (later, with a second user), the repository split (goal 8, needs its own spec), anything OSOS-specific inside `dashboard/`.

## Order and parallel running
- **Wave 1, all at once:** 1, 3, 4, 5, 6 (no shared files; 4 and 5 work on copies of staging; 3 in its worktree; 6 on demo data). 2 codes parts (a) to (c) at the same time but waits for a build.
- **Then:** coordinator runs one full build when item 1 has its shots and item 4 has landed; item 2 takes its shots and its fix round from item 1's defects; item 1's check 3 is tried on the preview's scratch box.
- **End of the night (Fable, one pass, about 40 min):** review of items 2 to 6 from shots, at most five defects each, one fix round; re-walk the three K9 journeys on the preview. **Publish only items 2 and 4** (consistency and build), through `publish.sh`, if that review says so; they open nothing new. Item 3 stays in its branch. If the review is not finished by 05:30, nothing is published and the morning starts there.

## Looked at and left out tonight
- **`content.json` split per case:** only if item 1 measures more than 300 KB transferred or more than 3 s to the play button; then it is tomorrow's first Sonnet task (`tools/variant_data.py`).
- **Moving facts to one home, removing old reader pages:** after item 5's list and the spine decision.
- **MCP:** it serves what is public and nobody has asked it anything; no work until a real use appears.
- **Old containers, voices, message box on live, contract figure:** the author's, listed above.
