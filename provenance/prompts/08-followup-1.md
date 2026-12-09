---
timestamp: 2026-12-09T13:20:30
kind: follow-up
description: Include provenance folder in repo
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Note from the coordinator: <repo>/provenance/ (AI provenance log: index.md + verbatim prompts) is new and MUST be committed (it is public by design; it was already redacted and passes your privacy grep). If you already made the initial commit, add it in a follow-up commit "Add AI provenance log". Also add to publish.sh: before committing, regenerate nothing — just include provenance/. In the README folder map, describe provenance/ as "every AI prompt used to make this project, verbatim".
