# Editor accounts rehearsal

This earlier invitation rehearsal uses an explicit JSON test fixture before
SQLite migration. For shared site and editor accounts follow
[the platform migration](accounts.md) instead. Use `OSOS_EDITOR_DB` for platform accounts. Without it,
the legacy invitation store remains available unless strict mode requires an explicit fixture.
Run `python3 -B tests/test_editor_accounts.py` offline. Include Node 22 or newer
on PATH for the socket monitor test. It uses a duplex stream and the Python
authorization handler, without starting services.

## Migration

For a frozen private fixture, run
`python3 -B editor/accounts.py "$fixture/users.json" "$fixture/accounts.db"`.
The destination must be new. The importer creates it with mode 0600, preserves
IDs, roles, project roots, expiry and revocations, and leaves JSON untouched.
Keep the corresponding pseudonym file beside the path in `OSOS_EDITOR_USERS`.
Keep these files, the agent inbox and database journals outside published trees.

For a rehearsal, point `OSOS_EDITOR_DB` at that database in **every** participant
(editor, invitation and cleanup tools, records API). A missing configured DB
fails closed. The records API stops accepting JSON invitations for dry runs.
Never mix backends. The old file remains readable for inspection. Switching
back to it after writes would resurrect stale sessions, links and grants.

Old cookies expire at cutover. Previously used links stay spent. An unused
link works once. `tools/invite.py renew USER_ID` replaces a regular invitation
and clears sessions, keeping the pen. Use a private scratch `OSOS_INVITES_FILE`
for rehearsal. Bundled links also authorize a separate system and cannot be
renewed this way. Cookies require HTTPS. Localhost has no implicit author in
SQLite mode. Decisions require the human author's session and the process
setting `OSOS_MADE_BY=person`. No client field sets either. Collaboration
rechecks the cookie and document every second, with a three-second timeout.
Revocation takes effect on the next check. Already buffered edits can flush.

## Agent drafts

The operator function `auth.issue_agent(project, model, expires, budget)`
takes one editor root, a model name, an epoch deadline and a maximum number
of drafts. Deliver the returned secret privately. Only its hash is stored.
`auth.revoke_agent(id)` disables it. Bearer credentials can only POST
`project` and `text` to `/api/agent/draft` under the editor prefix. The private
inbox records the issuing identity and time. There is no automatic application
or publication. Treat inbox text as untrusted.

## Decisions for the author

- Approve a cutover window, private database location, backup and recovery
  rehearsal, and how to replace existing bundled links. Leave SQLite off pending review.
- Decide who can issue agent grants, their limits and draft retention. No
  agent keys are provisioned automatically.
- Before wider rollout, review fresh confirmation bound to a diff and account
  recovery. This step uses operator reissue and the existing decision UI.
