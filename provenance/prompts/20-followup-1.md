---
timestamp: 2026-12-09T16:40:41
kind: follow-up
description: Public hosting URLs and learn/ in build
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Coordinator update: the site will go public at https://ososcience.duckdns.org/ (Caddy reverse proxy → the existing osos-site container on <local service>, which serves site/_build/html). Please also:
1. In build-sites.sh, copy <repo>/learn/ into site/_build/html/learn/ after the builds, so the Learn view is served by the same static server at /learn/. Make all Learn links relative (its "For researchers" link currently hard-codes <local service>/osos-overview/ → use /en/osos-overview/; share links use location.href, fine).
2. Public Git record will live at https://ososcience.duckdns.org/git/ (Forgejo under a subpath). Replace every <local service> link in site sources, generated pages (translations/provenance), and footers with a single configurable base, default https://ososcience.duckdns.org/git (e.g. a variable at the top of build-sites.sh / the stats script, applied via the post-build HTML step or substituted at generation time). After your work, grep sources and built HTML for "127.0.0.1" and report the count (target 0 in public HTML).
3. The local editor link "<local service> (local test editor)" should become plain text "the shared editor (not yet public)" with no link.
Everything else in your task stands.
