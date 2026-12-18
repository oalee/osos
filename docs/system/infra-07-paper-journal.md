# Civic paper decision rehearsal

AI draft, not reviewed by a person.

Run `python3 -B tests/test_paper_journal.py` from the checkout on Linux.
Only the tracked civic manuscript at HEAD seeds the temporary repositories.
No server, account store, network, practice data or public build is needed.
The build never calls `tools.paper_workspace.scratch_workspace`. The pilot
defaults to off. Existing editor routes still use their current storage.

## Private adapter

Create a fresh private directory through `scratch_workspace(directory, grants,
enabled=True)`. Reopen with `paper_journal.Workspace(directory, grants,
enabled=True)`. Supply authenticated user IDs from a trusted caller. The
callback takes a user and the civic slug and returns current roles. Give
invited project members read, add propose for contributors, and give decide
only to authorized people. The nominated reviewer gets the submission alert.
Any eligible decision maker except the proposer can decide. This rehearsal
models a shared member audience only. Do not send blind reviews through it.

Read the paper and threads together with `read(uid)`. Pass both revisions
to `apply` with a fresh operation ID for each action. Retry the identical
request if the response is lost. A submit takes clean saved Markdown, reviewer
and private metadata for claims, evidence and AI assistance. It pins a Git
branch. A decision takes a thread, reason and a mapping from paragraph keys
to exact before, after and accepted or rejected status. Missing or ambiguous
anchors require new review. A discard withdraws remaining open paragraphs.
The owner can retrieve the pinned text with `recover`. For an editor copy
in the pilot registry, flush and close writers first, then use `discard_copy`
and retain the copy ID for `recover_copy`. This preserves manuscript bytes
and Git history. It does not archive unflushed buffers or copy comments.

## Recovery

One lock covers both repositories and SQLite. A committed intent authorizes
completion even if the deciding session later ends. Reopening or taking the
next lock replays pending operations. Fixed timestamps and compare-and-swap
ref updates let retries recognize either completed Git write. Unexpected
history stops replay for investigation. Keep both bare repositories, the
copy registry and mirrors, and private SQLite together. Stop writers before
copying them. Credits live in the review commit keyed by thread and paragraph.
Completion and inbox insertion share a SQLite transaction. Inbox reads and
individual event opens check the current grant and recipient. No mail is sent.
Snapshots retain private text and grow with use. This is a bounded rehearsal.
No public export, automatic claim promotion or live migration is enabled.

## Decisions for the author

Approve participants, who decides, submission visibility and public credit,
and how long private drafts and decisions should be retained. Before switching
the server, agree on migration of existing threads, grant mapping and backup
coverage. Keep the pilot off pending those decisions.
