---
timestamp: 2026-12-09T14:36:27
kind: task
description: Research visual editors over Git/Markdown
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Web research only (no installs, no files written). Find the best SELF-HOSTABLE, open-source "visual door" editor for academic co-writing where the canonical source is Markdown (ideally MyST Markdown) stored in Git.

Users: social scientists and supervisors who want a Google-Docs/Notion-like feel (no markup visible), plus computer scientists who also want to edit the source. Must-haves, in order: (1) feels like a modern word processor, real-time co-editing; (2) comments and ideally suggestions/track changes; (3) content can be exported or synced as Markdown into a Git repo automatically (API, webhook, CLI, or native Git) — official features preferred over scraping; (4) math (LaTeX/KaTeX) and ideally citations or at least footnotes/references; (5) local accounts or OIDC (no GitHub requirement); (6) actively maintained in 2026, official Docker images.

Evaluate (verify current facts, cite URLs, mark unverified): Docmost, Outline, AFFiNE, AppFlowy, BlockNote/Tiptap-based apps (e.g. HedgeDoc 2, any Tiptap collaboration demo apps that are self-hostable), HedgeDoc 1/2, Etherpad (with markdown plugins), CryptPad, Nextcloud Text/Collectives, Curvenote (is any part self-hostable?), Stencila (current state), JupyterLab with jupyterlab-myst + real-time collaboration + jupyterlab-git, Quarto visual editor (RStudio/Positron — desktop/server?), Zettlr, Obsidian (not open source—note only), Decap CMS (git-backed visual Markdown editor, editorial workflow), TinaCMS (git-backed), Keystatic, Manuscripts.io. Add any other strong candidate you find.

For each: real-time | comments | suggestions | Markdown↔Git path (how, official?) | math | citations | auth | maintenance | Docker. Note round-trip fidelity issues (e.g. a Notion-like editor exporting Markdown may lose MyST directives like {figure} or citations).

Then RECOMMEND the top 3 to install for a hands-on comparison with the real paper, and for each sketch the sync design (editor ↔ Git MyST source, direction, frequency, how comments are preserved, what breaks). Be candid if the honest answer is "none does all; here is the least-bad combination" and say which must-have each top pick sacrifices.

REPORT: compact table, top-3 with sync sketch (≤6 bullets each), sources.
