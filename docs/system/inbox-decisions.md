# CJ-05 and CJ-06 review notes

AI draft, not reviewed by a person.

The author uses the existing **For you** entry. The editor serves `/inbox/`
under its current prefix. Its signed-in API adds a group detail query and
`POST /api/inbox/decide` for one decision or one undo. The same count appears
on the account bar. The author view replaces the separate join and reader
report controls while enabled. The contributor's **Yours** tab stays in place.

Only a human author with `OSOS_MADE_BY=person` can confirm an opened group.
A paper grant does not grant access to the site queue or join requests.
The source, kind and exact target determine grouping, including the language,
anchor and version where available. Safety, individual editorial changes
and private requests stay separate. An uncertain wording change needs reading.
AI assistance remains visible. No AI sorting service is used.

The private review directory holds `decisions.sqlite` (0600). A pending entry
records an operation, the author, a session digest for SQLite accounts, hashes
of the reviewed records, the action and response, and the next UTC day and
batch number. The existing editor loop drains due entries on its next pass
(usually within ten seconds, or after downtime). Undo deletes a pending
entry before that boundary. Each delivery checks access and the exact records
again. New arrivals are never added to a reviewed group. Changed, withdrawn or
unauthorized work is skipped. A remaining open item returns for fresh review.
Signing out or losing the SQLite session before delivery also requires fresh
review. Completed entries retain only the operation, actor, day, action and
record hashes. Sender responses show days. Existing account expiry, rate
limits, review history and Git clocks keep their original precision.

- Private notes and open writing use the pending file beside the join store
  and the locked queue writer in `tools/open_queue.py`. A note acceptance
  records the outcome. It does not edit a manuscript. Existing open writing
  supports return and coded decline here. Public approval stays with its
  separate review tool. No public checkout is written by this adapter.
- Reader reports use the existing moderator checks in one SQLite transaction
  per group. Only the author's reviewed summary can be public.
- Submitted changes use the writer's pinned decision function. Unanchored
  marks still require the editor. Paragraph and margin comments use their
  existing resolve actions. Direct writer operations retain their own timing.
- A join decision uses the join store and the invitation writer. A receipt
  holder opens the invitation by same-origin POST. No invitation key appears
  in a link or in the receipt HTML. Existing rows without a receipt cannot
  be claimed. Each SQLite receipt store adds an answers table on first use.

## Decisions for the author

- Keep `features.inbox`, `inbox_decisions`, `inbox_invites` and existing
  writing switches off pending review. Rebuild the editor assets together
  with the server if approved. No additional service or timer is needed.
- Confirm the 06:00 and 18:00 UTC batches, retention of the private journal
  and the session requirement. Rehearse interrupted writes before activation.
  The JSONL outcome file and queue replacement are separate writes. The
  invitation, source store and delivery journal also use separate transactions.
- Confirm that a paper invitation may grant reviewer access only to the
  open science paper. A platform invitation allows account setup with no
  project grant. The accounts setup window is one day. Review receipt
  possession as proof, invitation wording and Persian copy before use.
  No external messages, hosting, payment, WLF access or new roles are enabled.

Run `python3 -B tests/test_inbox_decisions.py` offline. Set `FIREFOX` to an
existing Firefox binary to include the 400-row file fixture at both widths.
