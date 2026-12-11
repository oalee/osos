# Review: collab stage 2 (branch `collab-stage2`, 2b7a333)

Reviewed by Fable (AI), 2026-12-11. Read: full diff, handoff D.md, 3 of 5 screenshots. Ran one isolated test (real `collab/server.mjs`, stub instead of the Python service, container without network). Live service and real paper untouched.

## Verdict: MERGE AFTER FIXES

The design is sound (Python stays the authority, websocket asks it with the browser's cookie, internal calls need a secret and are refused through Caddy, private roots still commit only to the shadow history). But one bug doubles the document, and blind mode leaks in three places.

## Blocking fixes
1. **Reconnect doubles the file (reproduced: 57 -> 114 -> 228 characters).** The browser keeps its Y.Doc; the server rebuilds its doc from the file when the last person left or the service restarted; sync then joins both. Fix: server sends a random per-doc epoch in `hello`; on a new epoch `live.js` throws its Y.Doc away, takes the server text and re-applies only its unsent local diff.
2. **Commit a regression test for 1** (sole author drops and returns; service restart with a window open; both offline at once): file must be byte-identical apart from what was typed. No live or blind test is in the branch now.
3. **Presence leaks real names to blind guests.** `poll()` returns `online()` for all files; a person in a non-blind root (Site) appears there with real name and the same user id. Fix: return only presence entries whose root the caller can open, and nothing from other roots.
4. **Real names in the thread history.** `server.py` lines 495, 666, 684 pass `user['name']` as the commit message to `threads.update`. Use `self.nm(user, fid)`.
5. **Guest invites escalate.** `/api/guest`: a guest author can create guests (also authors), `root` is not checked against the inviter's own roots, and without `blind_roots` the default root is the first one (Site, public). Fix: refuse if `usr.guest`; require `root`, require `can_open(usr, root)`; client sends the open document's root.
6. **The Node container sees the private files.** `-v {HERE}:/app:ro` as root exposes users, invite links and the pseudonym mapping to third-party npm code with host network. Mount only `collab/`, `node_modules/` and the secret; add `--user`, `--read-only`, `--cap-drop ALL`.
7. **Text can be lost when a write fails or the service stops.** `write()` has no retry (status stays "Saving" until the next key); on last close the doc is destroyed even if the write failed; in `bye()` the Python main thread blocks while Node tries its last write (5 s, then killed). Fix: retry with backoff, destroy only after a successful write, stop the container from a thread while HTTP still answers, then flush.

## Answers to the review questions
- **Websocket access:** nobody without a valid session can connect; reviewers get 403; origin is checked; port 8131 listens on 127.0.0.1 only. Rights are checked only at connect: a revoked person keeps typing until the socket closes.
- **Saving:** writes go through `resolve()` (inside the root, `.md` only), atomic replace, merge with disk changes, overlap keeps both. CriticMarkup to public: unchanged from main (shadow history for the paper, hooks for Site). Risks: fixes 1 and 7.
- **Pseudonym mapping:** file mode 600, git-ignored (`/editor/*.local.*`, checked), not in any API answer, commit author and email are the pseudonym. Leaks: fixes 3, 4, 6. `blind.json` and `collab.secret` sit beside, not inside, the threads repository: good.
- **Reveal:** logged, mode 600, guests stay pseudonymous; after it every user including guests sees the name table in History. Confirm that the supervisor agrees before running it.
- **Caddy block:** correct and placed before `/edit/*`; Caddy adds the forwarded headers, so nobody is taken for the local author.
- **Stale preview (d-live-two-cursors.png, also d-live-outside.png):** yes, stale, not broken. The preview is debounced 160 ms and every change, remote ones too, resets the timer; while anybody types steadily it never redraws. Not verified in a browser.

## Non-blocking
- Preview: redraw at the latest every 500 ms while changes keep coming (throttle, not only debounce).
- Cursor names come from the browser; let the server stamp `user.name` on awareness. Re-check rights every minute and close sockets of revoked people.
- If live typing cannot start, Source silently falls back to stage 1 saving. Show "Live" / "Not live" next to the people row.
- A colleague in Rich text saves every 1.5 s: authors in Source may get a "Changed by" banner each time. Show it once per person per minute.
- Guests in non-blind roots all show as "Guest" (three "G" avatars in the shot); always show the pseudonym. `hide_names` also replaces the plain word "Guest" in old commit subjects.
- Old `{>>Name: text<<}` comments and the paper's own author line are not hidden by blind mode.
- Remove dormant `syncRich`; watch loop restarts docker every 3 s forever without a log line; D.md says the bundle is built with node:22-slim, `build.sh` uses the Playwright image.

## UX: does it feel like Overleaf for two?
In Source: nearly. Named cursors, people row, no Save button, "All changes saved", offline message, outside changes merged. Comment, reply, resolve, suggest and accept work as in stage 1 through the toolbar and margin.
Missing: live typing in Rich text (where a supervisor will land by default, with no cursors and no hint that Source is the shared view); a suggesting mode in Source (only per-selection buttons); a connection indicator; the other person's position in the preview.

## Checklist for the supervisor's first session
1. Fixes 1 to 7 merged; bundle built; Caddy reloaded; `docker ps` shows `osos-collab-8131`.
2. Decide `blind_roots` on purpose: with it both of you appear as animal names. Tell the supervisor her name before the session.
3. Rehearse with two browsers on a scratch file: type together, close and reopen one window, switch wifi off for a minute, restart the service. Text must stay single and complete.
4. Supervisor's invite has role author (reviewers are not live). First message to her: "Click Source; that is where we see each other type."
5. Save a named version of the paper before the session. Know the way back: History, choose the version, Restore.
6. Do not restart the service or run scripts on the paper during the session.
7. After the session: open History, read the last diff, check that the status line says "All changes saved".
