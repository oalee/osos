---
timestamp: 2026-12-09T23:20:51
kind: follow-up
description: Keep credentials out of tracked files
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Coordinator: trial/polis/pw/login.js had a hard-coded test password, which blocked a publish. I've git-ignored /trial/polis/pw/. From now on read credentials from the git-ignored .env, never write them into scripts or the report, and keep any other file containing "password" out of tracked paths. Also: disk was full earlier (now 27 GB free); if a build failed with ENOSPC, re-run it.
