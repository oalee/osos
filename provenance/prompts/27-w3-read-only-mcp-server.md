---
timestamp: 2026-12-09T17:26:43
kind: task
description: W3: read-only MCP server
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

W3 of a plan designed by a senior (Opus) planner; W1 and W2 are live. Execute exactly; report failures first; paste acceptance output.

PROJECT: OSOS. Repo <repo>. Static site built into site/_build/html (served at https://ososcience.duckdns.org: /en, /fa, /learn, /git read-only Forgejo). Build artifacts you consume: /en/*.json and /fa/*.json (mystmd page JSON), /en/myst.search.json (if present; check), /versions.json, /nav.json, /llms.txt, site/decisions.md, site/levels.yml, page frontmatter options.provenance. Publish ONLY via ./publish.sh "msg\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (privacy gate; fix content on hits, never weaken it). Docker via `sg docker -c "..."`. Note: `docker run --rm` and `docker rm` may be blocked by the safety classifier — use named containers and `docker stop`/restart patterns; don't fight the classifier. Do not touch provenance/, dashboard/, bakeoff/, share/, site/vision.md, site/roadmap.new.md, site/projects/wlf-propaganda/. Do NOT edit /etc/caddy or run sudo.

GOAL: people's AI assistants can connect and navigate/find things in OSOS. Read-only, public, safe.

1. mcp/ : server.py, requirements.txt (pin mcp==2.3.0 — verify on PyPI with pip index/pip download inside the container; if 2.3.0 API differs from `from mcp.server import MCPServer`, use the actual current API of the pinned version and report it), Dockerfile (python:3.12-slim, non-root user), test_server.py.
 - Streamable HTTP transport, single endpoint /mcp, stateless, JSON responses (spec 2025-11-25). GET may 405.
 - Validate Origin header: absent → allow (non-browser clients); allowed origins https://ososcience.duckdns.org and http://127.0.0.1/localhost any port; others → 403.
 - Tools (all annotations readOnlyHint true, openWorldHint false), with clear descriptions written for an AI: search(query, lang="en", limit=10); get_page(slug, lang="en", level=None) — when level is given (easy|standard|informed|expert, or aliases from levels.yml), return only that tab of an explainer; list_projects(); list_records(project=None, type=None, status=None) and get_record(id) from decisions.md (Q/D/P/I with fields + URL anchor); get_history(slug) from versions.json; get_provenance(slug) (frontmatter provenance + footer + prompt URL); list_levels() from levels.yml; get_navigation(slug) from nav.json (breadcrumb, tabs, related records). 9 tools. Every result includes absolute public URLs so the assistant can cite/link.
 - Resources: osos://levels, osos://records, osos://page/{lang}/{slug}. Server instructions string: what OSOS is, that content is in testing, AI-drafted unless marked reviewed, cite URLs.
 - Reads the built folder mounted read-only (/data); reload index when files change (mtime check per request is fine). No network, no Forgejo token.
 - Safety: per-IP rate limit 60/min (trust X-Forwarded-For only from 127.0.0.1) → 429; request body ≤64 KB; response ≤200 KB (truncate with note); 10 s timeout.
2. deploy/run-mcp.sh: build image osos-mcp; run container osos-mcp, -p <local service>:8000, --read-only, --cap-drop ALL, --security-opt no-new-privileges, --user non-root, -v <repo>/site/_build/html:/data:ro, --restart unless-stopped. (If the container exists, stop + recreate by `docker rename` old then start new — avoid rm if blocked.)
3. deploy/add-mcp-route.sh (WRITE ONLY, do not run): backup Caddyfile, insert `handle /mcp* { reverse_proxy <local service> }` inside the ososcience.duckdns.org block BEFORE the catch-all handle, `caddy validate`, `systemctl reload caddy`; idempotent; restore backup on validation failure. Read /etc/caddy/Caddyfile (read-only) to make the insertion correct.
4. build-sites.sh: after build, restart osos-mcp if it exists (one line, tolerant of absence).
5. site/how-it-works.md: short section "Connect your AI assistant" (endpoint https://ososcience.duckdns.org/mcp, what it can do, read-only, example config snippet for clients that accept a remote Streamable HTTP MCP URL, plus llms.txt link). Note "available once switched on" if /mcp is not yet routed. Translate the new heading into Farsi in the PO with the AI-draft comment.
ACCEPTANCE (local <local service>/mcp; paste output). H='-H Content-Type:application/json -H Accept:application/json,text/event-stream -H MCP-Protocol-Version:2025-11-25':
- initialize returns serverInfo + instructions.
- tools/list → 9 tools, each readOnlyHint true.
- tools/call search {"query":"translation"} → ≥1 result with URL; search in fa works.
- get_page osos-explainer level=easy → only the easy tab (show length vs full).
- get_record D-001; list_records type=decision → 10; get_history roadmap → ≥2 versions; get_navigation wlf-paper → breadcrumb.
- Origin https://evil.example → 403. 70-request burst → some 429.
- python test_server.py passes (run inside the container image).
- docker inspect shows ReadonlyRootfs true, CapDrop ALL, non-root user.
Then ./publish.sh. Report files changed, acceptance output, the exact sudo command for the author to run, and anything not done.
