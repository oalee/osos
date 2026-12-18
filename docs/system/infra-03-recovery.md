# INFRA-03 · Local recovery drill

AI draft, not reviewed by a person.

Run `python3 -B tests/test_recovery.py` from the checkout. The drill makes
temporary Git histories, a marked draft, both kinds of thread sidecar, a
Forge-shaped dump and a local export. It tests the shell path with stand-ins
for Docker and GPG. It removes one required thread while retaining the other
and the Git bundles. Both sealing again and recovery must fail.

## Frozen export contract

`deploy/recovery.json` is the independent inventory for this synthetic deployment.
For another deployment supply a private inventory with the same groups via
`--inventory`. Prepare it from the expected roots, records, grants, refs and
release catalogue **before** collecting files. Enumerate every file, including
every thread and release asset. Never generate requirements by walking the
copy being tested. Keep versioned inventories outside the public tree.

| Group | Frozen inputs |
|---|---|
| platform, projects, review | Self-contained Git bundles of all refs for each repo, including local paper tags, external working repos, shared threads and private shadow repos with review branches |
| forge | Recorded Forgejo version, consistent SQL dump, settings and attachments |
| editor, grants, drafts | Root mappings, pseudonymous identities, scoped grants, flushed external worktrees including uncommitted changes |
| threads | Both review worktree layouts and any remaining legacy JSONL, including unresolved reviews |
| records, queue, withdrawals | Canonical Markdown and YAML, private records, real pending queue, deletion ledger |
| assets, releases | Irreplaceable originals, retained release trees with manifests and PDFs, live selection as data, snapshots and frozen pages |

Quiesce writes before export. Use SQLite backup for database files. Exclude
practice, caches, sessions and credentials. Use only trusted immutable local
exports. These commands do not discover live sources. Example with a frozen
fixture directory and a new private sibling manifest file follows.

```sh
python3 -B tools/recovery.py seal fixture manifest.json
python3 -B tools/recovery.py verify fixture manifest.json
python3 -B tools/recovery.py restore fixture manifest.json
```

Seal checks required inputs and records exact file digests and Git refs.
Verify needs no key. Restore copies into a fresh private temporary directory,
rehashes, clones mirrors, checks refs and Git integrity, parses thread records
and removes scratch on exit. The CLI reports elapsed time. The inventory is
the completeness boundary. Opaque archives are checked by digest only.
A compromised source or replacement of both bytes and manifest requires
independent evidence to detect.

## Backup integration

The legacy capture remains the default and lacks full inventory coverage.
An operator can opt into a frozen export via `BACKUP_EXPORT` and
`BACKUP_INVENTORY` with encryption configured. This replaces legacy editor
and extra directory capture. It still includes the Forge dump and platform
bundle. Allow space for simultaneous plaintext, unpacked and encrypted copies.
Inventory archives are pinned locally pending retention approval. Monitor
space before scheduling. Older archives without checksums are preserved.

`deploy/backup.sh --verify` checks the latest stored bytes against the SHA-256
sidecar. Only `--restore-test` decrypts. Use an isolated recovery checkout with
the matching private inventory, archive, checksum and inventory marker.
A successful write leaves restore evidence pending. Neither local check
proves an independent copy. Never reconnect restored state before invalidating
sessions and replaying withdrawals.

## Decisions for the author

Remote storage is OFF. `RemoteStorage` defines encrypted upload, independent
checksum and versioned download. `BACKUP_REMOTE` fails closed. Choose a provider,
budget, deletion restrictions, retention and key custodian before enabling.
Approve a private inventory and export process before scheduling. Witness
a timed off-site drill including real decryption, Forge import, SQLite checks,
role tests and bilingual rebuild before claiming the 24-hour loss and 8-hour
recovery targets.
