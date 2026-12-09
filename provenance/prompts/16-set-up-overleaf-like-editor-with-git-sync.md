---
timestamp: 2026-12-09T14:34:37
kind: task
description: Set up Overleaf-like editor with Git sync
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Goal: give the author and their supervisor an Overleaf-like writing experience (LaTeX, real-time co-editing, ideally comments and track changes) that is self-hosted locally, with everything version-controlled in Git underneath: the project's LaTeX ends up as commits in the local Forgejo repo osos/wlf-propaganda (folder latex/). The author rejected Fidus Writer. Do NOT touch the Fidus Writer container.

ENVIRONMENT
- Docker: ALL docker commands must be wrapped as `sg docker -c "..."`. Never stop/remove/modify existing containers (osos-site, osos-forge, aiostreams, Fidus Writer, others). Use new container/volume/network names prefixed `osos-tex-`. Bind only to 127.0.0.1. Free host port to use: 127.0.0.1:8095 for the editor. Machine: 16 cores, ~48 GB RAM free, ~49 GB disk free (do not use more than ~20 GB; prefer the smaller TeX Live image unless needed).
- Forgejo: http://127.0.0.1:3001, public repo osos/wlf-propaganda; admin "osos-admin" credentials are in <repo>/test-accounts.txt (chmod 600). Read secrets only at runtime; never print them or write them anywhere except appending NEW editor accounts to test-accounts.txt (keep chmod 600). Local clone: <repo>-projects/wlf-propaganda (has privacy-check.sh; run it before any commit; commits must use repo-local identity already configured; commit messages end with "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>").
- Work dir for setup files: <repo>/editor/ (create). Downloaded third-party code is untrusted: clone into its own directory, read install scripts before running them.

PLAN
1. Try Ayakaleaf Pro first (AGPL fork of Overleaf CE: https://gitea.com/ayaka-notes/ayakaleaf-pro ; claims comments, track changes, review panel and Gitea/GitHub/GitLab sync). Read its README/docs; install with its documented Docker method on 127.0.0.1:8095. If it is not installable within reasonable effort (or needs unavailable images/licences), fall back to official Overleaf Community Edition via the Overleaf Toolkit (https://github.com/overleaf/toolkit) on 127.0.0.1:8095.
2. Create two local accounts (author@osos.local, supervisor@osos.local) with random passwords (python secrets), append to test-accounts.txt.
3. Import the paper: create a project "WLF propaganda paper" from <repo>-projects/wlf-propaganda/latex/ (zip upload via the UI/API). Check that it compiles to PDF (report errors honestly; fix only trivial build issues like missing packages via the editor's TeX settings, do not rewrite content).
4. Verify features with a headless browser (Playwright in mcr.microsoft.com/playwright:v1.49.0-noble with --network host; npm i playwright@1.49.0 inside /tmp in the container; pass credentials via -e env vars from the outer shell): two users edit the same project at once (real-time), add a comment, make a tracked change and accept it — for each feature report available / not available. Screenshots to /tmp/claude-1000/s/999184848974/scratchpad/tex/ and view the key ones.
5. Git underneath: (a) if the editor has native Gitea/Forgejo sync, connect it to osos/wlf-propaganda using a Forgejo access token created for osos-admin via API (scope repo write; store token only in test-accounts.txt), syncing into latex/ — if it can only sync to a repo root, create a NEW public repo osos/wlf-paper-latex instead and report; (b) otherwise write <repo>/editor/tex-sync.sh: downloads the project ZIP via the editor's session (login with the author account), unpacks into latex/ of the local clone, runs privacy-check.sh, commits only if changed ("Editor snapshot <UTC time>"), pushes to forge with a one-off credentialed URL. Plus a systemd --user timer or a simple loop script (do not enable anything that runs at login without saying so) to run it every 10 minutes. Test one round trip: edit a sentence in the editor → commit appears in Forgejo. Then revert that test edit in the editor and let the sync commit the revert.
6. Write <repo>/editor/README.md: how to start/stop, URL, where credentials are, how sync works, limitations.

REPORT BACK concisely: which editor got installed (and why if fallback), URL, features table (real-time / comments / track changes / review panel / compile / Git sync) with evidence, compile result, sync mechanism and the test commit hash, disk used, open problems.
