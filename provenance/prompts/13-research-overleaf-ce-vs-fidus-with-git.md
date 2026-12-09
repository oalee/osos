---
timestamp: 2026-12-09T14:22:18
kind: task
description: Research Overleaf CE vs Fidus with Git
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Research question (web research, no installs): For a small academic team (an author and their supervisor, later more co-authors and reviewers), what is the best SELF-HOSTED, Overleaf-like writing environment where writing and collaboration are easy, but everything is version-controlled in Git underneath (every change ends up as commits in a self-hosted Forgejo/Gitea repo, readable by the public)? Reviewers must not need a GitHub account. The paper targets journals (LaTeX at submission). It is currently a LaTeX thesis being turned into a paper, also converted to MyST Markdown for a public site.

Check current facts (as of late 2026; cite URLs; say "unverified" where unsure) for:
1. Overleaf Community Edition (self-hosted, overleaf/overleaf, Docker "sharelatex" image / Overleaf Toolkit): real-time co-editing; are comments and track changes available in CE now (they were Server Pro only historically — check the latest CE release notes)? Git integration (git-bridge is Server Pro only?) — what alternatives exist to sync a CE project to Git (project ZIP download endpoint, overleaf-sync tools, community git bridge forks)? Login options (local accounts; LDAP/SAML/OIDC CE vs Pro)? Resource needs (RAM, image size, TeX Live full vs basic).
2. Fidus Writer 4.1 (self-hosted, already installed): Git export plugin (fiduswriter-gitrepo-export) — does it support Gitea/Forgejo or only GitHub/GitLab? Can export be automated (API, management command) so every save/snapshot becomes a commit? Real-time editing, comments, suggestions — known limits.
3. Other candidates worth naming briefly: CryptPad (code/LaTeX?), HedgeDoc/CodiMD with git, Etherpad, Typst-based self-hosted editors, Curvenote/MyST collaborative editing, "Overleaf + GitHub sync" patterns, JupyterLab RTC with jupyterlab-git, Stencila, Manuscripts.io, Authorea. Only include those that are actually self-hostable and maintained.
4. Recommendation for THIS case with a concrete sync design: which editor, how edits become Git commits automatically (frequency, commit authorship mapping to pseudonymous accounts, how comments/reviews are preserved or exported), how the public site (MyST) is built from the repo, and what the author sees (Overleaf-like UX). Include risks.

REPORT BACK: a compact comparison table (editor | real-time | comments | track changes | git sync | login without GitHub | LaTeX/journal fit | self-host effort), the recommendation with the sync design in ≤12 bullets, and sources. Do not write any files.
