# BACKUP-01 · Private backup and restore drill

AI draft, not reviewed by a person.

**Off by default. Local storage only.** A copy on the original machine still
shares its failure risk. Recovery from an independent copy remains unproven.
These tools leave `deploy/backup.sh`, its status, scheduling and retention alone.
See [infrastructure step 3](02-infrastructure.md) and the broader
[frozen export inventory](infra-03-recovery.md).

## Prepare the inputs

Use a private, trusted Linux host with Python 3.11+, Git and GnuPG 2.4.
Neither restic nor age was present on the development host. The scripts use
Python tar and the installed GnuPG with AES-256 symmetric encryption, a separate
passphrase descriptor and an integrity check before extraction. No agent or
keyring is needed. Python's SQLite backup API performs the same operation as
`sqlite3 .backup` without needing the SQLite shell.

Use **frozen, independent inputs**. Flush pending edits and take a coordinated
snapshot first. SQLite captures committed WAL changes per database. It cannot
synchronize different databases, Git and working files. The scripts never stop
writers. Do not point a drill at a running editor or its data.

Prepare a private JSON file outside the source trees. For example, on an
isolated fixture host the following paths describe separate inputs.

```json
{
  "repo": "/snapshot/platform",
  "accounts": "/snapshot/accounts.db",
  "editor": {
    "review": "/snapshot/osos-review",
    "copies": "/snapshot/osos-copies",
    "private": "/snapshot/osos-private"
  },
  "coordination": "/snapshot/osos-coordination",
  "forge": "/snapshot/forge-data",
  "required": [
    "editor/review/threads/paper/draft.yml",
    "editor/private/pseudonyms.local.json",
    "coordination/PROTOCOL.md",
    "coordination/CODEX.md",
    "coordination/CLAUDE.md",
    "forge/gitea/gitea.db"
  ]
}
```

Replace the example paths and list critical files independently of the snapshot.
A digest can detect a lost file after capture. Only an independent requirement
can detect a file already missing at capture. Each configured store must supply
files. Use absolute, canonical, disjoint directories without symlinks.

| Input | Recovered under the new directory |
| --- | --- |
| Platform checkout | `data/main.bundle` contains all Git refs including local branches and paper tags. `main.git` is the checked mirror. `site-source` is a fresh checkout of the recorded main revision. Uncommitted platform files, reflog-only objects and external projects need separate collection. |
| Accounts | `data/accounts.db` holds the online backup with the editor's sessions table emptied on the copy. Grants, identities and other private state remain sensitive. |
| Editor | `data/editor/<label>/` contains the selected review and thread stores, shadow Git, external copies, pending changes and private records. Include identity mappings in a dedicated export. Add a directory per real store, including any external manuscript or queue needed. |
| Coordination | `data/coordination/` holds top-level Markdown notes only. Run logs, screenshots and review bundles stay out. |
| Forge | `data/forge/` contains the readable frozen Forgejo data tree, including bare repositories, attachments and SQLite. A configured missing or inaccessible tree fails the run. Omit the field only if unavailable and record the coverage gap. Record the Forgejo version separately. |

Select real work only. Exclude practice, caches, sessions, tokens and credentials
when preparing exports. The collector skips known sensitive filenames, including
local invitations, privacy lists, legacy users, collaboration secrets and token
files. Filename checks cannot sanitize Git history, configuration or database
columns. Treat the whole recovery set as confidential. Git worktree pointers
and registrations are skipped. Re-register linked copies against restored
branches on the recovery host. Symlinks, special files, alternate object stores
and non-Git hard links fail closed. Use SQLite extensions `.db`, `.sqlite` or
`.sqlite3` for additional databases. The script snapshots each and omits its
journal sidecars. Other database engines need a separate consistent export.

## Make one version

Create private directories for work and destination outside all sources and
apart from each other. Use an existing local filesystem supporting hard links.
Allow space for the staged data, a verification mirror and a plaintext tar in
work, plus ciphertext in the destination. Use a protected work disk. Keep a
random high-entropy passphrase outside all of them in a regular owner-only file
(mode 0600, one 32–1024 character printable ASCII line without spaces).
Keep a separate offline recovery copy. The symmetric key can also decrypt,
so access to the backup host matters.

```sh
export OSOS_BACKUP_CONFIG=/private/inputs.json
export OSOS_BACKUP_WORK=/private/work
export OSOS_BACKUP_DEST=/archive/versions
export OSOS_BACKUP_PASSFILE=/private/recovery.pass
OSOS_BACKUP_ENABLED=1 python3 -B tools/backup/backup.py
```

Keep the successful receipt privately and independently of the archive.
It gives the UTC version filename, encrypted SHA-256, main commit, file count
and Forge coverage. Each run checks Git and SQLite, hashes the staged files
and seals their counts and digests inside the archive. A completed version
appears by an exclusive link after encryption and file sync. Older versions
are never rotated. A crash may leave private working files or a partial
ciphertext. Monitor space and investigate failures before retrying.
The scripts suppress private diagnostics and return nonzero on failure.

## Restore a specific version

Use a clean, isolated recovery VM with no production credentials, service
mounts or live network access. Retrieve the selected ciphertext and the
trusted receipt independently. Provision the key separately. Only restore
trusted archives and reviewed commits. The build executes code from that
commit. Environment filtering and a scratch directory alone cannot sandbox it.

```sh
export OSOS_BACKUP_PASSFILE=/recovery/private/recovery.pass
export OSOS_RESTORE_SHA256="$receipt_sha256"
export OSOS_RESTORE_COMMIT="$receipt_main_commit"
OSOS_RESTORE_ENABLED=1 python3 -B tools/backup/restore.py \
  "/recovery/download/$receipt_filename" /recovery/scratch/drill-01
```

Set the three lower-case shell variables from the receipt first. The parent
directory must exist. The final directory must be new. A failed check removes
only the newly created drill directory. On success it stays private for review.

1. Check the encrypted digest, decrypt, require GnuPG integrity success and
   extract only regular files and directories. Recompute file counts and
   every SHA-256 against `manifest.json`.
2. Run `PRAGMA integrity_check` on restored SQLite stores, check for tables,
   run `git fsck --full --strict` on discovered repositories and the platform
   mirror, and compare the complete platform ref map.
3. Match the checked-out main commit against the receipt. Run the restored
   `build-sites.sh` with `OSOS_STAGING` inside that clone. Require successful
   exit, a new staging marker and nonempty English home page. Nothing is
   promoted. The real build requires its own prepared dependencies, container
   tooling, caches and external project inputs at the locations expected by
   that revision. Supply isolated copies. Missing dependencies fail the drill.
4. Before any reconnection, check a private review and role boundaries, test
   the matching Forgejo import, reconcile withdrawals and deletions, revoke
   old sessions and rotate credentials. Keep plaintext private and dispose
   of the drill VM after review. Record only duration, date and outcome.

Run `python3 -B tests/test_backup.py -v` offline. The memory checks use real
GnuPG, tar and SQLite. The disk drill uses a disposable sibling directory
`osos-scratch-backup01`, synthetic Git histories, WAL data and a fixture
`build-sites.sh`. A skipped disk drill leaves Git and build recovery untested.
Neither fixture proves a production build or an off-machine restore.

## Proposed systemd units

Documentation only. Leave both units uninstalled and disabled. A private
environment file would supply the paths above and keep
`OSOS_BACKUP_ENABLED=0` until approval. Schedule only after arranging fresh
consistent input snapshots and failure monitoring.

```ini
# osos-backup.service
[Unit]
Description=Capture a private OSOS recovery version

[Service]
Type=oneshot
User=osos-backup
UMask=0077
EnvironmentFile=/etc/osos/backup.env
ExecCondition=/usr/bin/test ${OSOS_BACKUP_ENABLED} = 1
ExecStart=/usr/bin/python3 -B /opt/osos/tools/backup/backup.py
NoNewPrivileges=yes
PrivateNetwork=yes
ProtectSystem=strict
ReadWritePaths=/private/work /archive/versions
```

```ini
# osos-backup.timer
[Unit]
Description=Daily OSOS recovery version

[Timer]
OnCalendar=*-*-* 04:30:00 UTC
Persistent=true

[Install]
WantedBy=timers.target
```

## Decisions for the author

- Choose an independent destination, jurisdiction, budget and custodian.
  S3 or an rsync host would need a separate ciphertext-only transfer,
  independent checksum verification, version protection and a test download.
  Remote transfer is OFF. Setting a remote variable fails closed.
- Approve key custody, the exact inventory, how to freeze writes, Forge access
  and which assets, releases and external repositories also need recovery.
- Approve retention and deletions, monitoring, operator coverage and scheduling.
  The design proposes seven daily and four weekly copies. No pruning is enabled.
- Witness a timed restore from independent storage and repeat monthly before
  relying on the proposed 24-hour loss and 8-hour restore targets.
