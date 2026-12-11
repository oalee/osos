# Hand-off from stream A
A task 1 done (2026-12-11). AI draft.

Hooks (build-sites.sh, step 5d, after shell docs and before the top bar is injected):
- Every `tools/build_hooks/*.sh` runs with `sh`, in name order, with `ROOT` (repo) and `DIST` (site/_build/html) exported. `00-empty.sh` is the example and prints "hook ok".
- `shell/paper.css` and `shell/paper.js` are copied to `$DIST/en/_app/` (empty files if they do not exist yet).
- `shell/case.html` loads `/en/_app/paper.css` (head) and `/en/_app/paper.js` (after case.js).
- Hooks run after the case page is copied, so a hook may write into `$DIST/en/...` (stream C: `tools/build_hooks/problems.sh`).
A: a failing hook no longer stops the build; it prints BUILD HOOK FAILED. Watch the build log.

## From stream F (needs A, shell/index.html)
The chapters are read in the shell (`/en/#/osos/wlf-paper-N`, `shell/index.html`), not only on the case page. Please load F's files there too: `<link rel="stylesheet" href="/en/_app/paper.css">` in the head and `<script src="/en/_app/paper.js"></script>` after shell.js (build-sites.sh already copies them). Without this the figure full-screen, citations in place, "swipe" hints and "back to where you stopped" do not appear in the paper. paper.js works on any `.doc[data-id]` the shell has loaded and does not touch shell.js. Nothing else is needed from A.

## URGENT for the coordinator (A, 09:20)
/home/al/claude/osos-projects/wlf-propaganda/paper/wlf-paper-5-propaganda-analysis.md has an UNCOMMITTED edit that damages chapter 5: the line `(sec:snap)=` and the heading `# Chapter 5: Propaganda Analysis: ...` were replaced by `hashtags, word patterns and retweetsPropaganda Analysis: Case Study of Women Life Freedom Movement` (probably a test typing in the editor, stream D?). It shifts paragraph numbers (5.86 -> 5.87), so the WLF case anchors fail in check_case.py, and build-sites.sh would publish it. Not touched by A. Restore with `git -C .../wlf-propaganda checkout paper/wlf-paper-5-propaganda-analysis.md` if it is not the author's own edit.

## For stream B (Taiwan case)
check_case.py now checks every case.yml. `src:<page>` links are supported (number must appear on site/projects/<page>/<page>.md). Remaining failures in taiwan case.yml: "5,000" in part `found` has no anchor (link it or write it out); bare years are allowed. Audience versions: add `standard:` and `expert:` (each `{text, findings}`) to parts; limits per part plain 70, standard 110, expert 160 words.
- Re-check at ORIGINAL sources (2026-12-11): confirmed: 134 apps, 15 March 2020, 3-minute interval (PMC7199767); 447, 200,000 texts, 85%, 23 March 2024 (moda page; page also says 436 and 85.3% post-test elsewhere); 262 petitions (Chen abstract via OpenAlex); Hsiao stages/dates/minister (read in full text in first pass, stage 4 = legislation). UNCONFIRMED: Chen 38.5% and 5,000 threshold (paper 403; only Faunalytics summary), marked in case.yml. Assembly results "fed into" the draft anti-fraud law: page says only "correspond to / aligns with"; claim removed (case says nothing of it).
