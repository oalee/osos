# Read-only paper activity on Forgejo

AI draft, not reviewed by a person.

C25 uses one generated Markdown file per paper in a separate repository.
A developer can read the entries and follow their links back to OSOS.
The editor remains authoritative. Nothing on the forge can decide a change,
close an error or start a conversation in OSOS.

## Offline contract

Run `python3 -B tests/test_c25.py`. The bridge has no network client,
credential lookup, web route, scheduler or release hook. The committed
`features.forge_bridge` is false. Only a literal true enables it.

The entry point in `tools/forge_bridge.py` is
`sync(config, release, slug, request)`. Supply the editor configuration,
an immutable approved public release directory, a public paper slug and
an injected transport. The test uses an in-memory fake. Work on one
paper at a time using the current release.

* The paper must be on the editor allow-list. Private, blind, practice and
  WLF manuscripts are excluded even when all switches are on.
* The only event source is the release's English Atom feed from
  `tools/feeds.py`. It selects accepted manuscript changes and published
  open or settled error checks, including possible errors. Acceptance
  alone does not disclose an unreleased change. The bridge recognizes
  the two English feed labels. Keep the producer test in sync with them.
* Each row carries the UTC time, event type and public paper link.
  Multiple checks can share a date. Feed identifiers stay local.
  No credit names, free text, Git identifiers or review details are copied.

The transport takes a method, a relative Forgejo Contents API path and a
JSON body or None. It returns an HTTP status and parsed JSON. The only
target is `/api/v1/repos/osos/paper-activity/contents/<slug>.md`.
GET supplies the current file type and Git blob SHA for comparison.
POST creates a missing file. PUT replaces a changed file conditional
on that SHA. The full file is rebuilt from OSOS on every run. A retry
after a lost response skips an identical file. A later run repairs
remote edits and removes withdrawn entries from the current view.
Older Git revisions remain. A failure leaves OSOS untouched. Retry
with the latest approved release after resolving the failure.

## Decisions for the author

Keep the switch off. Before enabling, approve the papers, visibility
and retention of activity times in Git history. Decide who verifies
the release and runs the adapter. Approve a dedicated SHA-1 Git
repository with read-only access for readers, discussion disabled and
a single scoped writer for the bridge. Verify those permissions and
the transport against a separate test forge before any real delivery.
No repository, account or external service was provisioned.
