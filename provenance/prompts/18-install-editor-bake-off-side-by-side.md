---
timestamp: 2026-12-09T16:34:14
kind: task
description: Install editor bake-off side by side
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Set up a hands-on EDITOR BAKE-OFF on this machine so the author can try several collaborative writing tools side by side with the same piece of their real paper and feel the differences. Official releases/images only. No Git syncing, no tokens, no timers, nothing auto-running beyond the containers themselves (`--restart unless-stopped` is fine).

Rules: ALL docker via `sg docker -c "..."`. Bind ports to 127.0.0.1 only. New container/volume/network names prefixed `osos-bake-`. Never stop/remove/modify existing containers (osos-site, osos-forge, aiostreams, Fidus Writer, others). Machine has ~49 GB disk free: keep total new images under ~15 GB (use Overleaf's smaller TeX Live scheme). Generate random passwords with python secrets; append new accounts to <repo>/test-accounts.txt (keep chmod 600); never print passwords. Work dir: <repo>/bakeoff/ (create; compose files and notes there). Read third-party install docs before running anything.

SAMPLE CONTENT: from <repo>-projects/wlf-propaganda/ take Chapter 1 (paper/wlf-paper-1-introduction.md, MyST) and the LaTeX latex/sections/01_intro.tex with latex/ref.bib. Make a short sample (~1-2 pages: title, two headings, a few paragraphs including at least one citation, one equation (add `$$ E = \sum_i w_i x_i $$` labelled as a test equation if none exists), one footnote, and one figure from paper/figures/ that is a chart). Save as bakeoff/sample.md, bakeoff/sample.tex (+ref.bib, figure), and bakeoff/sample.docx (convert with pandoc via Docker, e.g. pandoc/core image).

EDITORS (each on its own port; create two accounts: author@osos.local and supervisor@osos.local, or the tool's equivalent):
1. Fidus Writer — already running at http://127.0.0.1:8000 (accounts "author" and "reviewer" exist in test-accounts.txt). Only import the sample (DOCX import if offered, otherwise paste) as a document "Bake-off sample" owned by author, shared with reviewer. Do not change its config.
2. Nextcloud with the Collectives app (official `nextcloud` image + a DB per Nextcloud docs; port 127.0.0.1:8096). Install/enable Collectives and Text via occ. Create a collective "Bake-off", put the sample as a page (upload sample.md), share with supervisor.
3. Docmost (official AGPL community edition, its documented docker compose; port 127.0.0.1:8097). Create a workspace and import sample.md (Markdown import) as a page; invite/create the supervisor account if possible.
4. Overleaf Community Edition via the official Overleaf Toolkit (https://github.com/overleaf/toolkit), port 127.0.0.1:8098. Create the admin/author and supervisor accounts per docs; create a project from a zip of sample.tex + ref.bib + figure; check it compiles.
If an editor cannot be installed within reasonable effort, skip it and say why.

VERIFY each with a headless browser (Playwright: `sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v /tmp/claude-1000/s/999184848974/scratchpad/bake:/w -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1; cp /w/t.js . && node t.js'"`, credentials via -e env vars from the outer shell): log in as author, open the sample, screenshot (1280x800) to bakeoff/shots/<editor>.png; view each screenshot yourself and check math, citation, figure render. Note for each: does it show the equation, the citation, the figure, the footnote correctly? Try adding a comment as the second account where feasible.

WRITE bakeoff/README.md and a local page <repo>/bakeoff/index.html (simple, readable, no external requests): for each editor: URL, which account to use ("see test-accounts.txt"), what to try (5 bullet checklist: type together in two browser windows, comment, suggest an edit, insert an equation, add a citation), an honest features row (real-time, comments, suggestions, citations, math, journal export, Git path), how the sample rendered (with the screenshot), and known limits. Serve it: `cd <repo>/bakeoff && nohup python3 -m http.server 8099 --bind 127.0.0.1 >/tmp/claude-1000/s/999184848974/scratchpad/bake.log 2>&1 &`.

Do not touch site/, site-fa/, learn/, dashboard/, provenance/ or any git repo.
REPORT BACK concisely: per editor: installed? URL, sample rendering (math/citation/figure/footnote), comment test, disk used, problems; and the bake-off page URL.
