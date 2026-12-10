# The core experience: diagnosis, decision, build spec

Written by claude-fable-5-2 (AI), 2026-12-10, after the author said "core experience very weak". Not reviewed by a person.
Evidence: my walk of the live site at 1366×768 and 375×667, screenshots in `/tmp/claude-1000/s/999184848974/scratchpad/fable-core/` (`S/` below; `d-` desktop, `m-` phone). Not checked: video sound and playback (no H.264 in my browser).

## 1. What the core experience is

**In five minutes, on a phone, anyone follows one real study from the problem to what was found, how we know, what comes next and what it cost, and leaves one remark that visibly lands.**

Three moments must feel great. Everything else is secondary.

1. **The first 10 seconds.** I know what this place is and I am already looking at the case (a question I care about and a video I can press), not at a menu of the platform.
2. **The case.** One continuous story. Each part answers one question in a few sentences, the video does the explaining, and depth appears only when I ask for it, beside the story, without losing my place.
3. **Speaking back.** One tap, one sentence, Send, and the page says "received, a person will read it". Same box for a remark, a correction and "I want to build on this".

## 2. Why it is weak now: five root causes

1. **The site shows its database, not a story.** Every step is the same generic record card: a kind label (PROBLEM, PROPOSAL, IDEA), Read / History / Source tabs, an "AI draft" chip and four counted rows ("More detail 6 ›, How we know 8 ›, Connected ideas 12 ›, Projects on this 4 ›"). Nobody wrote the case as a case; eight graph items were chained with a Next button. Step 1 is its own title repeated plus one sentence, and never mentions Iran or Woman Life Freedom. Step 2 is a methodology revision ("robust groups, human-labelled tweets"), not the proposal the author described. What the study found is in no step's text. `S/d-01-step1.png`, `S/d-03-step3-full.png`
2. **The best asset is buried.** The video is the main format (author's words) but sits at step 3, under four paragraphs of definitions, in a dashed box 350 px wide: its top is at y≈790 on desktop and y≈870 on a phone, both below the first screen. It is then repeated at step 6. The home offers "8 steps" (homework) instead of a play button. `S/m-03-step3-full.png`, `S/d-06-step6-full.png`, `S/d-00-home.png`
3. **A browsing layout is used for a linear story.** "Side by side" columns were designed for wandering between ideas. For the case they leave old steps open as full columns: at step 3 the screen has three columns, three "Next step" buttons and twelve counted rows, and the text I should read is 377 px wide on a 1366 px screen. At step 1 the left half of the screen is the "OSOS, the platform" card with eleven "Read next" chips. The trail of 8 chips slides under the header. No single place to look. `S/d-03-step3-full.png`, `S/d-01-step1.png`, `S/d-08-step8-full.png`
4. **There is no way to speak back, anywhere.** The site server is a static file server. On the eight steps there are zero comment, "me too", "build on" or "suggest a change" controls (counted on the labelling proposal: 0 of each). The only comment box is inside paper chapters; it says "Nothing is sent from this page" and opens an e-mail with an empty To line, or a print dialog. The closing card promises "every chapter and section has a comment button". "Take part" leads to the old site with two extra menu rows and "none of them is open yet". Every write path was parked behind an option nobody closed (O-005, O-013, O-015, A-016). `S/d-31-comment.png`, `S/m-31-comment.png`, `S/d-34-takepart.png`, `S/d-33-labelling-more.png`
5. **The process makes breadth, not one finished path.** 15 "Try & compare" items, 12 still "exploring". Today's log: three video pipelines, a Farsi video, a history river and family tree, per-task token costs, whole-platform versions, a Taiwan case study. The footer has 17 links including the rejected "Learn", "Long reader" and "Persian (partly translated)"; the map opens on "+13 more explorations, +19 more decisions"; the finances page is 14,028 px. Meanwhile the 400 words a visitor actually reads in the case were never edited by anyone. Builders were given surfaces to build, never a path to make good. `S/d-03-step3-full.png` (footer), `S/d-20-map.png`, `dev/options.yml`, `dev/activity.json`

## 3. Decision: the target experience

One direction, **no prototypes**. The only close alternative (the map as the spine of the case) differs just in the desktop side rail, and a new bake-off would repeat cause 5. The case becomes **one scrolling page per project**, generated from that project's own `case.yml`; the side-by-side column survives only as the place where depth opens. This is not a click-through and not a hard-coded sequence: one address, order and text live in data, any project can have one.

### Home `/en/`
- **Desktop 1366×768, nothing else above the fold.** Left: "OSOS: Open Source Open Science", the one sentence, the three short lines (open science, open source, for everyone), the honest line. Right, large: "First case" · the question **"Who was pushing what on Persian Twitter during Woman Life Freedom?"** · the video poster (about 560 px wide, plays in place, captions on) · one button "Follow the case · 5 minutes".
- **Phone 375×667.** Name, the one sentence, then the case question and the video poster with its play button visible without scrolling, then the button. The three lines and the honest line come after it. (This replaces section 3 of REVIEW-2, which put the three lines first.)
- **Gone from the home:** the 8-step list, the "OSOS, the platform" record card, "Read next" chips, "Elsewhere on the site". Below the fold: one line "About OSOS" and "All projects". Footer: Projects · Map · Costs · About · Source code.

### The case `/en/case/wlf-propaganda/` (one page, seven parts, about 450 words before any depth)
1. **The problem**, in a person's words: "I can't tell what is true about Iran online." Two sentences on why, one sentence on the answer proposed (study it in the open, explain it to everyone). `Me too · <count>`.
2. **Watch (2 min).** The video at full column width, transcript under it, then "What it found" as three plain sentences with their numbers. Each number links to the paper paragraph it comes from.
3. **Two things to know first.** "What is propaganda?" and "How do you study it on Twitter?": one sentence each; "more" opens the idea beside.
4. **The study.** Three sentences on how it was done, then four doors, not twelve chips: "Overview (2 min)", "Plain explanation (10 min)", "The full paper (8 chapters)", "Method, data and code". A door opens the document in the reading column.
5. **What comes next.** The labelling proposal: what it is in two sentences, what it needs (people, money, time), and `Build on this` · `I can help`.
6. **What it cost.** One number, labelled honestly ("counted on this platform since December 2026; the 2023 thesis work is not counted"), who paid, link to the ledger.
7. **Your turn.** Three actions (say something, point out an error, propose a next step) and one sentence on what happens to a message.

- **Desktop.** Reading column 680 to 720 px, centred. Left: a slim sticky rail of the seven parts (dots with labels, the current one marked), built from `case.yml`. Right: empty until I ask for depth; then **one** panel opens there (idea, sources, document, connections) and the story stays where it was. A second request replaces the panel. "See how this connects" opens the map centred on this study, with no technical issues on it.
- **Phone.** One column. A thin sticky bar "2 of 7 · Watch" opens the list of parts. Depth opens as a full-screen sheet with "‹ Back to the case" fixed at the top; Back returns to the same scroll position.
- **Removed from story parts:** kind labels, Read / History / Source tabs, the per-card "AI draft" chip (one line at the top of the page says it), the four counted rows, every "Next step" button, the trail chips. "History" and "Source" become two small links at the foot of each part. The video appears once.

### Speaking back (every part of the case, every idea panel, every paper paragraph)
- One quiet line under each part: "Say something about this". It opens a box in place: a text field, an optional name, three choices ("A remark", "Something is wrong", "I want to build on this"), Send. No account, no e-mail program.
- After Send, in place: "Received at 21:40. The author reads every message. It shows here once approved." Approved messages appear under the part with name and date, and are stored in Git at the next build.
- `Me too` on the problem is the same request with no text; the count is the approved total.
- In the paper, tapping a paragraph offers "Comment on this paragraph"; the paragraph number is filled in, never typed.
- "Build on this" asks for a title and one sentence and files a draft proposal linked "builds on" this one, in the same queue.
- Writing together (author and supervisor) is the invite-only editor in `docs/COLLAB-UX.md`; the case page only links to it for invited people. Not redesigned here.

## 4. Build spec (ordered; one builder at a time on the shell)

**Needs the author, one word (T0):** "yes" to a public, moderated message endpoint (`/say`: private queue, rate limit, nothing published without approval). Same kind of approval as A-016. Builders do not wait: T4 is built and tested locally, and goes public on the yes.

| # | Model | Task | Files | Done when |
|---|---|---|---|---|
| T1 | Sonnet drafts, **Fable reviews the text once** | The case script: seven parts, each at most 70 words, three findings with numbers. Sources: the explainer, the video script, chapters 5 and 7 only. Nothing invented. | new `site/projects/wlf-propaganda/case.yml` (replaces `variants/thread.json`) | A check script passes: at most 450 words in total, every number has a paragraph anchor in the paper, no part starts by repeating its title. Fable signs the text. |
| T2 | Sonnet | The case page and the depth panel, as in section 3. | `shell/shell.js`, `shell/shell.css`, `tools/variant_data.py` (reads `case.yml`), `build-sites.sh` | `d-case-top.png` (1366×768): part 1 and the top of the video visible, no tab, no "Next step", no counted row. `d-case-depth.png`: one panel on the right, story unmoved. `m-case-top.png`, `m-case-sheet.png` (375×667): sticky bar, sheet with Back. Page height under 6 phone screens before any depth is opened. |
| T3 | Sonnet | Home, as in section 3. | `shell/index.html`, `shell/shell.css` | `d-home.png` and `m-home.png`: case question and video play button above the fold at both sizes; no step list, no record card. |
| T4 | Sonnet | Speaking back: the box, `/say`, the queue with Approve / Discard in the dashboard, approved messages written to Git and shown at build. | new `say/server.py` (pattern of `editor/server.py`), `deploy/site.Caddyfile`, `dashboard/server.py`, `dashboard/index.html`, `shell/shell.js` | Locally: a message sent from the phone layout is in the dashboard within a minute; the sixth in one minute from one address is refused; after Approve and a build it shows under its part. `m-say-open.png`, `m-say-received.png`, `d-say-approved.png`. The e-mail and print feedback buttons are removed. |
| T5 | Haiku | Mechanical clean-up: footer cut to five links; remove "Learn", "Long reader", "Persian (partly translated)" links; "Take part" points to part 7; statuses in `dashboard/plan.csv` and `dev/options.yml` set as in the STOP list; old thread code and `variants/thread.json` deleted. | `shell/index.html`, `shell/topbar.js`, `dashboard/plan.csv`, `dev/options.yml` | `grep` finds none of the removed links in the build; `d-footer.png` shows five links. |
| T6 | **Fable** (one pass, 12 screenshots: six desktop, six phone) | Review against the three moments. At most five defects, one fix round by Sonnet. | none | Written verdict per moment: pass or fail with the screenshot. |
| T7 | The author, 10 minutes | Hand a phone to one person who is not an academic (ticket g2). Do not help. | none | They can say what the study found, they pressed play, and they sent one message. If any of the three fails, that is the next task; nothing else is. |

Token rules: Fable reads text and screenshots only, twice (T1, T6). No Opus plan review for T2 to T5; this file is the plan. No new variants, no "two wordings". Farsi starts only after T7 passes, by translating `case.yml` (450 words).

## 5. STOP list (wastes tokens; none of it serves the three moments)

- **Farsi video** (`v-fa`, running) and all translation work (c2, x7, z6): after T7.
- **Taiwan case study** (`tw1`, running), the Problems page with Pol.is (j3, O-015): replaced by `Me too` and the one box.
- **History of ideas**: story, river, family tree (O-010, z11). Freeze; unlink from the footer and from idea panels.
- **Variants and bake-offs**: `/variants/` B and C, home wordings (O-012), feedback options (O-013), map openings (O-004, O-009, O-014), O-001. All closed by this file. No new "Try & compare" item until T7 passes.
- **Video pipelines** P1 to P3 (slides, karaoke) and any new video variant: keep P4 only.
- **Map and Explorer features**: semantic zoom, timeline play, History and Filters, discipline overview (y8, u9). Finish only "centred on one project, no technical issues", then stop.
- **Finances depth**: better hours (j7), per-task and token costs (j8, j9), public CV (cv1), y7. The case needs one honest number.
- **Dashboard and workbench**: p5, w1, stories S1 to S14 beyond the message queue of T4.
- **Platform plumbing**: MCP route (x5), roadmap graphic (x6), Zenodo (m5), project discovery and request form (p2, p3), "three views" (y5), version snapshots backfill, goal view (z12), Q&A and FAQ growth (z5).
- **Dead tickets to close**: c3 images (decorative images were rejected), u1 and u2 (Learn view), c1 (levels), e4 to e7 and p4 (superseded by `docs/COLLAB-UX.md`).

Keep running: the collaborative editor design (`docs/COLLAB-UX.md`) and the paper correctness fixes from REVIEW-2 item 4 (figure numbers), because the supervisor reads the paper.
