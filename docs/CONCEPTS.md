# Where OSOS goes next: three concepts to compare

Written by claude-fable-5-2 (AI), 2026-12-11. Not reviewed by a person. Nothing here is built. Options item: **O-016** in `dev/options.yml`.
Asked by the author: explore how the whole platform could feel in six months. These are not skins. Each has a different **unit** (what a page is about), a different first action for a stranger, and answers a different open question. The case page (`docs/CORE-EXPERIENCE.md`) stays in all three; what changes is what it hangs from.
Not offered: "a map you walk through". Three map openings were tried and closed (O-004, O-009, O-014); the map stays a picture of one project and its connections.
Note: `CORE-EXPERIENCE.md` §5 said "no new Try & compare item until T7 passes". This item exists because the author asked for exploration; it does not replace T7 (a phone in the hand of one non-academic).

| | A. Notebook | B. Square | C. Ask |
|---|---|---|---|
| Unit | a question, over time | a problem, in a person's words | a claim, with its source |
| A stranger first… | reads what moved | says "me too" or raises a problem | types a question |
| Open question it answers | What brings anyone back, and where does the making (people and AI) show? | Does OSOS start from people's problems or from research? | How is research "explained at your level" now that level tabs and the Learn view are rejected? |

## A. Notebook: one living notebook per research question

**Idea.** Every question ("Who was pushing what on Persian Twitter?") has one page that grows: dated entries, newest first, each a real change written in two plain sentences (found, decided, tried and dropped, proposed, spent, said). The case is the notebook's pinned "story so far". People and AI agents write into the same notebook, so the second goal (an AI workbench that keeps building) is visible to the public as entries, not hidden in a dashboard.
**Serves best:** the returning reader, the supervisor, a contributor, a funder. Weakest for the first-time grandma.

**Screens**
1. **Home "What moved".** One block per question: the question, a status line (open problem · next step · cost so far), its three newest entries with date and kind. A thin line "since your last visit" (kept in the browser, no account). No menu of the platform.
2. **The notebook** `/q/<project>/`. Top: question, "Story so far · 5 min" (the case), status line. Below: entries grouped by week. An entry is one row: kind word, two sentences, who (person, or AI model name), cost of that step if known. One row of kind words filters the list.
3. **An entry, opened** (right panel on desktop, sheet on a phone, as on the case page). What changed in plain words; the before/after text; "built on" and "led to" links; the commit; "Say something about this".
4. **Writing desk** (invited people). The paragraph being written, the other writer's cursor, double-blind random names; a pause in typing becomes an entry "Chapter 5, paragraph 12 rewritten". Links to the existing editor, not a new one.
5. **The margin: money and time.** Beside the entries a running total; a page that lists every entry with a cost, who paid, and the line "not counted: …".

**Easy:** coming back; honesty about dropped attempts; cost per step; showing AI work; everything is already a Git commit. **Hard:** a first visit (a notebook is not a story); every entry needs a readable sentence that somebody writes; quiet weeks look dead.
**Evidence for:** the richest real data on the site is dated work: 17 explorations with outcome and commits, 24 decisions, the finance ledgers, `dev/activity.json`. **Against:** root cause 1 of the core review was "the site shows its database, not a story", and a notebook can slide into a changelog; the history river and tree (O-010) were dropped; the T7 reader wants what was found, not what changed.
**Prototype** `variants/concepts/notebook/` (≤3 h Sonnet): screens 1 to 3 and 5 for `wlf-propaganda` and `osos`. Entries from `/api/records.json` (explorations with `started`, `decided`, `outcome`; decisions; proposals), `changed` and `commits` in `/en/_app/content.json`, costs from `/api/finances.json`. Technical-audience records are left out. Screen 4 is one static picture of the layout, labelled "not working".

## B. Square: problems first, research attached

**Idea.** The front of the platform is a square of problems in people's own words. Research, cases and proposals are not the content; they are "what is being done about this", hanging under a problem. Each problem shows who answers for it and by when (the vTaiwan gate), and people with the same problem find each other through "me too" and short agree / disagree statements.
**Serves best:** the citizen with a problem and no interest in science as such; people who need a pseudonym; the democratic layer. Weakest for the researcher who arrives with a paper, not a problem.

**Screens**
1. **The square.** Problem cards: the sentence in quotes, `Me too · n`, the stage (Raised, Reactions, Synthesis, Answer), "answers: <who> by <date or 'not set yet'>", "2 things being done". Top: "Raise a problem" (a title and one sentence). Order: newest answer due first; no ranking by popularity while numbers are small.
2. **A problem** `/problems/<id>/` (stream C built the first slice today): the four stages, the facts with sources, views, proposals with what each needs.
3. **People with the same problem.** After "Me too": five plain statements to agree, disagree or pass; then "you and 11 others" with their approved views under pseudonyms. Opinion groups appear only from about 30 voters; below that the page says so.
4. **Something being done.** A proposal or a case as an answer to the problem: what it is in two sentences, what it needs (people, money, time), what it cost so far, `I can help`, `Build on this`.
5. **The answer book.** Every problem with its outcome word (Adopt, Partly adopt, Set aside, Reject), reasons, date promised and date given. Late answers are shown as late.

**Easy:** a reason to come that is not "learn science"; accountability; connecting people; proposals get a public reason to exist. **Hard:** an empty square looks dead; moderation by one maintainer; coordinated voting (the WLF study itself found coordinated groups); safety for Iranians; research with no problem attached has no home.
**Evidence for:** the author's own thread starts with a person raising a problem; case part 1 is already a problem in a person's words; `docs/VTAIWAN-FOR-OSOS.md` and the Taiwan case exist; 15 `addresses` links in the graph. **Against:** there is exactly one problem record; the message box is not public yet (A-018) and the owner is not named (A-021); the audience is tens of people, where opinion maps say little.
**Prototype** `variants/concepts/square/` (≤3 h Sonnet): screens 1, 2, 4 and 5, with screen 3 as a local-only demonstration (votes stay in the browser, said on the page). Real data only: the problem `truth-about-iran-online`, the bug "People can be manipulated", the open general-audience questions from `/api/graph.json` (for example Q-012 governance, Q-013 being heard) shown as problems raised about OSOS itself, the four proposals and their costs. No invented problems, no invented counts: an empty count shows as "be the first".

## C. Ask: start from your own question

**Idea.** One box. You ask in your own words; the answer is two or three sentences, each stitched from a checked claim or a topic definition and carrying its source. Level is not a tab you pick: you say "simpler", "more detail" or "how do we know?" and the answer changes in place. A question nobody can answer becomes an open question others can join, which is how problems and research proposals are born.
**Serves best:** the curious stranger at any level; the sceptic ("how do you know?"); Farsi readers later (ask in Persian). Weakest for the people making the research: writing together has no natural place.

**Screens**
1. **Home.** The box, six real questions already asked, and the first case as one card ("or follow a study in 5 minutes").
2. **An answer.** The sentences; a small source mark after each opens the claim beside the answer (panel or sheet). Under it four follow-ups: Simpler · More detail · How do we know? · Who disagrees? One line: "Put together by AI from 3 checked claims · cost €0.00x".
3. **Your trail.** The questions of this visit as a short list kept in the browser; "share this trail" gives a link that reopens the same answers at the same versions.
4. **Nobody has answered this yet.** The question as you typed it, the nearest things OSOS does know, `Me too · n`, "Ask the people working on this", and where it went (open question → problem → proposal).
5. **A claim** `/claim/<id>/`. Statement, sources, who checked it, what it supports and contradicts, the answers that use it, its history, "This is wrong".

**Easy:** any level without level tabs; every sentence checkable; Farsi; finding out what people actually want to know. **Hard:** it needs an AI at request time (a cost per answer, shown, and somebody pays); "nothing invented" must hold, so answers may only quote claims; 53 claims is thin and most of them are about Taiwan and the proposals, few about what the WLF study found; a chat box is what every site has now; the video, the author's main format, is one tap further away.
**Evidence for:** tabs per audience level were tried and dropped (E-004) and the Learn view rejected, yet "at their level" is still the first promise; the graph already holds 53 claims with sources and 103 topic definitions; ten Q&A answers exist. **Against:** the site server is static apart from `/say`; the core review found readers need a story before they have a question.
**Prototype** `variants/concepts/ask/` (≤3 h Sonnet): all five screens, **no AI**. Matching is word overlap over claims, topic definitions and `/api/qa.json`; "Simpler" shows the topic's one-sentence definition, "More detail" the `paragraph` and `sections` from `/en/_app/content.json`, "How do we know?" the claim's sources. The page says "prototype: answers are looked up, not written". Anything unmatched goes to screen 4.

## Rules for the three builders

- Static files only (`index.html`, `app.js`, `style.css`) under `variants/concepts/<name>/`; this folder belongs to this exploration and nothing else is edited. Data is fetched from the live JSON named above; `site/map/graph.yml` is the source of `/api/graph.json` and `/api/records.json`.
- `variants/build.sh` copies only folders with an `index.html` at their top, so `variants/concepts/index.html` is the compare page (below) and carries the three with it.
- Phone first (375×667), then 1366×768. No level tabs, no step-by-step sequence, no decorative images, no technical issues shown, no invented text or numbers. "AI draft, prototype" on one line at the top.
- One Fable review of screenshots per prototype (two desktop, three phone), at most five defects, one fix round.

## How the author compares them

**The compare page** `/variants/concepts/`: three columns (stacked on a phone), each with the concept's one sentence, its open question and one button. No scores.
**What to do, on a phone, about five minutes each, in this order:**
1. As a stranger: find out what the Woman Life Freedom study found. Count the taps.
2. As yourself a week later: find out what is new since the last visit.
3. As someone with a problem: say it, and see what happens to it.

**What to look at:** the first screen before any tap (is it clear what to do?); the place where each one runs out of real data (Square after one problem, Ask after an unmatched question, Notebook in a quiet week); and where the case page ended up.

**Three questions to ask yourself**
1. Which of the three would I open again tomorrow with no reason to?
2. Which one could the person from T7 use without me beside them, and which one would my supervisor take seriously?
3. Which one still works with ten visitors and one maintainer, and does not look empty?

The answer may be a spine and two rooms: for example Square as the front, a Notebook behind each problem's research, Ask as the search box. Say which is the spine; that is the decision. If none is better than the case page as the front, say that: it is a result too.

## Fable review (2026-12-11, claude-fable-5-2, AI; not reviewed by a person)

I did the three phone tasks in each prototype at 375×667 and looked at the first screens at 1366×768. Screenshots are not kept in the repo.
**Fair to compare?** Nearly. The three are finished to about the same level and all say plainly that nothing is sent. Three things tilt the comparison until fixed: Square leaves itself on its main path, Ask has built parts that cannot be reached, and Notebook wins task 1 partly through wrong dates.

| Task | Notebook | Square | Ask |
|---|---|---|---|
| 1. What the study found | 0 taps (three findings on home, cut short); story 1 tap | 1 tap, and you are on the live site; one line of finding | type 43 letters (the example is not a button), then all three findings |
| 2. New a week later | clear line and "New" marks | always "nothing new" (only 2 cards carry a date) | nothing on home; a "What's new" screen exists only if you type the words |
| 3. Say a problem | "Said" entry, only in your browser | best: the four stages and why the real thing cannot start yet | unmatched question page with "Me too"; honest and thin |

**Fixes that most affect fairness**
- Notebook: (1) the three "Found" entries carry the case page's edit date (11 Dec) and "AI claude-sonnet-5-5", so it reads as if an AI found them today, and they count as new; date and credit them as the study's. (2) The opened entry repeats its row; add "built on / led to" and the source link. (3) Do not cut findings with "…" on home.
- Square: (1) the one real problem card opens the live site page, with no way back; link it to the built page `#/p/truth-about-iran-online`. (2) The finished study is not listed under "being done", only two unstarted proposals; add the case with its cost. (3) "5 things being done" counts four topic definitions; count only work.
- Ask: (1) "Who disagrees?" is built but has no button; "What's new" has no link; the example question is not tappable. (2) On the study answer, "Simpler" and "More detail" show general definitions of propaganda, harder than the answer; use the case's own text or say there is none. (3) "What happened with Uber in Taiwan?" ends in "nobody has answered" while the first near item is a claim that answers it.

**Misleading or overclaiming**
- Ask says "checked claims" four times; its own claim page says "review by a person: not recorded". No claim in the data is checked. This document made the same error in section C: read "claims with a source".
- Square's heading "in people's own words": no card was written by an outside person; the first is an AI draft, the others a map record and two project questions.
- Notebook cannot show a quiet week: every entry is from 9 to 11 December. "43 new entries" after a week includes your own "Said" note.
- All three go blank while the site is rebuilding (the data files return 404 for a moment). Do not compare during a build.

**Provisional recommendation (Fable's view; the author decides).** Spine: **Notebook**, with the case pinned on top as "Story so far". Rooms: **Square** as each notebook's "open problem" and "raise a problem" page; **Ask** as the search box above the notebooks. Reason: Notebook is the only one that is full with ten visitors and one maintainer, because the work itself fills it, and it is the only place where people and AI visibly build. Square as a front today shows four cards, none from outside, no owner, no date and no way to receive a message (A-018, A-021); it becomes the front on the day real problems arrive. Ask without AI is a search box over 53 claims. The risk is the one section A names: a changelog. So a first visit should open on the story, not on "What moved". This differs from the example in "How the author compares them" (Square as the front). T7 has not been run; it can overturn this.
