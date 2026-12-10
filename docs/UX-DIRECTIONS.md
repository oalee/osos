# OSOS UX directions

Written by claude-fable-5-2 (AI), 2026-12-10, from the author's complaints, the design documents and screenshots of the live site (build `928bed1`) at 1366 px and 375 px. Not reviewed by a person. Screenshots are in `/tmp/claude-1000/s/999184848974/scratchpad/fable/` (called `S/` below; the folder is temporary, copy what you need).

## (a) The most damaging problems seen

1. **The front page is a pile of boxes, and the idea path is hard-coded.** Three boxes, a search box, four more boxes, then "Follow one idea" as fixed steps 1–4 (Democracy, a problem, what could help, a case), then a bar "61 planned steps: 39 done". Eleven boxes before any knowledge. The steps are written by hand for one idea and cannot work for a second. On a phone the first screen shows two explanation boxes and nothing to do; the page is 3,656 px tall. `S/front-desktop-full.png`, `S/front-phone.png`
2. **You cannot open or join a project.** "Propose an idea or a project" says "Sending is not open yet" and then lists eight questions. "How to contribute" says "none of them is open yet". A project page has no Edit, Join or Open button at all. The address `/en/wlf-propaganda/` (the project's own slug) returns a blank white 404. `S/start-project-desktop.png`, `S/contribute-desktop.png`, `S/project-wlf-desktop.png`
3. **The Explorer opens on things the site does not have.** Nine identical circles: Formal sciences, Natural sciences, Humanities… a library classification, not OSOS content. Real projects appear only after clicking into "Social sciences". Above the map sit a Play button, a version dropdown, a slider and two checkboxes. On a phone the controls take the first 370 px and the labels are cut off ("Accessible kno…"). `S/explorer-desktop.png`, `S/explorer-inside-desktop.png`, `S/explorer-phone.png`
4. **Depth is not progressive; everything is dumped on one page.** The propaganda article is 9,084 px on desktop and 15,703 px on a phone: one plain paragraph, then References straight away, then a row of seven view buttons, then connections, a 13-card timeline, an argument tree and a comparison table, all open. "Reading: Plain ▾" is the rejected level selector under a new name. Nothing "goes over there" when you want more; it is all already here. `S/topic-propaganda-desktop-full.png`, `S/topic-propaganda-phone.png`
5. **Basics are forced on every page.** "Start here" leads to "What is science?", and a second menu row (What is science? · What is open science? · What is open source? · Why both · Vision) sits above an article about propaganda. `S/topic-propaganda-desktop.png`
6. **A project page is navigation before content.** Title, a "Changes (8)" button, six pills (Overview, Explainer, Paper, Method, Data & code, Process log), then five links repeating the same places, then a testing notice; the first sentence is at 420 px. The Projects list page is itself labelled "PROJECT · ACTIVE" and has its own Connections, Timeline and Discuss sections, and Previous/Next buttons in a fixed order. `S/wlf-overview-desktop.png`, `S/projects-desktop-full.png`
7. **Two applications and a wall of "not yet".** The Explorer has its own header, search and theme switch and a "Back to OSOS" link. Every page carries "Testing: written with AI, not yet reviewed", most also "Discussion is not open yet"; the box says "Search or ask" and the link below says "How asking will work". `S/explorer-desktop.png`, `S/front-desktop.png`
8. **The dashboard talks in ticket codes.** "10 questions need you" is the biggest thing on it; tickets are "m6", "c3", "y5"; roadmap phases run 0, 1, 2, Gate, 3, 4, 5, 6, 6, 7; "No agent activity recorded yet" while agents work. The author cannot see what is happening now or try a result. `S/dashboard-desktop-full.png`

What works and stays: the search results (grouped, with Read · Map · History per result, `S/front-search-desktop.png`), the breadcrumb on topics, the plain paragraph itself, and the name plus one-line explanation at the top of the front page.

## (b) Three directions

Rules for all three: the first screen starts with "OSOS: Open Source Open Science" and one plain sentence. No Basics menu: "what is science" is an ordinary article, linked from the words that need it. No level selector. No numbered steps written by hand; every list comes from the graph data. One header (OSOS, search, Projects, theme). One status line per page at the bottom. Each variant covers the same 12 items (OSOS, open science, open source, propaganda, democracy, the manipulation problem, digital democracy, vTaiwan, the WLF project and its explainer, video explanations, explaining propaganda) and links to the current site for the rest.

### A. "Side by side": read on the left, more opens beside it

- **Idea:** the author's own sentence, "if you want more details it goes over there". An article is short. Anything deeper opens in a second column next to it, without leaving. Opening something in that column pushes a third; the row of columns is your trail.
- **First screen:** the name, one sentence, and directly below it the OSOS article itself in this format (about 120 plain words). Words like "open science", "projects", "propaganda" are links that open beside it. A search box in the header. Nothing else.
- **An idea page (column):** title; one sentence; a plain paragraph (at most 150 words); then a short list of closed rows: "More detail", "Why it matters", "How we know (sources, claims)", "Connected ideas", "Projects on this", "History". A row opens its content in the next column. "Connected ideas" shows a small map of direct neighbours only (at most 12 nodes); clicking a node opens that idea as the next column.
- **Project:** opens as a column with the summary, status, what is needed, and two buttons: "Edit" and "Suggest a change".
- **Phone:** one column at a time; the trail is a row of chips at the top; "more" slides in from the right, swipe back to return.
- **Cut:** the separate Explorer, the view-button row, timeline and argument tree on the page (they become rows that open beside), the sidebar, Previous/Next.

### B. "The map of what is here": the site's own content as the home

- **Idea:** the author's "it was better when it just showed what the site had". The home is a small, honest map of what exists: the projects and the topics that have an article, about 15–25 nodes, with no academic disciplines and no empty areas.
- **First screen:** the name and one sentence in a strip at the top; below, the map fills the screen. Projects are squares, ideas are circles, problems are triangles; size shows how much there is to read. A list with the same items sits beside it (below it on a phone, where the list comes first and the map is a button).
- **Clicking a node:** a card opens over the map with one sentence, the plain paragraph and three buttons: "Read more" (the card grows to the full article with closed sections), "Show what connects" (the map re-centres and shows neighbours), and for projects "Open project".
- **Project:** the card becomes the project page: summary, parts (explainer, paper, data), "Edit", "Suggest a change".
- **Navigation:** search finds a node and flies to it; the browser Back button undoes each step; every state is an address.
- **Cut:** the discipline tree as entry, version player, "show technical / show works" checkboxes (one "Filter" menu), separate article pages for the 12 items, the Find-projects tab (the list does it).

### C. "The workbench": everything is a document you can open and edit

- **Idea:** OSOS as a place where work is done, closest to GitHub plus a document editor. For people who arrive to do something: the author, co-authors, reviewers.
- **First screen:** the name and one sentence; a button "Open a project"; then "Being worked on now": a list of projects and articles ordered by last change, each row with title, one sentence, topic, when it changed. A topic filter at the side. No map.
- **A document page (idea or project part):** the text, with three tabs only: Read, Edit, History. Edit has a switch at the top right: "Source" (text on the left, preview on the right, like Overleaf) or "Rich text" (toolbar, like Google Docs). Both open the same file; the choice is remembered. History is a slider over saved versions with changes highlighted.
- **Depth:** each document starts with a summary; sections below are collapsed headings; "Related" at the end lists linked documents from the graph.
- **Project:** a folder page: summary, list of its documents, "New document", who is working on it.
- **Cut:** the map, the goal and progress pages, the records index (records are documents in the OSOS project folder), the timeline and argument views.

Editing in all three: on the public site "Edit" opens the built-in editor read-only with a "Suggest a change" box that sends the change to the author's queue (A-004). On the author's machine (dashboard) the same button saves straight into Git. Two editors, one Markdown file, every save a commit (decision A-002).

## (c) Which first, and how the author compares

- **Build A first.** It answers the most complaints at once (progressive depth, no forced basics, no hard-coded steps, no page dump), works for a reader who arrives on one shared link, and reuses the existing texts unchanged. B second: it is mostly the current Explorer with a different data filter and a card, so it is cheap. C third: it depends on the editors.
- **My expectation:** the result will be A as the reading experience, with B's small map as A's "Connected ideas" and front-page picture, and C's editor behind the Edit button. Building all three tells us which parts to keep.
- **Side by side:** `/variants/` is a page with three large links, `/variants/a/`, `/variants/b/`, `/variants/c/`, one screenshot each, and the same five things to try: (1) find out what OSOS is; (2) understand propaganda, then get more detail; (3) see what propaganda connects to; (4) open the WLF project; (5) change one sentence. Every variant has a small bar at the bottom: "Variant A · switch to B · C · current site". The dashboard's "Try & compare" tab shows them as item O-001 with "pick", "drop" or "mix: take this part" per variant and a note field.
- **Options file:** the three directions are item O-001 in `dev/options.yml`, shown in the dashboard's "Try & compare" tab with a screenshot and address per option; the editors (O-002), version switching (O-003), the map's first screen (O-004), the first write path (O-005), public wiki editing (O-006) and opening a project (O-007) are listed the same way. Each has a default so work never waits, and the alternatives are built where the plan below says so. When a builder finishes an option it sets `state: ready` and fills `url` and `screenshot`.
- **Variants are not indexed** (`noindex`) and are not linked from the public front page until the author picks.

## (d) Switching the whole platform by version

The call: **keep every published build as a frozen copy, and let a visitor switch the whole site to any copy.** A build already contains the interface, the Explorer and the output of every algorithm (graph, API, search index), so a frozen build is the platform at that moment. No rebuild is needed to look back.

- **Storage:** after each publish, `tools/snapshot.sh` copies the build to `site/_snapshots/<date>-<commit>/` with `rsync --checksum --link-dest=<previous snapshot>`, so files that did not change take no extra space. A build is 138 MB; most of it (script bundles, fonts) is identical between builds, so expect 5–30 MB per snapshot. Limit: 10 GB in total. Keep every snapshot for 14 days, then one per day, and never delete a pinned one. The script prints the total after each run and refuses to add if over the limit until old ones are thinned. Worst case with no sharing at all: 70 full builds fit in 10 GB.
- **Switching:** the public web server already sends everything to the site container on port 8091, which the agent controls. Replace its plain file server with a small Caddy container (configuration in the repository, site folder mounted read-only). If the browser has the cookie `osos_version=<name>`, files are served from that snapshot; otherwise from the current build. Because all addresses stay the same (`/en/…`, `/explore/`, `/api/…`), old pages, the old Explorer and old data work together unchanged.
- **Interface:** `/versions/` lists snapshots with date, a one-line plain summary of what changed in the interface or algorithms, and a "View the site as it was" button. While an old version is on, a bar on every page says "You are viewing OSOS as of <date> · Back to today". The bar is one small script included in every page from now on and added to older snapshots when they are made.
- **The past:** backfill four landmarks by building old commits in a Git worktree with a "snapshot only" switch (no restart, no publish): the last build with the old MyST interface, the first Explorer that showed only the site's own content, last night's build, and today's.
- **Algorithms you can re-run:** the code that makes the graph, API and translations is in the same commit as the build, and each snapshot records its commit, so `git worktree add` at that commit reproduces it. No extra machinery.
- **Not chosen:** one container per version (memory and ports), rebuilding on demand (about ten minutes per switch), separate web addresses per version (certificates need the author).
- The same server also forwards `/mcp` (A-009) and the message form (A-004), and serves `/variants/`, with no sudo.

## (e) The next 12 hours, in order

Two builders in parallel (lanes 1 and 2); Fable reviews at the marked points. Nothing below needs the author.

| # | Hours | Lane | Item | Done when |
|---|---|---|---|---|
| 1 | 0–1 | 1 | Finish opening a project from the dashboard (in progress) | In the dashboard, "Open a project" with a title and summary creates `site/projects/<slug>/`; after one build `/en/<slug>/` returns 200 and the project appears in the Explorer list. A screenshot of both is saved. |
| 2 | 0–1 | 2 | Finish the Explorer overview and front-page links (in progress) | The Explorer's first screen shows only projects and topics that have an article (no "Formal sciences"); the Play/version controls are behind one "History" button; at 375 px the map or list starts within the first 200 px. |
| 3 | 1–1.5 | 1 | Project addresses and a real 404 | `/en/wlf-propaganda/` and every project slug redirect to the project's page; an unknown address shows a page with search, not a blank screen. |
| 4 | 1.5–3 | 1 | New site server (Caddy container on 8091, read-only mount) | `curl` of `/en/` is unchanged; `/variants/` returns 200; `/mcp` answers from the MCP server; with the cookie `osos_version` set to a snapshot name, the footer shows that snapshot's build id; the old container is removed. |
| 5 | 3–4.5 | 1 | Snapshots and `/versions/` | `tools/snapshot.sh` runs at the end of the build; `/versions/` lists at least five versions (today plus four backfilled); choosing one changes the front page and the Explorer; the bar returns to today; `du` of `site/_snapshots` is printed and under 2 GB. |
| 6 | 1–2 | 2 | Shared data for variants: `tools/variant_data.py` writes `content.json` | The file has the 12 items, each with: one sentence, plain paragraph, deeper sections, sources, neighbours from the graph, projects, file path in Git. A check script fails if any field is empty. |
| 7 | 2–5 | 2 | Variant A at `/variants/a/` | A Playwright run does tasks 1–4 of section (c) in at most 6 clicks in total, at 1366 px and 375 px, with no horizontal scroll and no page taller than 3 screens before the reader opens something. Screenshots saved. |
| 8 | 5–5.5 | — | Fable reviews A from the screenshots | A written list of at most five defects; the builder fixes them and re-runs the check. |
| 9 | 4.5–7.5 | 1 | Two editors in the dashboard on the same file (`/edit?path=…`, Source and Rich text) | Change one sentence in Rich text and save: `git log -1 -- <file>` shows a new commit and `git diff HEAD~1` shows only that sentence (front matter and `:::` blocks untouched). Reopen in Source: the same text. Repeat in the other direction. |
| 10 | 5.5–7.5 | 2 | Variant B at `/variants/b/` | Same Playwright tasks 1–4 pass; the first screen has at most 25 nodes, all with a page; the list and map show the same items. |
| 11 | 7.5–9.5 | 2 | Variant C at `/variants/c/` | Tasks 1–4 pass; Edit opens the editor from item 9 on the same file (read-only with "Suggest a change" on the public address). |
| 12 | 7.5–9 | 1 | Message form and queue (A-004), and "Suggest a change" | Sending the form on the public site adds one entry to the private queue; it appears in the dashboard within a minute with Approve and Discard; a sixth message in one minute from one address is refused; nothing is published without Approve. |
| 13 | 9.5–10 | 2 | Add "Edit" and "Suggest a change" to variants A and B | Task 5 of section (c) passes in all three variants. |
| 14 | 10–10.5 | 1 | `/variants/` compare page and `dev/options.yml` | The page shows three links, three screenshots and the five tasks; in the dashboard's "Try & compare" tab O-001 shows all three options as ready with screenshot and address, and O-002 to O-005 show at least their default option as ready. |
| 15 | 10.5–11.5 | — | Fable reviews B, C and the compare page | At most five defects each, fixed and re-checked; anything not fixed is listed on the compare page as a known gap. |
| 16 | 11.5–12 | 1 | Publish and report | One publish through `publish.sh`; a snapshot exists for it; the dashboard's first line reads "Three variants are ready to try" with the link; the direction log and typo-corrected version follow A-003. |

If a lane finishes early, build a second option rather than polish the first: the second map opening (O-004 `around-one-item`) as a switch in variant B, then versions under their own address (O-003 `frozen-builds-path`) for one snapshot. After that: remove the Basics menu row and the "Reading" selector from the current site, and replace the per-page "not open yet" lines with the one working form.
