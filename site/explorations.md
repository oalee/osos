---
title: "Explorations: what we tried"
options:
  provenance:
    made_by: "AI: claude-opus-5-5, from the Git history, the prompts and the author's instructions"
    prompt: provenance/prompts/43-explorations-log-records.md
    human_reviewed: false
---

# Explorations: what we tried

**OSOS is research and development, so trying things is part of the record. This page lists what was tried, what came of it, and what was dropped. A failed attempt is knowledge too.**

The author asked for this log: "so we explore ideas, and kinda wanna also record which ideas was explored, what came, and what was dropped" (the author's instructions of 2026-12-09; the time of this message is not yet in the [instructions log](https://ososcience.duckdns.org/provenance-files/direction.md)). The format is in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 4a.

**How to read an entry.** Each exploration has an ID that never changes, such as `osos/E-001` (exploration 1 of project `osos`). It shows the idea or hypothesis, what was tried (with links to the commits in Git and the prompts given to AI workers), the result, the outcome, the reason and who decided. There are four outcomes:

- **kept**: it worked and is in use;
- **changed**: it worked in part and was turned into something else;
- **dropped**: it was removed from the site, but stays here and in Git;
- **in-progress**: still being tried.

Dropped features are no longer on the site, but you can still see them: every entry links to the commits where they were made and removed. Questions, problems, ideas and decisions are on [Ideas & decisions](decisions.md). Explorations also appear in the [map in OSOS Explorer](https://ososcience.duckdns.org/explore/#/map). Where the record does not say something, the entry says "Not recorded". Times are in UTC. Commit times in Git are shown in the author's local time, one hour ahead.

Newest first, by when the exploration started.

| ID | What was tried | Outcome |
|---|---|---|
| [E-017](#e-017) | A custom reader for the wiki layer | in-progress |
| [E-016](#e-016) | MediaWiki for the wiki layer | in-progress |
| [E-015](#e-015) | A wiki seed of main scientific topics from Wikipedia | kept |
| [E-014](#e-014) | Explorer map layout: force layout, project hubs, semantic zoom | changed |
| [E-013](#e-013) | Static idea maps drawn with Graphviz | dropped |
| [E-012](#e-012) | A read-only MCP server for AI assistants | kept |
| [E-011](#e-011) | Audience levels from a method (PIAAC and plain language) | kept |
| [E-010](#e-010) | Overleaf Community Edition as the editor | in-progress |
| [E-009](#e-009) | Projects listed in the wiki sidebar | dropped |
| [E-008](#e-008) | Project cards in a grid | dropped |
| [E-007](#e-007) | A separate Learn view | dropped |
| [E-006](#e-006) | Decorative images, share cards and a silent video | dropped |
| [E-005](#e-005) | A hand-copied Farsi site | dropped |
| [E-004](#e-004) | Explainers with one tab per audience level | dropped |
| [E-003](#e-003) | Numbered projects | dropped |
| [E-002](#e-002) | Six layers of an idea, then a levels × artifacts grid | dropped |
| [E-001](#e-001) | Fidus Writer as the writing and review editor | changed |

(e-017)=
### E-017 · A custom reader for the wiki layer

`osos/E-017` · outcome: **in-progress** · Would a small reading site built for OSOS fit the wiki layer better than MyST or MediaWiki? A first trial reads well and scales; it has no browser editing.

- **Hypothesis:** A purpose-built static reader over the existing JSON API and Git could do what the wiki layer needs: a reader setting for length and difficulty, right-to-left as a normal setting, one header with one search, embedded views, and very many generated pages. MyST fits these worst ([platform options](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/platform-options.md), recommendation 3).
- **What was tried:** An evaluation of platform foundations compared MyST, Quarto, MediaWiki, Wiki.js, knowledge bases, documentation frameworks, a custom reader and hybrids ([prompt 39-followup-4](https://ososcience.duckdns.org/provenance-files/prompts/39-followup-4.md); `docs/platform-options.md` in commit [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e)). It recommended a short trial of the same slice in the serious options, one of them "a custom static reader". An AI worker then built a local trial with Astro: a landing page, one page template for every kind of item (238 real items), a reader setting for difficulty and length, search, and one Farsi right-to-left page ([trial report](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/trial/reader/REPORT.md), commit [866b193](https://ososcience.duckdns.org/git/osos/osos/commit/866b193)).
- **Result:** From the trial report (written by AI, not reviewed by a person): the 240 real pages build in about 1 second; 100,000 generated test pages built in 62.6 seconds (measured), 1.6 GB. About 730 lines of code. The search index does not work at that scale (38 MB) and would need a chunked index such as Pagefind. There is no browser editing at all: every change is a Git commit. Gaps it lists: no menu on phones, no in-text "more detail" control, the reader setting not tested with people. The report recommends a custom reader for the reading side only, paired with whichever editing tool wins. Not yet reviewed by the coordinator or the author.
- **Outcome:** in-progress. Waiting for the review of both trials and the author's decision.
- **Reason:** The author: "also yes custom read can be explored" (the author's instructions of 2026-12-09; time not yet in the log). The evaluation's own caution: the cost is owning the code, "a real risk for one maintainer".
- **Decided by:** The author asked for the trial. The AI coordinator (claude-opus-5-5) runs it. No adoption without the author.
- **Dates:** started 2026-12-09 (evaluation prompt at 22:01:48); trial report committed 2026-12-09 (commit at 22:52 UTC); not decided.
- **Commits:** [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e) (the evaluation), [866b193](https://ososcience.duckdns.org/git/osos/osos/commit/866b193) (the trial code and report).
- **Prompts:** [39-followup-4](https://ososcience.duckdns.org/provenance-files/prompts/39-followup-4.md). The trial's prompt: not yet in the provenance log.
- **Related:** [D-005](decisions.md#d-005) (MyST for the public site), [D-024](decisions.md#d-024) (connected layers), [E-016](#e-016) (the MediaWiki trial).

(e-016)=
### E-016 · MediaWiki for the wiki layer

`osos/E-016` · outcome: **in-progress** · Should the wiki layer run on MediaWiki, the software of Wikipedia, so the public can edit in the browser?

- **Hypothesis:** If the public is to edit in the browser, MediaWiki brings what that needs (watchlists, talk pages, reverts, anti-vandal tools) and is proven at the largest scale, with right-to-left and translation support ([platform options](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/platform-options.md), section on MediaWiki).
- **What was tried:** The same platform evaluation as [E-017](#e-017) ([prompt 39-followup-4](https://ososcience.duckdns.org/provenance-files/prompts/39-followup-4.md), commit [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e)). The design document then recorded "Decision pending trial: public browser editing" (commit [0d65442](https://ososcience.duckdns.org/git/osos/osos/commit/0d65442)). A local trial was set up on the night of 2026-12-09: MediaWiki 1.47.0 with the Translate, UniversalLanguageSelector and MobileFrontend extensions. The trial's files are not in Git yet.
- **Result:** Not yet. The trial report is pending. The evaluation, written before the trial, said: "Do not migrate to MediaWiki now", because MediaWiki keeps revision history in a database, not in Git, which conflicts with principle 1 ("Everything is in Git").
- **Outcome:** in-progress.
- **Reason:** The author wants public editing in the browser within a year (design document, section 1a, "author, 2026-12-09"; the author's exact words are not in the [instructions log](https://ososcience.duckdns.org/provenance-files/direction.md)). If the trial confirms it, principle 1 is amended for the wiki layer: the wiki's history is the record for articles, mirrored to Git.
- **Decided by:** Running the trial: the AI coordinator (claude-opus-5-5) after the author's request. The decision itself waits for the author.
- **Dates:** started 2026-12-09 (evaluation prompt at 22:01:48); not decided.
- **Commits:** [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e) (evaluation), [0d65442](https://ososcience.duckdns.org/git/osos/osos/commit/0d65442) (design document: decision pending trial). The trial itself: not committed yet.
- **Prompts:** [39-followup-4](https://ososcience.duckdns.org/provenance-files/prompts/39-followup-4.md). The trial's prompt: not yet in the provenance log.
- **Related:** [D-005](decisions.md#d-005), [D-024](decisions.md#d-024), [E-017](#e-017).

(e-015)=
### E-015 · A wiki seed of main scientific topics from Wikipedia

`osos/E-015` · outcome: **kept** · A small set of main topics, quoted from Wikipedia with a plain version, as a showcase of what a wiki page can look like.

- **Hypothesis:** Filling the wiki with scientific knowledge would populate the map and give learners something to read ([I-016](decisions.md#i-016)).
- **What was tried:** An AI worker (claude-opus-5-5) wrote a proposal for a full import from Wikipedia, with three scopes and their costs, and seeded the [wiki](wiki.md) with main scientific topics: each page quotes Wikipedia's summary (CC BY-SA, attributed), adds an AI-drafted plain version and shows how the topic connects to OSOS ([prompt 40](https://ososcience.duckdns.org/provenance-files/prompts/40-opus-wiki-import-proposal-seed.md) and its follow-ups [40-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-1.md), [40-followup-2](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-2.md), [40-followup-3](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-3.md)).
- **Result:** 96 topics on the wiki (commit [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e)). The author had asked for "top 100"; why the count is 96: Not recorded. The plain versions are AI drafts, not yet reviewed by a person. How readers use the pages: Not recorded.
- **Outcome:** kept, as a showcase. The full import is queued, not started: see the proposal [Import scientific knowledge from Wikipedia](proposals/wiki-import/wiki-import.md).
- **Reason:** The author: "fill everytrhing scientic frim wiki there so map would be populated and also ideas/educations (but like queue those with cost analys, jsut do a few main subjects like we talked before)" ([author, 21:51:35](https://ososcience.duckdns.org/provenance-files/direction.md)) and "import like top 100 topics and categoreis (scientifcially)" ([author, 21:53:28](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author (seed now, full import queued with a cost analysis).
- **Dates:** started 2026-12-09T21:52:00; seed published 2026-12-09 (commit at 22:11 UTC).
- **Commits:** [e8b1c9e](https://ososcience.duckdns.org/git/osos/osos/commit/e8b1c9e).
- **Prompts:** [40](https://ososcience.duckdns.org/provenance-files/prompts/40-opus-wiki-import-proposal-seed.md), [40-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-1.md), [40-followup-2](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-2.md), [40-followup-3](https://ososcience.duckdns.org/provenance-files/prompts/40-followup-3.md).
- **Related:** [I-016](decisions.md#i-016), [Q-011](decisions.md#q-011) (verification of AI drafts), the [wiki-import proposal](proposals/wiki-import/wiki-import.md).

(e-014)=
### E-014 · Explorer map layout: force layout, then project hubs, then semantic zoom

`osos/E-014` · outcome: **changed** · The interactive map was laid out three ways in one evening; it now shows one level at a time.

- **Hypothesis:** An interactive map lets readers see how projects, records and topics connect ([I-010](decisions.md#i-010), [D-023](decisions.md#d-023)).
- **What was tried:**
  1. A force-directed layout for each connected group of items, groups packed in rows, items without links in a grid at the end (OSOS Explorer, [prompt 33](https://ososcience.duckdns.org/provenance-files/prompts/33-w7-explorer-app-dashboard-map.md), commit [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8)).
  2. Projects as large hubs, each with its records around it and a light "belongs to" line from each record to its project ([prompt 34](https://ososcience.duckdns.org/provenance-files/prompts/34-w7b-map-layout-and-ux-polish.md), commit [cc8ebfb](https://ososcience.duckdns.org/git/osos/osos/commit/cc8ebfb)).
  3. Semantic zoom, like a geographic map: the first view shows only the broadest topics; zooming in or clicking goes down one level; a breadcrumb and an Up button go back ([prompt 37-followup-2](https://ososcience.duckdns.org/provenance-files/prompts/37-followup-2.md), commit [8159130](https://ososcience.duckdns.org/git/osos/osos/commit/8159130)).
- **Result:** Layout 1, as reviewed by the AI coordinator: "Projects are clumped in the middle with overlapping labels; records float in disconnected clusters; ~20 records sit as isolated dots in a grid with no meaning", and "It does not answer 'what belongs to what'" ([prompt 34](https://ososcience.duckdns.org/provenance-files/prompts/34-w7b-map-layout-and-ux-polish.md)). Layout 2 answered that, but once topics, works and claims were added (commit [546ca02](https://ososcience.duckdns.org/git/osos/osos/commit/546ca02)) the author found the graph too detailed. Layout 3 is live. Tests with readers: Not recorded.
- **Outcome:** changed. The map stays; its layout is now semantic zoom.
- **Reason:** For layout 2: the coordinator's review above. For layout 3, the author: "the graph has too much deetails and is too much atm, maybe zoom through up and down idk" ([author, 21:57:46](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** Layout 1: the AI coordinator's brief (claude-opus-5-5) and the AI worker (claude-sonnet-5-5) that built the Explorer. Layout 2: the AI coordinator (claude-opus-5-5) after reviewing the live map. Layout 3: the author.
- **Dates:** started 2026-12-09T20:18:50; layout 3 asked for 2026-12-09T21:57:46.
- **Commits:** [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8), [cc8ebfb](https://ososcience.duckdns.org/git/osos/osos/commit/cc8ebfb), [8159130](https://ososcience.duckdns.org/git/osos/osos/commit/8159130).
- **Prompts:** [33](https://ososcience.duckdns.org/provenance-files/prompts/33-w7-explorer-app-dashboard-map.md), [34](https://ososcience.duckdns.org/provenance-files/prompts/34-w7b-map-layout-and-ux-polish.md), [37](https://ososcience.duckdns.org/provenance-files/prompts/37-w8-explorer-for-knowledge-graph.md), [37-followup-2](https://ososcience.duckdns.org/provenance-files/prompts/37-followup-2.md).
- **Related:** [D-023](decisions.md#d-023), [I-010](decisions.md#i-010), [E-013](#e-013).

(e-013)=
### E-013 · Static idea maps drawn with Graphviz

`osos/E-013` · outcome: **dropped** · The first idea maps were pictures. The author rejected them; the interactive Explorer replaced them.

- **Hypothesis:** One graph file in Git with typed links, drawn as clickable static SVG pictures and checked at every build, shows how ideas and projects connect ([D-013](decisions.md#d-013)).
- **What was tried:** `site/map/graph.yml`, the check script `tools/idea_map.py`, several SVG views drawn by Graphviz, a graph on the landing page and map tools for the MCP server ([prompt 32](https://ososcience.duckdns.org/provenance-files/prompts/32-w6-idea-map-and-project-graph.md), commit [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a)); the landing page then linked the map (commit [8565f1a](https://ososcience.duckdns.org/git/osos/osos/commit/8565f1a), [32-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/32-followup-1.md)).
- **Result:** Readers could not search, filter or zoom ([P-007](decisions.md#p-007)). The pictures and their pages were removed in commit [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8). The graph file and its check were kept: OSOS Explorer reads the same data.
- **Outcome:** dropped (the static pictures). Replaced by OSOS Explorer ([D-023](decisions.md#d-023)).
- **Reason:** The author: "the idea maps need to be interactive not just screnshot wtf thats just stupid" ([author, 20:18:05](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI coordinator (claude-opus-5-5) chose the new stack (Sigma.js with graphology).
- **Dates:** started 2026-12-09T19:58:09; dropped 2026-12-09T20:18:05.
- **Commits:** [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a), [8565f1a](https://ososcience.duckdns.org/git/osos/osos/commit/8565f1a), [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8) (removed).
- **Prompts:** [32](https://ososcience.duckdns.org/provenance-files/prompts/32-w6-idea-map-and-project-graph.md), [32-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/32-followup-1.md), [33](https://ososcience.duckdns.org/provenance-files/prompts/33-w7-explorer-app-dashboard-map.md).
- **Related:** [D-013](decisions.md#d-013), [I-010](decisions.md#i-010), [P-007](decisions.md#p-007), [D-023](decisions.md#d-023), [E-014](#e-014).

(e-012)=
### E-012 · A read-only MCP server for AI assistants

`osos/E-012` · outcome: **kept** · People's AI assistants can connect to OSOS and search it. Built and tested; not yet reachable from the internet.

- **Hypothesis:** A read-only MCP (Model Context Protocol) server lets people's AI assistants help them navigate OSOS and find related things ([I-001](decisions.md#i-001)).
- **What was tried:** The AI planner (claude-opus-5-5) designed it ([prompt 24](https://ososcience.duckdns.org/provenance-files/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)) and an AI worker (claude-sonnet-5-5) built it ([prompt 27](https://ososcience.duckdns.org/provenance-files/prompts/27-w3-read-only-mcp-server.md)): tools to search pages, read a page in a language, list projects and records, and read history and provenance (commits [baf5c6b](https://ososcience.duckdns.org/git/osos/osos/commit/baf5c6b), [5282c17](https://ososcience.duckdns.org/git/osos/osos/commit/5282c17)). Map tools were added later (commit [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a)).
- **Result:** Built and tested on the home server with 9 read-only tools (project status board). It is not publicly routed: the author must add the route with a script that needs administrator rights. Use by real assistants: Not recorded.
- **Outcome:** kept; waiting for the public route.
- **Reason:** The author: "Also I think makes sense for the platform to have a MCP (so people\s ai can connect to it and help navigate and found things related theyre looking for)" ([author, 16:59:17](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author asked for it; the AI planner designed it.
- **Dates:** started 2026-12-09T17:00:15; built 2026-12-09 (commit at 17:33 UTC). A separate decision moment: Not recorded.
- **Commits:** [baf5c6b](https://ososcience.duckdns.org/git/osos/osos/commit/baf5c6b), [5282c17](https://ososcience.duckdns.org/git/osos/osos/commit/5282c17), [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a).
- **Prompts:** [24](https://ososcience.duckdns.org/provenance-files/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md), [27](https://ososcience.duckdns.org/provenance-files/prompts/27-w3-read-only-mcp-server.md).
- **Related:** [I-001](decisions.md#i-001).

(e-011)=
### E-011 · Audience levels from a method (PIAAC and plain language)

`osos/E-011` · outcome: **kept** · The levels now come from published frameworks. They stayed as rules for writing, not as tabs for readers.

- **Hypothesis:** Audience levels anchored to the OECD PIAAC adult literacy levels and the ISO 24495-1 plain-language standard are better than levels chosen by feel ([D-001](decisions.md#d-001)).
- **What was tried:** The AI planner (claude-opus-5-5) proposed one difficulty scale (easy, standard, informed, expert, research) with test-reader profiles to check it ([prompt 24](https://ososcience.duckdns.org/provenance-files/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)). An AI worker wrote it onto the site, with `levels.yml` and a check script ([prompt 25](https://ososcience.duckdns.org/provenance-files/prompts/25-w1-navigation-decisions-levels.md), commit [0654231](https://ososcience.duckdns.org/git/osos/osos/commit/0654231)).
- **Result:** The levels were first used as tabs ([E-004](#e-004)). When the tabs were retired, the levels stayed as writing rules (commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88), [D-011](decisions.md#d-011)). The validation with real readers (five per level, per language) has not been done. Farsi calibration is deferred, because Iran did not take part in PIAAC.
- **Outcome:** kept, as writing rules.
- **Reason:** The author: "like i think instead of having the category intended artifacts for (child, etc) whats the methodoloy? this was arbitrary created" and "or shoudlnt it be a simple easy , mid, -?, expert, researcher in the field" ([author, 16:58:50](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The AI planner proposed it as an interim decision. Whether the author approved the scheme: Not recorded.
- **Dates:** started 2026-12-09T17:00:15; accepted as interim 2026-12-09 (exact time not recorded).
- **Commits:** [0654231](https://ososcience.duckdns.org/git/osos/osos/commit/0654231), [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88).
- **Prompts:** [24](https://ososcience.duckdns.org/provenance-files/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md), [25](https://ososcience.duckdns.org/provenance-files/prompts/25-w1-navigation-decisions-levels.md), [31](https://ososcience.duckdns.org/provenance-files/prompts/31-w5-basics-path-retire-tabs-learn-vision.md).
- **Related:** [Q-001](decisions.md#q-001), [D-001](decisions.md#d-001), [D-011](decisions.md#d-011), [E-002](#e-002), [E-004](#e-004).

(e-010)=
### E-010 · Overleaf Community Edition as the editor

`osos/E-010` · outcome: **in-progress** · Overleaf's free edition handles LaTeX perfectly, but it has no comments and no track changes.

- **Hypothesis:** Overleaf gives the author and supervisor the "overleaf like ui" the author asked for ([author, 14:13:14](https://ososcience.duckdns.org/provenance-files/direction.md)), and a self-hosted free edition could save into Git.
- **What was tried:** Web research comparing Overleaf Community Edition with Fidus Writer ([prompt 13](https://ososcience.duckdns.org/provenance-files/prompts/13-research-overleaf-ce-vs-fidus-with-git.md)). An attempt to set up an Overleaf-like editor with Git sync, trying the Ayakaleaf Pro fork first and Overleaf CE as the fallback ([prompt 16](https://ososcience.duckdns.org/provenance-files/prompts/16-set-up-overleaf-like-editor-with-git-sync.md)); its result: Not recorded. Then Overleaf CE 6.3.4 was installed in the side-by-side comparison of four editors, with the same sample chapter ([prompt 18](https://ososcience.duckdns.org/provenance-files/prompts/18-install-editor-bake-off-side-by-side.md), [18-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/18-followup-1.md)).
- **Result:** Checked in the running instance: no comments and no track changes in the free edition (the review panel is in the paid edition). The LaTeX sample imported perfectly. The path into Git is in the paid edition only. Farsi works only after extra TeX setup (XeLaTeX, xepersian). Learning curve for non-technical people, as estimated (not measured): steep. Source: the [editor research page](projects/collaborative-editor/collaborative-editor.md), commit [f5329fd](https://ososcience.duckdns.org/git/osos/osos/commit/f5329fd).
- **Outcome:** in-progress. Overleaf CE is still one of the four editors in the open comparison ([Q-002](decisions.md#q-002)).
- **Reason:** Comments in the writing editor are a requirement ([D-002](decisions.md#d-002)); OSOS uses only open-source editions.
- **Decided by:** The author picks the editor. Not decided yet.
- **Dates:** started 2026-12-09T14:22:18; not decided.
- **Commits:** [f5329fd](https://ososcience.duckdns.org/git/osos/osos/commit/f5329fd) (findings published). The test installation is local and not in Git.
- **Prompts:** [13](https://ososcience.duckdns.org/provenance-files/prompts/13-research-overleaf-ce-vs-fidus-with-git.md), [16](https://ososcience.duckdns.org/provenance-files/prompts/16-set-up-overleaf-like-editor-with-git-sync.md), [18](https://ososcience.duckdns.org/provenance-files/prompts/18-install-editor-bake-off-side-by-side.md), [18-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/18-followup-1.md).
- **Related:** [Q-002](decisions.md#q-002), [D-002](decisions.md#d-002), [D-010](decisions.md#d-010), [E-001](#e-001).

(e-009)=
### E-009 · Projects listed in the wiki sidebar

`osos/E-009` · outcome: **dropped** · Each project and its pages sat in the left sidebar. It did not make sense to the author and was hidden.

- **Hypothesis:** Listing each project's pages in the sidebar of the site lets readers move between them. The hypothesis was not written down at the time.
- **What was tried:** When the site was restructured around the platform, the project pages became children of "Projects" in the table of contents, so they showed in the sidebar ([prompt 09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), commit [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)).
- **Result:** The sidebar mixed numbered project names with page lists ([P-006](decisions.md#p-006)). The project pages were hidden from the sidebar in commit [546ca02](https://ososcience.duckdns.org/git/osos/osos/commit/546ca02). Projects are now found through search, topics and OSOS Explorer.
- **Outcome:** dropped.
- **Reason:** The author: "the projects in sidelist dont make sense" ([author, 19:11:14](https://ososcience.duckdns.org/provenance-files/direction.md)), "so projects needs to be in a dashboard of somekind, not sidebar lol" ([author, 19:43:02](https://ososcience.duckdns.org/provenance-files/direction.md)) and, when it was still there, "the wiki still has the projects sidebar..........." ([author, 21:14:55](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI coordinator (claude-opus-5-5) hid the pages ([36-followup-5](https://ososcience.duckdns.org/provenance-files/prompts/36-followup-5.md)).
- **Dates:** started 2026-12-09T13:19:31; dropped 2026-12-09T19:43:02; removed from the sidebar 2026-12-09 (commit at 21:16 UTC).
- **Commits:** [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5), [546ca02](https://ososcience.duckdns.org/git/osos/osos/commit/546ca02) (removed).
- **Prompts:** [09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), [36-followup-5](https://ososcience.duckdns.org/provenance-files/prompts/36-followup-5.md).
- **Related:** [P-006](decisions.md#p-006), [D-014](decisions.md#d-014), [D-015](decisions.md#d-015), [E-008](#e-008).

(e-008)=
### E-008 · Project cards in a grid

`osos/E-008` · outcome: **dropped** · Projects shown as a grid of cards. The author said it would not work with 10,000 projects; projects are now found by search and topic.

- **Hypothesis:** A grid of cards, one per project, is an easy way to see and open all projects. The hypothesis was not written down at the time.
- **What was tried:** A grid of project cards on the [projects page](projects.md) of the wiki ([prompt 09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), commit [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)). Then the same idea in OSOS Explorer: "responsive cards" with search, filters and sorting ([prompt 33](https://ososcience.duckdns.org/provenance-files/prompts/33-w7-explorer-app-dashboard-map.md), commit [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8)).
- **Result:** In the Explorer, the card grid was replaced by "Find projects & proposals": a search box, filters, compact result rows and a "Browse by topic" tree ([prompt 37](https://ososcience.duckdns.org/provenance-files/prompts/37-w8-explorer-for-knowledge-graph.md), commit [8159130](https://ososcience.duckdns.org/git/osos/osos/commit/8159130)). The wiki's projects page still shows the old card grid at the time of writing; its clean-up is queued.
- **Outcome:** dropped (replaced by finding projects through search and topics).
- **Reason:** The author: "i still dont think project propsoal view is right. or project view in the main sense, imaging 10000 proijects, it wont do." ([author, 21:11:32](https://ososcience.duckdns.org/provenance-files/direction.md)). The design document's principle 5: "no lists that only work when short".
- **Decided by:** The author.
- **Dates:** started 2026-12-09T13:19:31; dropped 2026-12-09T21:11:32.
- **Commits:** [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5), [0347ea8](https://ososcience.duckdns.org/git/osos/osos/commit/0347ea8), [8159130](https://ososcience.duckdns.org/git/osos/osos/commit/8159130) (replaced in the Explorer).
- **Prompts:** [09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), [33](https://ososcience.duckdns.org/provenance-files/prompts/33-w7-explorer-app-dashboard-map.md), [37](https://ososcience.duckdns.org/provenance-files/prompts/37-w8-explorer-for-knowledge-graph.md).
- **Related:** [D-023](decisions.md#d-023), [D-014](decisions.md#d-014), [E-003](#e-003), [E-009](#e-009).

(e-007)=
### E-007 · A separate Learn view

`osos/E-007` · outcome: **dropped** · A phone-first "story mode" app for readers with no technical background. The author called it terrible; it was removed.

- **Hypothesis:** A separate, much simpler front door to the same content, made for an older person who uses a phone but has no technical knowledge, would be easier than the main site, which "feels like software documentation" ([prompt 07](https://ososcience.duckdns.org/provenance-files/prompts/07-build-public-learn-view-prototype.md)).
- **What was tried:** A static app at `/learn/`: one short screen at a time with a big picture, a Next button, and "Simpler, please" and "Tell me more" buttons to move between levels, in English and Farsi ([prompt 07](https://ososcience.duckdns.org/provenance-files/prompts/07-build-public-learn-view-prototype.md), commit [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf)). It was updated to the levels × artifacts model ([prompt 11](https://ososcience.duckdns.org/provenance-files/prompts/11-update-explainers-learn-video-to-new-model.md), [prompt 15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e)).
- **Result:** It was never tested with a non-technical reader: that step is still "To do" on the project status board. It was a second navigation system next to the site ([P-004](decisions.md#p-004)). It was removed in commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88); `/learn/` now sends readers to the basics path.
- **Outcome:** dropped. Replaced by the basics path (science, open science, open source, then both) ([D-022](decisions.md#d-022)).
- **Reason:** The author: "BTW the learn module is terrible, come with a better way! and lean from this mistakes, dont do terrible UX!!!!!!!!" ([author, 19:14:50](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI planner (claude-opus-5-5) wrote the retirement into the design document ([D-011](decisions.md#d-011)).
- **Dates:** started 2026-12-09T13:13:29; dropped 2026-12-09T19:14:50; removed 2026-12-09 (commit at 19:52 UTC).
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e), [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88) (removed).
- **Prompts:** [07](https://ososcience.duckdns.org/provenance-files/prompts/07-build-public-learn-view-prototype.md), [11](https://ososcience.duckdns.org/provenance-files/prompts/11-update-explainers-learn-video-to-new-model.md), [15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), [31](https://ososcience.duckdns.org/provenance-files/prompts/31-w5-basics-path-retire-tabs-learn-vision.md).
- **Related:** [P-004](decisions.md#p-004), [D-011](decisions.md#d-011), [D-022](decisions.md#d-022), [E-004](#e-004).

(e-006)=
### E-006 · Decorative images, share cards and a silent video

`osos/E-006` · outcome: **dropped** · Diagrams, share cards and a captioned slideshow video with no sound. Images now appear only when they teach; video is a research project of its own.

- **Hypothesis:** Diagrams, share cards and a short video make the platform easier to understand and to share. The hypothesis was not written down at the time.
- **What was tried:** Hand-written SVG diagrams (the six layers, how it works, the decision cycle), share cards in two sizes, and a 60 to 90 second captioned slideshow video in English and Farsi, made "with NO audio track (narration will be added later)" ([prompt 06](https://ososcience.duckdns.org/provenance-files/prompts/06-osos-images-share-cards-video.md), commit [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf)). New grid and pillars images followed (commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e)).
- **Result:** The video was marked outdated when the six layers were replaced (commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e)). The Learn view's images and videos were removed with it (commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88)). The image rule is only partly applied so far ([D-012](decisions.md#d-012)). How readers responded: Not recorded.
- **Outcome:** dropped. Images only when they enhance learning ([D-012](decisions.md#d-012)); narrated video is the target format and is researched in the [video explanations](projects/video-explanations/video-explanations.md) project ([P-005](decisions.md#p-005)).
- **Reason:** The author: "we need videos with sounds, thats a project of itself" ([author, 18:37:46](https://ososcience.duckdns.org/provenance-files/direction.md)) and "imagse of grid doont make sense, image only should say something when enhances learning not just a grid" ([author, 19:11:14](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI planner (claude-opus-5-5) wrote the image rule into the design document.
- **Dates:** started 2026-12-09T13:09:20; dropped 2026-12-09T19:11:14.
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e), [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88).
- **Prompts:** [06](https://ososcience.duckdns.org/provenance-files/prompts/06-osos-images-share-cards-video.md), [11](https://ososcience.duckdns.org/provenance-files/prompts/11-update-explainers-learn-video-to-new-model.md).
- **Related:** [D-012](decisions.md#d-012), [P-005](decisions.md#p-005), [Q-014](decisions.md#q-014), [E-002](#e-002).

(e-005)=
### E-005 · A hand-copied Farsi site

`osos/E-005` · outcome: **dropped** · Farsi was first a second, hand-copied site. It was replaced by proper translation files (gettext with po4a).

- **Hypothesis:** A Farsi copy of the pages, first as a section of the site and then as a separate site built at `/fa`, makes the platform readable in Farsi with language as a setting.
- **What was tried:** Farsi pages in a `fa/` section with a right-to-left style ([prompt 05](https://ososcience.duckdns.org/provenance-files/prompts/05-osos-explainer-levels-and-farsi.md), commit [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf)). After the author said "farsi is not a sobject but a setting" ([author, 13:18:44](https://ososcience.duckdns.org/provenance-files/direction.md)), a separate MyST site, `site-fa`, with a language link in the header ([prompt 09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), commit [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)).
- **Result:** The language link crashed the page ([P-001](decisions.md#p-001)). Language and direction attributes were wrong, and the switch always went to the home page ([D-008](decisions.md#d-008)). The author also found the switch going to a local address. The hand-copied site was removed and replaced by translation files in commit [f566bcd](https://ososcience.duckdns.org/git/osos/osos/commit/f566bcd).
- **Outcome:** dropped. Replaced by gettext PO files with po4a, served at `/en` and `/fa`, with English as the source ([D-008](decisions.md#d-008)).
- **Reason:** The author: "the localization looks badly implemented, use proper localizatoin methods" ([author, 16:37:07](https://ososcience.duckdns.org/provenance-files/direction.md)) and "but like eng to fa goes to localhost dude proper" ([author, 16:45:16](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author asked for proper localization. An AI worker (claude-sonnet-5-5) tested mdpo, po4a and translate-toolkit and chose po4a; why po4a won: Not recorded.
- **Dates:** started 2026-12-09T13:09:07; dropped 2026-12-09T16:37:07; replaced 2026-12-09 (commit at 16:59 UTC).
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5), [f566bcd](https://ososcience.duckdns.org/git/osos/osos/commit/f566bcd) (removed and replaced).
- **Prompts:** [05](https://ososcience.duckdns.org/provenance-files/prompts/05-osos-explainer-levels-and-farsi.md), [09](https://ososcience.duckdns.org/provenance-files/prompts/09-restructure-site-language-as-setting.md), [09-followup-5](https://ososcience.duckdns.org/provenance-files/prompts/09-followup-5.md), [20](https://ososcience.duckdns.org/provenance-files/prompts/20-proper-i18n-for-site-gettext-po.md).
- **Related:** [P-001](decisions.md#p-001), [D-008](decisions.md#d-008), [D-021](decisions.md#d-021), the [translation status](translations.md).

(e-004)=
### E-004 · Explainers with one tab per audience level

`osos/E-004` · outcome: **dropped** · The same explanation in tabs for each audience level. The author found it boring; each page now has one plain version first, with links to go deeper.

- **Hypothesis:** Writing the same explanation at several levels (first: age 10, teenager, adult, expert, then a no-tech-background level) and letting readers switch between tabs makes the idea understandable to everyone.
- **What was tried:** A tab set on the OSOS explainer, in English and Farsi ([prompt 05](https://ososcience.duckdns.org/provenance-files/prompts/05-osos-explainer-levels-and-farsi.md), [05-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/05-followup-1.md), commit [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf)), later moved to the levels × artifacts model ([prompt 15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e)) and to the levels method of [E-011](#e-011).
- **Result:** Readers had to choose a level before getting anything ([P-004](decisions.md#p-004)). The tabs were removed: each explainer became one plain version with "go deeper" links (commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88); the propaganda project's explainer in its own repository, commit [4a4f0ac](https://ososcience.duckdns.org/git/osos/wlf-propaganda/commit/4a4f0ac)).
- **Outcome:** dropped. Levels stay as writing rules ([D-011](decisions.md#d-011)).
- **Reason:** The author: "so for next cycle, i dont think creating those list of simple explainiantion with just a click is good, its boring, bad UX. we need videos with sounds" ([author, 18:37:46](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI planner (claude-opus-5-5) wrote it into the design document ([D-011](decisions.md#d-011)).
- **Dates:** started 2026-12-09T13:09:07; dropped 2026-12-09T18:37:46; removed 2026-12-09 (commit at 19:52 UTC).
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e), [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88) (removed); wlf-propaganda [4a4f0ac](https://ososcience.duckdns.org/git/osos/wlf-propaganda/commit/4a4f0ac).
- **Prompts:** [05](https://ososcience.duckdns.org/provenance-files/prompts/05-osos-explainer-levels-and-farsi.md), [05-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/05-followup-1.md), [15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), [31](https://ososcience.duckdns.org/provenance-files/prompts/31-w5-basics-path-retire-tabs-learn-vision.md).
- **Related:** [P-004](decisions.md#p-004), [D-011](decisions.md#d-011), [D-001](decisions.md#d-001), [D-007](decisions.md#d-007), [E-007](#e-007), [E-011](#e-011).

(e-003)=
### E-003 · Numbered projects

`osos/E-003` · outcome: **dropped** · Projects were called "project #0" and "project #1". Numbers do not scale; projects now have stable names (slugs).

- **Hypothesis:** Numbering projects in order (the platform itself as project #0, the propaganda paper as project #1) is a simple way to name them.
- **What was tried:** The numbering in the first design document and the site ([initial plan](https://ososcience.duckdns.org/provenance-files/initial-plan.md); commits [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)); it came with [D-004](decisions.md#d-004).
- **Result:** Global numbering cannot work at scale, and a tree hides how projects relate ([D-014](decisions.md#d-014)). Projects now have slugs (`osos`, `wlf-propaganda`, `explaining-propaganda`, `collaborative-editor`, `video-explanations`) in the map data (commit [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a)), and record IDs belong to a project (`osos/D-014`). The projects page and the project overviews still show the old numbers at the time of writing; their clean-up is queued.
- **Outcome:** dropped. Replaced by stable slugs ([D-014](decisions.md#d-014)).
- **Reason:** The author: "i dont think numbering projects its a good idea, a better way, imagine when there is a milion idea lol, it needs scale in that sense." ([author, 19:28:26](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The author. The AI planner (claude-opus-5-5) wrote the rule into the design document (commit [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc)).
- **Dates:** started 2026-12-09 (in the first plan, 12:49:59); dropped 2026-12-09T19:28:26.
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5), [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc), [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a).
- **Prompts:** [03](https://ososcience.duckdns.org/provenance-files/prompts/03-fill-osos-project-0-site-pages.md), [30](https://ososcience.duckdns.org/provenance-files/prompts/30-w4-records-with-full-reasoning.md), [32](https://ososcience.duckdns.org/provenance-files/prompts/32-w6-idea-map-and-project-graph.md) ("no global numbering for projects; slugs").
- **Related:** [D-004](decisions.md#d-004), [D-014](decisions.md#d-014), [P-006](decisions.md#p-006), [E-008](#e-008).

(e-002)=
### E-002 · Six layers of an idea, then a levels × artifacts grid

`osos/E-002` · outcome: **dropped** · First every idea had six layers, starting with a one-liner. Then a grid of levels and artifacts. Neither is how readers meet the content now.

- **Hypothesis:** Every project can be published as the same six layers (one-liner, explainer, full paper, method and experiments, data and code, process log), from what the public reads to what researchers work on (the first design document, `osos-project-0.md`). Then: an idea is a grid of two independent axes, level of knowledge and artifact (summary, explainer, image, video, paper, method, data, code, reviews), and a missing cell shows where help is needed ([D-007](decisions.md#d-007)).
- **What was tried:** The six layers in the design document, the diagrams and the explainers (commit [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf)). Then the grid on every project overview and on the projects page ([09-followup-7](https://ososcience.duckdns.org/provenance-files/prompts/09-followup-7.md), commit [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)), and in the explainers and the Learn view ([prompt 15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e)).
- **Result:** The six layers mixed levels of knowledge with types of artifact, so they were not one scale ([D-007](decisions.md#d-007)). The grid in turn was dropped as something readers see: the level tabs went ([E-004](#e-004)), and project overviews list their pages instead of a levels table (commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88); wlf-propaganda commit [4a4f0ac](https://ososcience.duckdns.org/git/osos/wlf-propaganda/commit/4a4f0ac)). The projects page still describes the grid at the time of writing; its clean-up is queued.
- **Outcome:** dropped. The levels survive as writing rules ([E-011](#e-011), [D-011](decisions.md#d-011)).
- **Reason:** On the six layers, the author: "idk startingv iwth each idea 6 level? NO START WITH OPEN SCIENCE AND OPEN SOURCE, TRANSPARNECY, ACCESIBLITY THE IDEAAA NOT DEETAILS OF IMPL" ([author, 13:25:18](https://ososcience.duckdns.org/provenance-files/direction.md)) and "the idea one liner? doesnt makes sense, like different articats and LEVELS OF KNOWLEDGE" ([author, 13:28:44](https://ososcience.duckdns.org/provenance-files/direction.md)). On the grid: "imagse of grid doont make sense, image only should say something when enhances learning not just a grid in the like an idea is a grid image" ([author, 19:11:14](https://ososcience.duckdns.org/provenance-files/direction.md)). A separate decision record retiring the grid: Not recorded.
- **Decided by:** The author chose the grid over the six layers ([D-007](decisions.md#d-007)). The grid's retirement followed [D-011](decisions.md#d-011), written by the AI planner (claude-opus-5-5) from the author's instructions.
- **Dates:** started 2026-12-09 (in the first design document, before 12:49:59); six layers replaced 2026-12-09T13:29:01; grid dropped 2026-12-09 (exact time not recorded).
- **Commits:** [0ef4bcf](https://ososcience.duckdns.org/git/osos/osos/commit/0ef4bcf), [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5), [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e), [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88); wlf-propaganda [4a4f0ac](https://ososcience.duckdns.org/git/osos/wlf-propaganda/commit/4a4f0ac).
- **Prompts:** [06](https://ososcience.duckdns.org/provenance-files/prompts/06-osos-images-share-cards-video.md), [09-followup-5](https://ososcience.duckdns.org/provenance-files/prompts/09-followup-5.md), [09-followup-7](https://ososcience.duckdns.org/provenance-files/prompts/09-followup-7.md), [15](https://ososcience.duckdns.org/provenance-files/prompts/15-update-explainers-and-learn-to-new-model.md), [31](https://ososcience.duckdns.org/provenance-files/prompts/31-w5-basics-path-retire-tabs-learn-vision.md).
- **Related:** [D-007](decisions.md#d-007), [D-001](decisions.md#d-001), [D-011](decisions.md#d-011), [Q-001](decisions.md#q-001), [E-004](#e-004), [E-011](#e-011).

(e-001)=
### E-001 · Fidus Writer as the writing and review editor

`osos/E-001` · outcome: **changed** · Fidus Writer was the first choice for the writing editor. The author was not convinced, so it became one of four editors in a side-by-side comparison. The choice is open.

- **Hypothesis:** Fidus Writer, a self-hosted academic editor with comments, track changes and citations, can be the "GitHub plus Overleaf" place where papers are written and reviewed ([D-010](decisions.md#d-010)).
- **What was tried:** Tool research before the build ("Fidus Writer leads; PubPub ruled out", [initial plan](https://ososcience.duckdns.org/provenance-files/initial-plan.md)). A local install of Fidus Writer 4.1.23 with an author and a reviewer account. Headless browser tests of writing, reviewing and exporting ([prompt 12](https://ososcience.duckdns.org/provenance-files/prompts/12-run-editor-tests-e4-e7-headlessly.md), [prompt 14](https://ososcience.duckdns.org/provenance-files/prompts/14-run-fidus-editor-tests-headlessly.md)); their results: Not recorded; those test steps are "Paused" on the status board. Then research on visual editors over Git and Markdown with Fidus Writer on equal terms ([prompt 17](https://ososcience.duckdns.org/provenance-files/prompts/17-research-visual-editors-over-git-markdown.md), [17-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/17-followup-1.md)), and a hands-on comparison of four editors with the same sample chapter: Fidus Writer, Nextcloud Collectives, Docmost and Overleaf Community Edition ([prompt 18](https://ososcience.duckdns.org/provenance-files/prompts/18-install-editor-bake-off-side-by-side.md), with a fairer checklist after an Opus review, [18-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/18-followup-1.md)).
- **Result:** Only Fidus Writer combines comments, a track-changes feature and citations. But its test instance was overloaded, and the reviewer test was not completed. Docmost and Nextcloud are the easiest to use but have no suggestions and no citations. Overleaf CE has no comments and no track changes in the free edition ([E-010](#e-010)). Not tested anywhere: two people typing at once, a Word round trip with tracked changes, restoring a version, Zotero, a real journal export. Source: the [editor research page](projects/collaborative-editor/collaborative-editor.md), commit [f5329fd](https://ososcience.duckdns.org/git/osos/osos/commit/f5329fd).
- **Outcome:** changed. From "the candidate" to one of four in an open comparison ([Q-002](decisions.md#q-002)).
- **Reason:** The author: "idk i dont like fidus writer it doesnt feels like what i want" ([author, 14:34:12](https://ososcience.duckdns.org/provenance-files/direction.md)) and then "maybe fidus is ok tho idk, be unbiased" ([author, 14:37:32](https://ososcience.duckdns.org/provenance-files/direction.md)).
- **Decided by:** The AI coordinator (claude-opus-5-5) chose Fidus Writer as the first candidate after research. The author reopened the choice. The final pick is the author's and is still open.
- **Dates:** started 2026-12-09 (in the first plan, 12:49:59); changed 2026-12-09T14:37:32.
- **Commits:** [f5329fd](https://ososcience.duckdns.org/git/osos/osos/commit/f5329fd) (comparison published). The test installations are local and not in Git.
- **Prompts:** [12](https://ososcience.duckdns.org/provenance-files/prompts/12-run-editor-tests-e4-e7-headlessly.md), [14](https://ososcience.duckdns.org/provenance-files/prompts/14-run-fidus-editor-tests-headlessly.md), [17](https://ososcience.duckdns.org/provenance-files/prompts/17-research-visual-editors-over-git-markdown.md), [17-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/17-followup-1.md), [18](https://ososcience.duckdns.org/provenance-files/prompts/18-install-editor-bake-off-side-by-side.md), [18-followup-1](https://ososcience.duckdns.org/provenance-files/prompts/18-followup-1.md).
- **Related:** [D-010](decisions.md#d-010), [Q-002](decisions.md#q-002), [D-002](decisions.md#d-002), the [collaborative editor project](projects/collaborative-editor/collaborative-editor.md), [E-010](#e-010).

Next: read the reasoning behind each decision on [Ideas & decisions](decisions.md), or see how the explorations connect in the [map](https://ososcience.duckdns.org/explore/#/map).

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from the Git history, the prompts and the author's instructions · from [prompt 43](https://ososcience.duckdns.org/provenance-files/prompts/43-explorations-log-records.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/explorations.md) · [AI provenance](provenance.md)*
