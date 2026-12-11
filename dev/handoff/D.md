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
