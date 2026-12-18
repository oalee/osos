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
