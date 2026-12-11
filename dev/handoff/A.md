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

## From E (update)
`case.fa.yml` now lives in the real source `/home/al/claude/osos-projects/wlf-propaganda/paper/case.fa.yml` (site/projects/wlf-propaganda/ is rsynced at every build; a stale copy there disappears at the next build). 7 parts, same ids as case.yml, plain/standard/expert each, plus `open_questions`, `status_line`, `video: wlf-propaganda-fa`. Numbers inside links use Latin digits so check_case.py can match them; show them as Persian digits when rendering. check_case.py on it fails exactly the same paper anchors as case.yml does against the current print build (parity).

## From C (problems)
- Part 1 of both cases may link "See this problem and who answers for it" -> /en/problems/truth-about-iran-online/ (add only after Fable's end review; the page is unlinked until then).
- The Part 1 "Me too" count: read /en/problems/counts.json (built by tools/problems.py): {"truth-about-iran-online": {"title", "url", "metoo", "simulated"}}. Show "Me too · be the first" when metoo is 0. Sending still goes to /say with {project:"problems", part:"truth-about-iran-online", kind:"metoo", text:""} (see shell/problem.js); keep the "opens soon" state when /say does not answer.

## Stream A status (2026-12-11, AI draft)
Done in the working tree, shown in the current DIST (copied by hand; a FULL BUILD is needed to make it permanent):
- Any project with `site/projects/<p>/case.yml` gets `/en/case/<p>/`; `/en/case/` lists cases; `/fa/case/<p>/` from `case.fa.yml` (RTL; Persian defaults for the page's own words, a case.fa.yml `ui:` overrides). Pages are written by `python3 tools/variant_data.py --case-pages $DIST` (build-sites.sh, step 5d). Home has "More cases" (marker `<!--more-cases-->` in shell/index.html). index.html loads paper.css/paper.js.
- Audience versions: `standard:` / `expert:` under a part (`text`, `findings`); quiet "Simpler · More detail" per part (only where the versions differ), one stored value `osos.explain`. Limits 70/110/150-160 per part, checked by tools/check_case.py (all cases + case.fa.yml). WLF versions written; numbers read against the paragraphs and checked by script (committed paragraph numbering, 5.86 etc.).
- WLF part 1 has `problem: truth-about-iran-online`: "Me too · N" links to /en/problems/<id>/ (N read from the page's data-count).
- The WLF case.yml lives in the paper repo (osos-projects/wlf-propaganda/paper/case.yml, rsynced into site/projects/ at build). It was edited in BOTH places: commit it in the paper repo.
- Not pixel-equal to before by design: one "Simpler · More detail" line under each part title (new requirement).
- For the coordinator: check_case.py needs the print page from a build made after the paper fix (it read the damaged chapter 5 once).
- For B: taiwan case.yml still has `5,000` unanchored (check_case fails on it); no standard/expert versions yet.
- For E: case.fa.yml may add `ui: {draft, simpler, more, found, metoo, say, build, help, remark, wrong, back, close, of}`; the Farsi sheet shows the English paper text (the paper is English only).
- Video part: only wlf-propaganda-en is wired (`video:` of another case shows nothing until a player item exists).
