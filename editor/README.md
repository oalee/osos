## Temporary reviewer links
Run locally as the editor store owner, from the repository root.
Use the editor's OSOS_EDITOR_DB for SQLite or OSOS_EDITOR_USERS for an alternate JSON store.
```sh
python3 editor/guest.py create --root 'Sandbox' --days 2 --note 'Try comments' --out ~/guest.link
python3 editor/guest.py list
python3 editor/guest.py revoke GUEST_ID
python3 editor/guest.py revoke-expired
```
Use a configured non-WLF label. Share the new 0600 file privately, then delete it. Expiry is in Unix seconds.

### Pending reviews on invited papers (MARKS-01)

A proposal-allowed paper uses the existing private YAML threads and a working
copy under `review_dir/marks/` keyed by the SHA-256 of the editor file ID.
Back up both together. Keep the root label and document path stable while
reviews are pending. The editor and live typing use the marked copy for
versions and merges. The manuscript repository, public build and new proposal
copies see accepted wording. Invited readers get a pending count and link
through the uncached editor response. WLF is excluded.

For the integration owner, after review and with editor writes quiescent,
verify the configured roots and private backup, then preview and apply with

```sh
python3 -B editor/marks.py --config editor/config.json
python3 -B editor/marks.py --config editor/config.json --apply
```

The command uses the paths in the config, even from a different checkout.
It requires clean tracked documents, saves exact marked text privately first,
leaves thread records in place and commits each cleaned document separately.
Inspect Git status and the resulting commits before resuming writes. A failed
commit can leave a clean projection in the working tree. Verify the private
copy before completing that path-only commit. Existing commits still contain
legacy reviews. Keep that history out of public mirrors. A-017 still applies.

If external changes overlap a pending review, the editor refuses the merge.
Preserve the private snapshot, reconcile its marked text against the new
manuscript offline and verify that rejecting pending suggestions reproduces
the manuscript exactly. Do not discard the snapshot to clear the error.

AI draft, not reviewed by a person.

## Account notifications and optional mail

Both switches in the editor features block default to false. With
`notifications` enabled, a signed-in English account gets an unread count
and a link to `/account/notifications/`. Settings live at
`/account/#notifications`. Each kind is initially selected. Unchecking a kind
hides its events and excludes it from mail. Marking read affects only this
centre. Existing actions remain subject to their own switches and permissions.

The centre rebuilds the list from accessible proposals, first-look outcomes,
discussion replies and pending reviewer requests. It includes earlier visible
history. A first-look decline shows the submission date because intake records
no decision timestamp. Resolved requests and withdrawn or inaccessible work
drop out. Partial acceptance uses the acceptance preference. No excerpts,
actor names, private document addresses or tracking are added to the header
or mail. The first save or read action creates `notification_settings` and
`notification_state` in the private account database. They hold subscriptions,
a random opt-out key and per-account event hashes with read and sent flags.
An account trigger clears subscriptions on email change and removes both sets
of records on deletion. Include them in private backups.

### Decisions for the author

* Decide whether to enable the centre and the separate `email_digest` pilot.
  Leave both off pending review. Mail also needs `OSOS_NOTIFICATION_EMAIL=1`,
  the existing HTTPS `public_host`, and an approved sender and SMTP provider.
  Keep all mail configuration outside Git in the private service environment.
  Use a single bare sender mailbox.
  Set `OSOS_SMTP_HOST`, `OSOS_SMTP_FROM`, optionally `OSOS_SMTP_PORT`
  (implicit TLS, default 465), and, for authenticated SMTP, `OSOS_SMTP_USER`
  and `OSOS_SMTP_PASSWORD`.
* Decide who verifies mailbox ownership. The account field is self-reported.
  Set `OSOS_DIGEST_RECIPIENTS` to a private JSON object mapping confirmed
  account handles to their exact email addresses. Missing entries cannot
  subscribe or receive mail. Test accounts are excluded. Review provider
  logging and disable link rewriting and tracking. Keep unsubscribe query
  strings out of proxy logs. Browser links open a confirmation
  form. Only POST cancels the subscription. Mail clients can also use the
  one-click POST headers. The link can only cancel that subscription.

Mail starts off per person. With the switches and configuration in place,
the editor checks every 15 minutes for daily or weekly subscriptions due
since opt-in. No timer is required. Only new unread counts are sent, with
a common centre link and a subscription-specific opt-out. Failed sends retry
after an hour. A crash after SMTP acceptance but before recording success
can cause a duplicate. Turning off the digest switch stops delivery while
preserving preferences and opt-out links.

Run `python3 -B tests/test_notify.py` and `node tests/account_menu.cjs` offline.

## Writing together

Open **Review** for suggestions, comments and links to the text. Switch to
**Suggesting** to track typing, replacing words and deleting within a paragraph.
After the suggestion saves, its writer can choose **Add reason**. The reason is
private and stays separate from a decision. A reviewer can suggest words. Only
an authorized human author can decide an inline suggestion.

Use **Comment** or Ctrl+Alt+M on selected words. With paragraph comments enabled,
the discussion belongs to the saved paper, even in a copy. A highlight never
writes to the manuscript. A thread that loses its place remains in Review.
Choose **History** and **Compare saves** to compare any pair in that file's
history. A copy has its own list.

### Offline checks

Run `python3 -B tests/test_write_collab.py` from the checkout with Node and
cached editor dependencies. Set `NODE_PATH` to the editor dependency directory
if it is outside this checkout. The browser check needs the existing local
editor dependencies, Python Playwright, Chromium and a writable dedicated
scratch folder named `osos-scratch-writecollab` in `TMPDIR`. Run
`OSOS_WRITE_BROWSER=1 python3 -B tests/test_write_collab.py`. It reuses the
River fixture and its temporary editor and relay. No running editor is needed.

### Decisions for the author

- Keep `rich_carets` off until the author allows named cursors and selections.
- Keep `part_maintainers` off until the author chooses the people and sections.
  The margin uses current grants on unique headings. This switch also grants
  decision rights on submitted paragraphs in those sections.
- Keep `paragraph_comments` and `co_writers` at their current settings.
  Named co-writing rooms remain separate drafts. Their participants gain
  no access to the manuscript through the room.

## Releasing a paper edition

With `paper_release` enabled, a signed-in paper author can open **Review the
next edition** from the editor inbox or an accepted proposal. Review the
credited paragraphs, open evidence checks and full diff. Check the revision
box and select **Release version N**. A changed review requires a fresh
confirmation. Resubmitting the same form returns the saved receipt.

The private review directory holds `editions.sqlite`. Back it up alongside
the manuscript Git repository and review threads. Each record stores the
decision, credit, pending event, PDF, versions page and receipt. Only the
matching annotated tag activates it. On restart the editor recovers the
edition pin from those tags. An interrupted preparation can be retried.
A release never pushes or deploys the site. The normal public build reads
the new tag. A contributor sees their own credit in their account. Public
credit still requires a matching listed profile and a public proposal.

Run `python3 -B tests/test_paper_release.py` for the offline fixture and
`tests/e2e_journey.sh fp14 editions` for the isolated browser journey with
the cached osos-pw image. The latter uses real Git and Chromium.

### Decisions for the author

Keep `paper_release` off until the author approves local tag creation and
PDF rendering for eligible papers. The editor needs the proposal pages,
a configured released version, a privacy list and an offline renderer.
Use Playwright with Chromium or the cached osos-pw image. Review the
staged PDF before the separate public build.
