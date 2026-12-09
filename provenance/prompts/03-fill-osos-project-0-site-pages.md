---
timestamp: 2026-12-09T13:05:27
kind: task
description: Fill OSOS project #0 site pages
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Fill the project #0 (OSOS, the platform itself) pages of the MyST site at <repo>/site/ with real content taken from the design document <repo>/osos-project-0.md. Read the design doc fully first, then read the current pages in <repo>/site/projects/osos/ and <repo>/site/myst.yml.

Pages to write (overwrite these; keep their file names; each starts with one `# Title`):
1. projects/osos/osos-paper.md — layer 3, "Full paper": the complete design document converted to MyST Markdown, faithfully. Keep every section, table and list. Convert the two ```mermaid blocks to MyST's `:::{mermaid}` directive (or ```{mermaid} code-block directive) so they render. Drop the "Dec 9, 2026 · ali · Live doc: ..." byline line entirely (privacy: no names, no claude.ai links). Add a short note at the top: version 0.1, 2026-12-09, licensed CC BY 4.0, and that it changes through the open process.
2. projects/osos/osos-method.md — layer 4, "Method and experiments": OSOS's method as a scientific project: the hypothesis (from the Summary), the MVP as the first experiment (Step 1 tests and Step 2, with the gate), and the metrics table from "What to measure". Say plainly there are no results yet.
3. projects/osos/osos-data.md — layer 5, "Data and code": what data and code this project will publish (process log, metrics from "What to measure", platform code) and where (Git repository, Zenodo DOIs), per the design doc. State that nothing is published yet and the repository link will be added. Do NOT invent URLs.
4. projects/osos/osos-process-log.md — layer 6, "Process log": a dated table of what actually happened, newest first. Use ONLY these facts (all on 2026-12-09): design document for project #0 written; tool research done (Fidus Writer chosen as editor candidate; PubPub ruled out because its legacy service becomes read-only after 31 Dec 2026; MyST chosen for the public site); decision that reviewers sign in with email or ORCID and never need GitHub; decision that comments and suggestions live inside the editor; Fidus Writer 4.1.23 installed locally for testing; ORCID login confirmed as supported by Fidus Writer's login system (needs an ORCID API client ID once hosted); public site skeleton built with MyST; contribute page, draft authorship rule and code of conduct v0.1 drafted. Add a short "Open questions" list copied from the design doc's open questions.
5. projects/osos/osos-overview.md — update so the six layers each have a one-line description and a link, and the one-liner is at the top. Keep it short.

Do NOT change osos-explainer.md, contribute.md, code-of-conduct.md, index.md, about.md, myst.yml, or anything under projects/wlf-propaganda/. Do NOT touch <repo>/dashboard, fiduswriter-docker, or any container except as below.

BUILD AND CHECK: rebuild with exactly this (Docker must go through sg; it takes ~1 min):
sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v <repo>/site:/site -w /site node:22-slim npx -y mystmd build --html"
Fix every warning or error from your pages. Then run `sg docker -c "docker restart osos-site"` and confirm with curl -sL that http://127.0.0.1:8091/osos-paper/ and /osos-process-log/ return 200 and contain your headings.

RULES: faithful to the design doc; no invented facts, numbers, dates, URLs, people or quotes; no personal names or emails; plain English; no emoji.

REPORT BACK concisely: pages written, any content you had to drop or couldn't render (e.g. mermaid), build warnings remaining, curl results.
