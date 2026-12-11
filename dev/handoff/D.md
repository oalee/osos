# Stream D hand-off: typing together (stage 2) + double-blind names

Written by a Sonnet builder (AI), 2026-12-11. Branch `collab-stage2`, worktree `/home/al/claude/osos-collab2` (commits on that branch only). Live editor untouched. All tests ran on scratch copies against a dev copy (ports 8230/8232/8231), never on the real paper.

## What works
- Source view live: Yjs shared text (`y-codemirror.next`), websocket service `editor/collab/server.mjs` (Node, started and watched by `editor/server.py`, so the editor's own systemd unit runs everything). Same sessions and roles: the websocket asks `server.py` (`/api/collab/auth`) with the browser's own cookie; authors only.
- Saves without a button: the shared text is written to the file about 1 s after typing; commits stay per person after a 2-minute pause (existing ticker; no empty commits any more). Status line: Saving / All changes saved HH:MM / Offline: your changes are kept and will be sent.
- Outside changes (file edited on disk, a reviewer's stage 1 save): detected every 1 s, merged with git merge-file, shown in all windows with a banner.
- Rich text: CUT as decided. Rich keeps stage 1 autosave; switching Rich <-> Source leaves/joins the live text. (`syncRich` code in `src/main.js` is dormant; remove or revive later.)
- Guests and double-blind: see below.

## Merge steps (coordinator)
1. `git merge collab-stage2` (files: editor/*, deploy/site.Caddyfile, tools/invite.py).
2. Build the bundle (`static/app.js` is not tracked): `sh editor/build.sh` (uses docker when Node is missing; adds yjs, y-codemirror.next, y-protocols, lib0, ws to node_modules). Needs the image `node:22-slim` (already on the host).
3. `deploy/site.Caddyfile`: one new block before `handle_path /edit/*`: `handle_path /edit/collab/* { reverse_proxy 127.0.0.1:8131 ... }`. Reload Caddy the usual way (websockets pass without extra options).
4. In `editor/config.json` add `"blind_roots": ["WLF paper"]` (double-blind on) and, optionally, `"collab_port": 8131`. Without `blind_roots` names stay real.
5. `systemctl --user restart osos-editor` (starts the websocket container `osos-collab-8131` itself; `docker ps` shows it; it stops with the unit). Set `"collab_start": false` to run it by hand.
6. Do not set OSOS_EDITOR_FORCE_REMOTE (dev only, lets tests use invites on 127.0.0.1).
Check afterwards: open an invite link in two browsers, same file in Source, type; the other window shows the cursor with a name flag.

## Pseudonyms: how they are made (shared generator for the message box and problem pages)
- `editor/pseudonym.py`: `get(project, person_key)` returns a random "Adjective Animal" (40 x 40 words), made on first use, same afterwards, unique inside the project. `peek` never creates; `mapping(project)` lists key to name. One pseudonym per person per project.
- `person_key` is any stable private id: the editor's user id, or a random id the message box keeps for a visitor.
- The mapping lives only in `editor/pseudonyms.local.json` (mode 600, beside `users.local.json`, git-ignored by `/editor/*.local.*`, outside every repository). Real name to user id is in `users.local.json`. Neither file is ever sent to a browser (checked: no API response in the test contains the real name).
- Double-blind (`blind_roots`): everybody including the author is shown under the pseudonym in presence, cursor flags, comments, replies, suggestions, History and commit author names (commits and the private shadow history carry the pseudonym; History also maps old commits and names inside messages, unknown old authors show "Earlier author"). Per A-017 answer, threads under pseudonyms may become public; the mapping stays private.
- Guests: `python3 tools/invite.py guest [--role reviewer|author] [--roots "WLF paper"]` (link goes to editor/invites.local.txt, prints only the pseudonym) and, in the editor, author-only button "Invite a guest" (role choice, link shown once with Copy).
- `python3 tools/invite.py list` prints id, real name and pseudonym per project (for the author only, at the terminal).
- Reveal: `python3 tools/invite.py reveal "WLF paper"` when the paper is published: writes `<review_dir>/blind.json` (mode 600; mapping note) and appends `<review_dir>/reveal.log`. Afterwards names show; old saves keep pseudonyms and History shows the mapping note.

## Tests (dev copy, scratch repos)
Plan 1: two authors, one paragraph, 61 s, 1300 characters typed: identical, none lost, cursor in the other window after under 15 ms, flag shows the pseudonym, no dialog (`d-live-two-cursors.png`). 3 guests in parallel contexts (2 authors + 1 reviewer), all under pseudonyms.
Plan 2: `d-live-saved.png`; 30 s offline: both end identical, nothing lost (`d-live-offline.png`).
Plan 4: agent edit on disk appears in both windows in about 0.9 s with banner; also while someone types (`d-live-outside.png`).
Plan 5: stage 1 tests e2e, source, phone (375 px), roundtrip, roles, unit pass on the dev copy. overview.js is fixture-bound (needs its own wlf-overview scratch with hash navigation; not re-run). preview.js and access.js need fixtures not available here (math-sample.md, public URL).
Blind checks (`editor/test` additions not committed as files; scripts in the scratchpad): no real name in any API response, git log, thread files; reveal flips names, writes log; guests cannot invite.
Shots: `dev/shots/2026-12-11/D/`.

## Gaps
- Rich text is not live (cut). Reviewers use stage 1 (Rich + suggestions) and their saves reach live authors through the outside-change path.
- One commit per person: if two people typed, the first flush commits the whole file with a Co-authored-by line; the second finds nothing new and makes no commit.
- Awareness names come from the browser (a hostile author could label a cursor falsely); real names are not exposed either way.
- Old `{>>Name: text<<}` comments inside the text are not rewritten by the blind mode.
- `m-live-phone.png` not made (Rich live cut). The 390 px stage 1 test passes.

## Review fixes (Fable, REVIEW-COLLAB-STAGE2.md), all done on the same branch
1. Reconnect doubling: the server sends a random per-document epoch in its first message (before any sync); a browser whose document is from another epoch drops its Y.Doc, takes the server text, and puts back only what was typed here and not confirmed (character-level diff base to local, moved onto the server text by diff base to server; skipped where the file already has it). The "server confirmed" text is advanced only at a sync or when the server's save notice arrives with nothing typed since, so a keystroke lost in flight is re-applied.
2. Tests committed in `editor/test/live/`: `run.py` (scratch repos, own users file and ports 8230/8231, temporary guests in memory, cleanup), `live-reconnect.js` (A sole author drops and returns, B live service killed and restarted by the editor with a window open, C both offline at once: file equals window, exactly the typed characters, each once), `live-typing.js` (two authors in one paragraph, `--secs 60`), `live-outside.js`, `blind.py`. Run e.g. `python3 editor/test/live/run.py live-reconnect.js author author`. Result: all pass. Stage 1 tests e2e, source, phone, roundtrip still pass.
3. Presence: `poll()`/`/api/presence` return only people in documents of roots the caller can open (tested: guest of the blind root sees none of the Open root).
4. Thread history commit messages use the displayed name (tested: no real name in the threads repository).
5. `/api/guest`: refused for guests and reviewers; root is required and must be one the inviter can open; the client sends the open document's root; there is no default root. Tested.
6. Live-typing container: only `collab/`, `node_modules/` and the secret are mounted (read-only), `--user` uid, `--read-only`, `--cap-drop ALL`, `no-new-privileges`, memory 1 GB, pids 200. It no longer sees users, invites, pseudonyms or the paper.
7. Writes retry with backoff (1 s up to 30 s), a document is dropped only after a successful write, and on SIGTERM the editor stops the container from a thread (it keeps answering HTTP), the container flushes with retries, then the editor flushes and exits. The watch loop logs each restart. Note: `deploy/osos-editor.service` has `TimeoutStopSec=20`; stopping now takes up to about 20 s, consider 30.
Non-blocking done: preview redraws at most every 400 ms while others type; a "Live" / "Offline: kept, will be sent" / "Not live: saving normally" indicator beside the people row; Rich text status hint "Typing together works in Source"; dormant `syncRich` removed; "Guest" word no longer replaced in old commit subjects.
Still open (non-blocking, not done): server-stamped awareness names; re-checking rights of connected sockets every minute; once-per-minute banner for a Rich-text colleague's saves; the paper's own author line and old `{>>Name:` comments are not hidden by blind mode. Build note: `build.sh` uses the Playwright image (not node:22-slim) when Node is missing; the service container uses node:22-slim.

## Blocker 8 (second review): updates held back before the sync answer
`live.js` now sends local changes (and cursor updates) as soon as the server's hello has arrived on the socket, not only after the sync completes; "confirmed" text for the epoch logic still advances only at a sync or a save notice. Test case D in `editor/test/live/live-reconnect.js` types a character every 4 ms from reconnect until synced (the server's sync answer is delayed 300 ms in the page so the window is wide), then more: both windows and the file must be equal. It FAILS with the old gate (window 271, other window and file 178) and passes now. Full live set passes (reconnect A to D, typing 60 s, outside, blind). Also: `TimeoutStopSec=30` in `deploy/osos-editor.service` (branch copy). `"type": "module"` was NOT added to `editor/package.json`: the collab service is `.mjs` already, and the Playwright test scripts in `editor/test/*.js` are CommonJS and would break. Known small gap: keys typed in the instant between a new-epoch hello and the sync answer go to the replaced document (only after a service restart or everybody leaving).
