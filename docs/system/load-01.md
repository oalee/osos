# LOAD-01 · Editor burst rehearsal

AI draft, not reviewed by a person. Local component measurements on 2026-12-19 UTC.
The first limit appeared during sign-in. With 16 workers, 23 of 50 and 105 of
200 first attempts hit SQLITE_BUSY. Password verification (scrypt here) runs
inside BEGIN IMMEDIATE. One writer holds SQLite for roughly 370 ms and a
new arrival can win the next slot while older connections reach the five-second
timeout. Serial retries succeeded for every failed account.

## Results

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
OSOS_LOGIN_QUEUE=1 python3 -B tests/load01.py --memory
```

The baseline measurements cover sign-in, retry and session lookup. The full
workload was measured with the queue. The sandbox denied scratch creation
and TCP, including loopback. SQLite's memdb VFS keeps separate connections
to a fresh process-local database. Synthetic accounts share a fixture password
hash, each verified independently by identity.submit with a distinct simulated
client address. This excludes form rendering, edge limits and disk sync.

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

Leave OSOS_LOGIN_QUEUE off by default. The opt-in process-local queue admits
16 login requests including the active writer, returning HTTP 503 above that
bound. Other writes and other processes can still contend. Decide whether
roughly six seconds of waiting at this burst size is acceptable before enabling
it. Verify disk-backed mixed traffic and proxy timeouts first. Moving verification
outside the transaction would require rechecking credentials, revocation and
rate limits before creating a session. No password cost or access policy changed.
