---
timestamp: 2026-12-09T13:46:58
kind: task
description: Run editor tests e4–e7 headlessly
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Run the remaining hands-on tests of the collaborative editor (Fidus Writer 4.1.23, running locally at http://127.0.0.1:8000 in Docker; its compose project is <repo>/fiduswriter-docker) by driving a headless browser, and report honestly what works.

Accounts: <repo>/test-accounts.txt (chmod 600) has an "author" (superuser) and a "reviewer" account with passwords (emails author@osos.local, reviewer@osos.local). Read credentials at runtime inside your script; never print them, never write them to any other file or log.

Browser: Playwright in Docker: `sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v /tmp/claude-1000/s/999184848974/scratchpad/editor:/w -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1; cp /w/test.js . && node test.js'"` (pass credentials via -e env vars read from the file in the outer shell; keep the script itself free of secrets). ALL docker commands must go through `sg docker -c`. Do not stop/remove/recreate the Fidus Writer container or any other container; do not change its config.

TESTS (each: steps, pass/fail, screenshot path in /tmp/claude-1000/s/999184848974/scratchpad/editor/):
- e4 Review flow: author logs in, creates a document "OSOS editor test", writes a title and two paragraphs, shares it with the reviewer with comment/review rights. Reviewer logs in (separate browser context), opens it, adds a comment on a passage, and makes a tracked suggestion (suggestion/track-changes mode) to one sentence. Author logs back in, sees the comment, replies, and accepts the suggestion. Verify final text contains the accepted change.
- e5 Sign-in without GitHub: confirm the login page offers email/password sign-in, and list which social providers (if any) are shown. Confirm a reader account does not need GitHub. (Do not configure ORCID.)
- e6 LaTeX export: from the author's document, export to LaTeX (and JATS if offered); capture the downloaded file(s) into the scratchpad folder; report what the archive contains and whether a journal-style template choice exists.
- e7 Git export: check whether a Git/GitHub/GitLab export option exists in the document or user menu in this install; report what it requires (it will likely need a GitHub/GitLab token — do NOT create or enter any token). Note whether exporting to a self-hosted Forgejo/Gitea is possible.

Fidus Writer's UI is a single-page app: find selectors by inspecting the DOM (dump relevant HTML snippets to the scratchpad when stuck), wait for network idle, and take screenshots at each step; view the key screenshots yourself to confirm. If a step can't be automated reliably after reasonable attempts, mark it "manual needed" with the exact reason rather than faking success.

Do not touch <repo>/site, site-fa, learn, dashboard, provenance, or any git repository.
REPORT BACK concisely: table of e4–e7 with pass / fail / manual-needed, one line of evidence each (what you saw), file paths of exported files and key screenshots, and any bug or limitation that matters for OSOS (e.g. suggestions not exportable, comments lost on export).
