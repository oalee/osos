---
timestamp: 2026-12-09T23:01:14
kind: task
description: Pol.is local trial + connector
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Trial: self-hosted Pol.is and an OSOS connector (local only). Repo <repo>. READ docs/DESIGN.md (1a deliberation layer, 2 principle "reuse first, then fork and extend", 4, 4a explorations, 5a) and docs/UX.md (deliberation stories, journey J4 citizen; search "Pol.is", "deliberation", "US-6"). Work in <repo>/trial/polis/ (add it to .gitignore exceptions like trial/reader if it has no secrets; keep secrets in a git-ignored .env). Docker via `sg docker -c`; bind ONLY to 127.0.0.1 (ports 8103–8106); container names osos-trial-polis-*; avoid `docker rm` if blocked. Do NOT publish, do NOT touch Caddy, site/, explorer/, provenance/, dashboard/. Account passwords → append to <repo>/test-accounts.txt (chmod 600), never print.

1. Install the official open-source Pol.is (https://github.com/compdemocracy/polis — read its README/docs for the current self-hosting method, e.g. docker compose; record the commit/version and licence AGPL-3.0). Note disk/RAM.
2. Create one conversation for an OSOS item: the bug "People can be manipulated: propaganda works" (or question osos/Q-012 "How is OSOS governed democratically?") with 6–10 seed statements drawn from the graph (claims and ideas addressing it — read site/map/graph.yml), and cast votes from 15+ simulated participants (via API or Playwright) so that opinion groups and consensus statements appear. Label clearly as simulated test data.
3. Connector prototype (trial/polis/connector/): (a) embed: how an OSOS item page links/embeds its Pol.is conversation (embed script or link with conversation id; mapping item id ↔ conversation id stored in Git, e.g. a `discussion:` field in graph.yml — propose, don't edit graph.yml); (b) export: a script that pulls the conversation's report/export (comments, votes summary, groups, consensus/divisive statements) via Pol.is export or API and writes a versioned JSON + a short Markdown summary into Git (so deliberation results join the record and can become claims/records); (c) show: a small mock of how results appear on the item page ("Where people agree", "Where they differ", participants count, date, link) — HTML file is fine.
4. Screenshots (Playwright mcr.microsoft.com/playwright:v1.49.0-noble, --network host) at 1280/375: participant voting view, report view with groups, the item-page mock.
5. Assess: safety/privacy for participants (anonymous participation, what Pol.is stores, IP handling, pseudonymity — critical for Iran-related topics), moderation, Farsi/RTL support, maintenance, alternatives briefly (e.g. Decidim, Consul, Loomio, Talk to the City — reuse first) with sources.
6. Write trial/polis/REPORT.md with results, data flow, risks, recommendation, and what going public would require (public write path: needs the author's approval). Report a short summary with screenshot paths.
