---
timestamp: 2026-12-09T21:18:07
kind: task
description: W8: Explorer for knowledge graph
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

W8 for OSOS: update OSOS Explorer (explorer/, Vite + Preact + TS + sigma 3 + graphology) for the new knowledge graph. Repo <repo>. READ docs/DESIGN.md sections 1a, 3 (projects found, not listed), 5, 5a (high level first, bugs, retired/versions, timeline, three audiences), 6a, 9 — binding. ENGLISH ONLY. Build ./build-sites.sh; publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, docs/DESIGN.md, locales/, site/map/graph.yml, site/decisions.md. Docker via sg docker -c. Playwright: mcr.microsoft.com/playwright:v1.49.0-noble, --network host, chromium args ['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'].

URGENT: the live Explorer now throws "Cannot read properties of undefined (reading '0')" (twice) with the new data. Fix first.

DATA (from /api/graph.json, records.json, projects.json, versions/index.json — inspect them live at https://ososcience.duckdns.org/api/...):
- node kinds: project, proposal, topic, bug, claim, case-study, work, question, problem, idea, decision. Ids: topic/<id>, work/<key>, proposal/<slug>, bug/<id>, claim/<id>, case/<id>, records osos/D-013, projects bare slug.
- link types: depends-on, part-of, answers, supersedes, relates-to, supports, addresses, broader (topic→broader topic), about (→topic), cites (→work), affects (bug→topic/claim), contradicts, case-of (case→topic), implements (technical→idea/decision/proposal).
- node fields: id, type, kind, scope, audience (general|feature|technical), status, level (1 discipline, 2 field/main topic/project, 3 concept/record/bug/claim/case/proposal, 4 works/technical), title, summary, url; extras: topics: definition, source_url, broader; works: key, authors, year, doi, source_url; proposals: cost, part_of, page_url; bugs/claims/cases: note, source_url, sources.
- versions: /api/versions/index.json {max_versions, current, versions[{sha,date,subject,nodes,links,graph,compared_with,added[],removed[],links_added,links_removed}]} and /api/versions/<sha>/graph.json.

BUILD
1. MAP — high level first, semantic zoom:
   - Opens on level 1–2 only (disciplines, main topics, projects), laid out as a clean hierarchy/cluster (topics placed by their `broader` tree; e.g. radial or clustered by level-1 discipline). Beautiful and calm: few, large, labelled nodes.
   - Click a node → expands its children (nodes linked to it at the next level: narrower topics via broader, items `about` it, bugs that affect it, case studies case-of it, proposals/projects about it) with a smooth transition; click again or breadcrumb to collapse. Zooming in reveals level 3 labels; level 4 (works, technical) appears only when its parent is expanded and the toggles allow.
   - Side panel by kind: topic (definition + source link + "Projects & proposals in this topic" list + subtopics); bug (statement, evidence sources, affects, addressed by); claim (statement, source, supports/contradicts); case study; work (authors, year, DOI link, cited by); proposal (summary, cost, part of, open page); project (goal, status, related, open page); records (as before). Every related item in the panel is clickable (focus + expand).
   - Defaults: audience technical hidden (toggle "Show technical"), features visible (filter must be audience !== "technical"). Toggles and expansion state in the URL and localStorage.
   - Legend for kinds (shape/colour + text), link types shown on hover.
2. TIMELINE / VERSIONS (feature I-014): a Version selector + a slider with ▶ play over /api/versions (oldest→newest); selecting a version loads that graph; during play/step, nodes added since the previous version pulse/highlight, removed ones fade out; a caption shows the commit date + subject + "+N / −M" with a link to the commit on https://ososcience.duckdns.org/git/osos/osos/commit/<sha>. "Current" returns to /api/graph.json.
3. PROJECTS → "Find projects & proposals" (DESIGN: found, not listed): replace the card grid with: search box (title, goal, topic, summary), facets (kind: project/proposal; status; topic — from the topic tree; needs help / funding fields if present else hidden), results as compact rows (title, kind, status, topics as chips, one-line summary, links: open page, show in map), ranked by relevance; and a "Browse by topic" tree (level 1–2 topics with counts) on the side. Must stay usable with thousands of items (virtualized or paginated list).
4. Status view: keep.
5. Search (global, "/"): over all node titles, summaries, definitions, ids; results grouped by kind; Enter focuses in the map.
ACCEPTANCE (public URL; paste): build passes; Playwright 1280 and 375: /explore/#/map initial view shows ≤ 50 nodes and all are level ≤2 (use window.__osos() or expose a diagnostic); click topic "democracy" (search it) → expands; panel shows the bug "People can be manipulated" in its list; click the bug → panel lists addressed-by items incl. digital democracy and deliberative polling; toggle Show technical increases node count; version slider: select oldest version → node count matches versions/index.json entry; play to newest without errors; Find projects: search "propaganda" → returns the WLF project and the explaining-propaganda project and the labelling proposal; pageerror list EMPTY. VIEW screenshots (map initial, democracy expanded, bug panel, timeline mid-play, find projects) and critique honestly against DESIGN section 9; iterate until it looks good. Then publish. Report files changed, acceptance output, screenshot paths, honest weaknesses.
