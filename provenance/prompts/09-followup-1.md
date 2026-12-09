---
timestamp: 2026-12-09T13:19:40
kind: follow-up
description: Make translations a tracked process
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Addition from the user: translations (and every derived artifact) must be part of the transparent process, not silent copies. Implement:
1. Every Farsi page in site-fa/ gets frontmatter fields under a `translation:` key: source (path of the English page), source_hash (sha256 of the English source file's current content, first 12 hex chars), status (one of: machine-draft, in-review, reviewed), translated_by ("AI draft" for all current pages), reviewed_by (empty). Do the same for media in projects/osos/media/: a media/manifest.yml listing each derived file (diagram, card, video, Farsi version) with its source text/page, source_hash, status and how it was made (point to README render commands).
2. Show it to readers: at the top of each Farsi page a small admonition in Farsi stating status ("پیش‌نویس ماشینی، هنوز بازبینی نشده" etc.) and linking to the English source.
3. A script <repo>/check-translations.py (stdlib only) that recomputes source hashes and prints a table: page, status, up to date / OUTDATED (source changed since translation). Also writes site/translations.md: a public "Translation status" page (table of all translations and media with status and freshness), linked from How it works. Run it inside build-sites.sh before the builds.
4. On How it works, add a short "Translations and media" paragraph: each translation records which version of the source it came from, who made it and who reviewed it; when the source changes the translation is marked outdated; status is public.
Content facts only from existing pages; no invented reviewers.
