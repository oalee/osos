---
timestamp: 2026-12-09T19:58:09
kind: task
description: W6: idea map and project graph
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

W6 for OSOS. Repo <repo>. READ docs/DESIGN.md first — binding (sections 3, 4, 5, 6, 7, 9). ENGLISH ONLY (do not touch locales/). Build ./build-sites.sh; publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; never weaken). Don't touch provenance/, dashboard/, bakeoff/, share/, .bake-secrets/, docs/DESIGN.md. New pages: options.provenance frontmatter (made_by "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5", prompt provenance/prompts/PENDING.md, human_reviewed: false). Docker via `sg docker -c`; avoid `docker rm`/`--rm` if the classifier blocks them.

GOAL: ideas, problems, questions, decisions and projects form a visible, clickable graph; the landing page shows how the projects connect. Must scale (no global numbering for projects; slugs).

1. site/map/graph.yml (source of truth for links):
   - projects (slug, title, status, repo or null, one-line goal, topics): osos (active, osos/osos), wlf-propaganda (active, osos/wlf-propaganda), explaining-propaganda (idea, repo null), collaborative-editor (active research, repo null), video-explanations (proposal, repo null). Repos for the last three are created in a later step — say "repository not created yet".
   - project links: wlf-propaganda depends-on explaining-propaganda; osos depends-on collaborative-editor; collaborative-editor supports wlf-propaganda and osos; video-explanations supports osos, wlf-propaganda, explaining-propaganda.
   - record nodes: every Q/P/I/D heading in site/decisions.md (id, kind, scope = project slug, audience general|technical as in decisions.md sections), with record-to-record and record-to-project links taken ONLY from what decisions.md states (answers, supersedes/revisits, addresses, depends-on). Include: I-007/I-008/I-009 address Q-012; I-008 depends-on I-007; I-009 depends-on I-003; I-010 answered by D-013; P-005 addressed by video-explanations; P-004 answered/resolved by D-011; P-006 by D-015; Q-001 answered by D-001; Q-002 relates to collaborative-editor.
   - link types only: depends-on, supports, part-of, addresses, answers, supersedes, relates-to.
2. tools/idea_map.py (stdlib + PyYAML if present, else a tiny parser): --check validates (every decisions.md record has a node and vice versa; legal link types; no dangling ids; no part-of unless declared nested) → exit 1 on error. Generates:
   - Graphviz SVGs (dot, via docker image with graphviz if not on host — e.g. build a tiny image or reuse the i18n image adding graphviz; Inter/Vazirmatn fonts from assets): (a) projects graph (5 nodes, typed edge labels), (b) idea map views: "All general records" plus one per kind (questions, problems, ideas, decisions) and one per project; each ≤30 nodes (if over, show the most-linked 30 and say so). Every node is an <a> link to its record anchor or project page; status by colour AND a text label; kind by shape; legend. Technical records only in the osos project view.
   - site/idea-map.md: short intro (what the map is, how to read it, that sign-up is closed and how ideas reach the author: osos/Q-013), view switcher links (plain links, no JS), the SVG inside a horizontally scrollable frame with "View full size" link, and BELOW it a text list with the same links grouped by kind (the map is never the only route).
   - graph.json copied for the MCP (to <dist>/mcp-src/, like decisions.md).
   Wire into build-sites.sh (check + generate before the mystmd builds; SVGs into a static path served by the site).
3. Landing page (site/index.md): after the opening and the basics row, a small section "How the projects connect" with the projects SVG (clickable) and one sentence of caption saying what it shows, linking to Projects. Respect DESIGN rule 4 (the image shows relations, has a caption and alt text).
4. Navigation: add "Idea map" to the header nav and sidebar (after Ideas & decisions). Keep click-test targets ≤2.
5. MCP (mcp/server.py + test_server.py): add tools idea_map(view) and related(id) (reads graph.json; returns typed neighbours with URLs; readOnlyHint true). Rebuild via deploy/run-mcp.sh; run tests inside the image.
6. site/decisions.md: add "Implemented by" commit link for D-013 (partly: idea map) at the end.
ACCEPTANCE (public URL; paste): python3 tools/idea_map.py --check → 0, and with a deliberately broken link → 1 (then revert); curl 200 /en/idea-map/ and every view page; grep -c '<a' in the projects SVG ≥5; each view SVG node count ≤30; no technical record in the general views (script check); python3 tools/click-test.py https://ososcience.duckdns.org/en/ --targets wlf-paper,decisions,idea-map,what-is-science --broken → 0 broken, all ≤2; MCP related("wlf-propaganda") includes explaining-propaganda; Playwright screenshots (1280 and 375 px) of /en/ (projects graph visible) and /en/idea-map/ — view them, judge legibility honestly against DESIGN section 9 (labels readable on phone? horizontal scroll only inside the frame?). Then publish. Report files changed, acceptance output, and honest UX issues.
