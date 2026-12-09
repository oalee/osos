---
timestamp: 2026-12-09T14:22:28
kind: task
description: Run Fidus editor tests headlessly
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Run hands-on tests of the collaborative editor Fidus Writer 4.1.23 (local, http://127.0.0.1:8000, Docker; compose project <repo>/fiduswriter-docker) by driving a headless browser, and report honestly what works. A previous attempt was interrupted; a test document may already exist — reuse or create a new one named "OSOS editor test 2".

Accounts: <repo>/test-accounts.txt (chmod 600) has "author" (superuser) and "reviewer" with passwords (emails author@osos.local, reviewer@osos.local). Read credentials at runtime in the outer shell and pass them as -e env vars; never print them or write them anywhere else.

Browser: `sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -e A_USER=... -e A_PASS=... -v /tmp/claude-1000/s/999184848974/scratchpad/editor:/w -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1; cp /w/test.js . && node test.js'"`. ALL docker via `sg docker -c`. Do not stop/remove/recreate any container or change config. You may run read-only `sg docker -c "docker exec <fiduswriter container> ..."` commands to inspect installed apps/plugins (e.g. pip list, settings INSTALLED_APPS) — no writes.

TESTS (each: steps, pass/fail/manual-needed, screenshot path):
- e4 Writing: author creates a document, writes a title, a heading, two paragraphs, one equation, and one citation (add a BibTeX entry to the bibliography if possible).
- e5 Review: share with reviewer (edit or review rights); reviewer (separate browser context) adds a comment and a tracked suggestion; author sees the comment, replies, accepts the suggestion; final text contains the accepted change.
- e6 Export: LaTeX and JATS (and anything else offered: ODT/DOCX/HTML/EPUB). Save downloads to the scratchpad folder, list archive contents, note whether journal/citation style choice exists. Check: are comments/suggestions included in any export?
- e7 Git: is a Git/GitHub/GitLab export available in this install (inspect installed apps)? What does it need? Is there an API or document-JSON endpoint the browser uses to load/save documents (watch network requests / websocket messages while editing) that a sync service could use to pull the document content on every save? Report the endpoint/format briefly.
Mark anything not reliably automatable as manual-needed with the reason. View key screenshots yourself.

Do not touch any files under <repo> except the scratchpad editor folder; no git operations.
REPORT BACK concisely: table e4–e7 with result and one line of evidence each, exported file paths, the save/load mechanism you observed (for building an editor→Git sync), and limitations that matter.
