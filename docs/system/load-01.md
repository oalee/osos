# LOAD-01 · Editor burst rehearsal

AI draft, not reviewed by a person.

## LOAD-FIX · 2026-12-20 UTC

With the optional serial queue off, all **50/50 and 200/200** accounts signed
in on the first attempt. Before the fix, 23 and 103 attempts respectively
timed out waiting for SQLite. At 200 accounts the time to sign everyone in
fell from 73.53 to 19.16 seconds, including the baseline's serial retries.

### Sign-in with 16 workers

Fresh runs on the same host, before then after, 50 followed by 200 each time.
The baseline at `61f6ead47d` includes the two relay fixture corrections
below and the editor from `38a6701b`. Both runs used scrypt and a new in-memory SQLite store per batch.
Times start when a worker takes the request and include admission wait. Setup
is excluded. Percentiles cover successful first attempts only. In particular,
the baseline's 382 ms p95 at 200 omits over half the requests.

| Accounts | Run | First successes | SQLITE_BUSY | p50 / p95 ms | First batch s | Retry s | Total s |
|---:|---|---:|---:|---:|---:|---:|---:|
| 50 | Before | 27 | 23 | 365 / 4687 | 10.10 | 8.34 | 18.44 |
| 50 | After | 50 | 0 | 1547 / 1615 | 5.10 | 0 | 5.10 |
| 200 | Before | 97 | 103 | 367 / 382 | 35.76 | 37.77 | 73.53 |
| 200 | After | 200 | 0 | 1506 / 1593 | 19.16 | 0 | 19.16 |

### Editor and account operations

Milliseconds, p50 / p95 except for the single save acknowledgment per room.
The baseline completed retries before starting these phases.

| Operation | 50 before | 50 after | 200 before | 200 after |
|---|---:|---:|---:|---:|
| Session lookup | 7.1 / 10.0 | 7.5 / 10.4 | 8.4 / 11.0 | 7.5 / 9.4 |
| WebSocket join through sync | 67.5 / 79.1 | 68.9 / 80.7 | 70.2 / 83.0 | 66.8 / 78.5 |
| All 20 edits visible per client | 53.7 / 54.1 | 57.5 / 57.9 | 55.4 / 55.9 | 52.0 / 52.7 |
| Last save acknowledgment | 855.8 | 859.4 | 857.1 | 854.0 |
| Authorized Git read | 18.3 / 24.5 | 16.3 / 20.3 | 19.2 / 23.6 | 17.3 / 20.3 |
| Paragraph diff and proposal intake | 12.8 / 67.8 | 13.9 / 62.2 | 7.9 / 70.7 | 4.5 / 81.3 |
| Member comment intake | 9.9 / 87.8 | 9.9 / 87.6 | 4.4 / 69.7 | 4.4 / 109.0 |

No errors in these phases. All clients converged and each draft stored every
marker exactly once. Every account had a held proposal and a held comment.
At 200 accounts intake p95 rose for proposals and comments. One batch per
size cannot establish a trend. The relay's 800 ms debounce accounts for
most of the save time. Named rooms save to SQLite. The Git phase only reads.
These results give no evidence for changing Yjs, Git commits or journal mode.

### What changed

Previously a password check held the only SQLite writer. A login now spends
its client, site, account and client/account budgets and reads the credential
in one short transaction. Verification runs with the connection closed.
A second transaction checks the name mapping, credential, pending status,
active grant, account state, budgets and backoff before issuing a session.
Changed failure counters survive a concurrent success. Pending sign-ins
still rotate recovery codes and require confirmation. Password cost, session
limits, database schema and feature settings are unchanged.

The default admits four verifications per process (about 512 MiB of concurrent
scrypt work) with up to five seconds waiting for a slot, then HTTP 503.
The optional serial queue remains off. Other account operations, including
signup and recovery, can still hold the writer during password work. The
offline regression test pauses verification and completes a named room save
on another connection before resuming the login.

## Original LOAD-01 · 2026-12-19 UTC

The first limit appeared during sign-in. With 16 workers, 23 of 50 and 105 of
200 first attempts hit SQLITE_BUSY. Password verification (scrypt here) runs
inside BEGIN IMMEDIATE. One writer holds SQLite for roughly 370 ms and a
new arrival can win the next slot while older connections reach the five-second
timeout. Serial retries succeeded for every failed account.

### Original results

One batch of 50 followed by one of 200 per configuration. Each phase uses
up to 16 concurrent operations with no think time except the separate
20-client relay burst. Times are successful p50 / p95 in milliseconds from
worker start, including any application queue wait. Wall time excludes setup.

| Sign-in | First attempts completed | p50 / p95 | Batch seconds | Serial retry seconds |
|---|---:|---:|---:|---:|
| Default | 27/50 | 368 / 4798 | 10.2 | 8.7 |
| Default | 95/200 | 385 / 408 | 36.9 | 41.6 |
| Queue | 50/50 | 6348 / 6458 | 19.8 | 0 |
| Queue | 200/200 | 5950 / 6041 | 74.4 | 0 |

The low default median excludes timed-out requests. The queue trades waiting
time for predictable completion. Throughput stays around 2.7 sign-ins/s.
Shared host load varied and some comparison runs overlapped.

| Subsequent phases with queue | 50 accounts | 200 accounts |
|---|---:|---:|
| Session lookup | 6.8 / 8.9 | 6.3 / 8.0 |
| WebSocket join through initial sync | 82 / 98 | 74 / 87 |
| All 20 edits visible per client | 65 / 65 | 62 / 62 |
| Last save acknowledgment, single batch including 800 ms debounce | 867 | 864 |
| Authorized Git paper read | 17 / 20 | 16 / 19 |
| Paragraph diff and proposal intake | 11 / 89 | 7 / 75 |
| Member comment intake | 11 / 61 | 6 / 61 |

Zero errors in those phases. Both rooms converged across all clients and the
stored draft contained every marker exactly once. Each account had one held
proposal and one held comment. No moderation or publication was performed.

## Reproduce offline

Use Python 3.13, Git and Node with registerHooks and the editor's existing
ws, lib0, y-protocols and Yjs dependencies (Node 26.15 here). Set LOAD_MODULES
to an existing node_modules directory if outside editor. Run from the checkout.

```sh
python3 -B tests/test_load01.py
OSOS_LOGIN_QUEUE=0 python3 -B tests/load01.py --memory
```

The current runner fails if any sign-in needs a retry. The original LOAD-01
baseline measured sign-in, retries and session lookup only. LOAD-FIX ran all
phases in both configurations. The fixture now uses the platform session
cookie and a logical `.md` manuscript name. The tracked Git input retains
its `.orig` suffix. The old guest cookie and manuscript metadata failed
current access checks.

SQLite's memdb VFS keeps separate connections to a fresh process-local
database. Synthetic accounts share a fixture password hash, each verified
independently through the account POST handler's `accounts.login` function
with a distinct simulated address. This excludes form rendering, edge
limits and disk sync.

Twenty accounts receive co-writer grants for one named draft. The remaining
accounts are reviewers. Real ws clients and the editor relay exchange HTTP
upgrades and Yjs frames over paired Node streams. A serial pipe forwards
relay fetches to the Python editor handler including per-frame authorization.
Each client inserts one marker after all clients sync. This tests a short
burst without TCP, browser rendering, cursors or sustained mixed traffic.

Each account separately reads the tracked 3,126-byte English paper fixture
through member access checks and git show at HEAD. The harness calls
proposals.units and contributions.admit directly, then contributions.comments
with synthetic privacy checks. It exercises intake below the 500-entry cap.
Git copy creation, commits, release tags, full submission validation, live
account data and WLF are outside this run. Disk-backed and end-to-end capacity
remain unverified. The measured relay and Git read costs were below sign-in.

## Decisions for the author

None required for this fix. Keep `OSOS_LOGIN_QUEUE` off. It remains an
optional serial mode for up to 16 outstanding logins per process, returning
HTTP 503 above that bound. Before making a capacity commitment, check memory
headroom, disk-backed mixed writes and proxy timeouts on an isolated host.
