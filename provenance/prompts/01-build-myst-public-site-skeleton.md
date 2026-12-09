---
timestamp: 2026-12-09T13:00:26
kind: task
description: Build MyST public site skeleton
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

You are building the public education website skeleton for OSOS (Open Source Open Science), an open-science platform. Read the full design first: <repo>/osos-project-0.md (especially "Summary", "OSOS as open science", "Who it is for", "The layers of an idea", "User flows > Public learner").

GOAL: a MyST Markdown (mystmd) website in <repo>/site/ that builds to static HTML and is previewable locally.

CONSTRAINTS
- Node/npm are NOT installed on the host. Run mystmd through Docker using the official node image, e.g. `sg docker -c "docker run --rm -v <repo>/site:/site -w /site node:22-slim npx -y mystmd build --html"`. Docker commands MUST be wrapped in `sg docker -c "..."` (the login session lacks the docker group otherwise). Files created by the container may be root-owned: pass `--user 1000:1000` and `-e HOME=/tmp` (and `-e npm_config_cache=/tmp/.npm`) so files stay owned by the user.
- Do NOT touch: <repo>/fiduswriter-docker, the `fiduswriter` container, <repo>/dashboard, or osos-project-0.md. Do not stop or remove any existing containers (many unrelated containers run on this machine).
- Do NOT bind any port other than <local service> if you run a preview server. Ports 8000 and 8090 are in use.
- Another worker is writing these content files IN PARALLEL. Do NOT overwrite them if they exist. If missing at the time you need them, create a one-line stub ("Draft in progress.") under the right H1 so the build passes:
  - site/contribute.md  (How to contribute, authorship and credit rule)
  - site/code-of-conduct.md
  - site/projects/osos/explainer.md  (plain-language explainer of OSOS)
- Plain, specific, short English. No emoji. No invented facts, numbers, people, dates or quotes. The user's identity is pseudonymous: never put a real name, email or personal detail anywhere.

WHAT TO BUILD
1. site/myst.yml: project title "OSOS: Open Source Open Science", description, CC-BY-4.0 license for content, a table of contents, site template book-theme (the default mystmd site theme). Navigation should make the layers of each project obvious.
2. site/index.md: the landing page for the PUBLIC (students, journalists, curious readers, academics). Lead with what OSOS is in one or two sentences, then: what you can do here (read at your depth, see how the work was made, ask questions, contribute), the two current projects as cards (MyST `{card}` / `{grid}` directives) linking to their pages, a short "Open science" section mapping to the four UNESCO pillars (taken from the design doc, no new claims), and a "Status" note that this is an early MVP.
3. Per-project structure following the six layers (one-liner, explainer, full paper, method and experiments, data and code, process log):
   - site/projects/osos/index.md (project #0: the platform itself, one-liner + links to its layers; the full paper layer links to the design doc text; summarise from the design doc only)
   - site/projects/osos/process-log.md (start the log with the real milestones in the design doc only; no invented dates beyond 2026-12-09 which is when the design doc was written)
   - site/projects/wlf-propaganda/index.md (project #1: "an analysis of propaganda on Twitter around the Woman Life Freedom movement". Content is NOT available yet: give the one-liner and the layer pages as clearly marked placeholders saying the paper is being written in the open and will appear here. Do not invent findings.)
   - placeholder layer pages for project #1: explainer.md, paper.md, method.md, data.md, process-log.md
4. site/about.md: short page on governance and transparency (summarised from the design doc's "Governance and transparency").
5. Build with mystmd via Docker as above. Fix any build errors/warnings you can. Then start a preview: either `npx mystmd start` in a detached container mapped to <local service> (container name `osos-site`, with `--restart unless-stopped` NOT set), or serve the built _build/html with a static server on <local service>. Verify with curl that the landing page returns 200 and contains the title.
6. Add site/README.md with the exact commands to build and preview.

REPORT BACK (concise): files created, how to build/preview, the preview URL and whether curl confirmed it, any warnings left, and anything you could not do. Do not paste file contents.
