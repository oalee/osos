---
timestamp: 2026-12-09T22:43:31
kind: task
description: MediaWiki trial for wiki layer
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Trial: MediaWiki as the OSOS wiki layer (local only). Repo <repo>. READ docs/platform-options.md, docs/UX.md (sections on item pages and the reader setting, personas P-1 grandma, P-3 social scientist), docs/DESIGN.md (decision pending trial: public browser editing). Docker via `sg docker -c`; bind ONLY to 127.0.0.1 (port 8101); container names osos-trial-mw-*; use named volumes; avoid `docker rm` if the classifier blocks it. Put all trial files in <repo>/trial/mediawiki/ (add `trial/` to .gitignore if it will contain secrets; keep secrets out of any committed file). Do NOT publish anything, do NOT edit Caddy, do NOT touch site/, provenance/, dashboard/. Generated admin password: store in <repo>/test-accounts.txt (append, chmod 600), never print it.

GOAL: answer with evidence whether MediaWiki fits the wiki layer for public browser editing, and what it costs to run.
1. Install the official mediawiki image (current LTS; check https://www.mediawiki.org/wiki/Version_lifecycle) + MariaDB, with extensions that ship with the tarball where possible: VisualEditor (browser editing for non-technical people), Translate + UniversalLanguageSelector (Farsi as a setting, RTL), ConfirmEdit, AbuseFilter, Echo/Thanks, Cite, Math, Scribunto only if needed. Record exact versions and disk/RAM usage.
2. Content: import 5 of the OSOS wiki pages (site/wiki/wiki-propaganda.md, wiki-democracy.md, wiki-science.md, wiki-digital-democracy.md, wiki-critical-thinking.md) converted to wikitext (pandoc in docker), keeping the CC BY-SA attribution. Create a Farsi translation unit for one page via Translate (AI-draft text ok, marked).
3. Tasks, with screenshots (Playwright mcr.microsoft.com/playwright:v1.49.0-noble, --network host) at 1280 and 375 px: (a) a non-technical person edits a paragraph with VisualEditor and saves with a summary; (b) view history, diff two revisions, revert; (c) talk page comment; (d) Farsi page renders RTL; (e) anonymous edit blocked or moderated per config; (f) mobile reading (MobileFrontend/Minerva if bundled — note if not).
4. Git mirror prototype: a small script (tools/mw_git_mirror.py, stdlib, in trial/) that exports page revisions via the MediaWiki API into a Git repo (one file per page, one commit per revision with author pseudonym, timestamp, edit summary). Show it working on the 5 pages with 3+ revisions.
5. Fit checks against OSOS needs: reader setting (length/difficulty on the same article — can it be done with templates/sections + a small gadget? prototype if quick), item pages linked to the Explorer (a template linking https://ososcience.duckdns.org/explore/#/map?focus=<id>), provenance labels for AI text (template), structured data (how graph/records stay in Git and are shown: e.g. via API calls or templates), scale (100k pages: cite MediaWiki capacity sources), maintenance (updates, backups, spam).
6. Write trial/mediawiki/REPORT.md: what worked, what didn't, screenshots list, resource use, maintenance burden, risks (spam, vandalism, PHP updates), and a recommendation for the author (adopt / adopt for wiki only / don't), plus the migration steps if adopted. Report back a short summary with the screenshot paths.
