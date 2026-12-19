# Private opening pilot check

The author runs this CLI locally under a private OS account with access to
the fixtures. Keep the terminal and report private. No web route, scheduler,
alert delivery or changes to intake. Without `--check` no probes run.

Use a fresh, consistent, standalone SQLite backup and matching copies registry.
Never point immutable SQLite at a changing database or copy just the main
file of a WAL database. The tool rejects adjacent journals and WAL files.
Use a trusted private snapshot directory. Check snapshot freshness yourself.
Counters are evaluated at check time. Use the site build's live symlink and
the status file written by the backup job. Example for a rehearsal host with
synthetic inputs and local test listeners, assuming a 24-hour review target

```sh
python3 -B tools/pilot_status.py --check --review-hours 24 \
  --disk . --repo fixture/site.git --repo fixture/papers.git \
  --accounts fixture/accounts.sqlite --copies fixture/copies.json \
  --live-link fixture/live --backup fixture/status.yml
```

Exit 0 means no red readings. Exit 1 means investigate a red reading or
unavailable source. Exit 2 means invalid invocation. Follow the
[opening plan](opening-plan.md) on missed deadlines or a full queue.
Stop expansion on lost saves or unauthorized access even with a clean report.
Protect existing copies and tickets. This check cannot prove safe access.

| Reading | Meaning and red threshold |
| --- | --- |
| Disk and repos | Below 5 GiB free or below 10% free on the chosen filesystem. Each repo at least 10 GiB. Ordered by argument, logical file bytes including working files, without following nested symlinks. Supply Git directories for history alone. |
| Accounts | Standalone snapshot at least 1 GiB. At least 50 self-registrations on any of seven UTC dates including today so far. Excludes tests, AI and invited accounts. |
| Moderation | Held submissions plus held account reports form the first-look backlog across all projects. Red at 500 total or when the oldest reaches the supplied target. Admitted proposals awaiting editorial decisions and optional reader queues are outside this pilot. |
| Copies | All registry entries including practice. Red at 20 on any one paper. No owner or paper labels. |
| Rate limits | Red at 10 excess attempts summed across unexpired fixed counters for account clients, signup, reports and copy starts where available. Mirrors editor limits. Excludes byte budgets, backoff, expired counters and HTTP-only limits. This is a snapshot, not a daily total. |
| Editor and collab | Red if loopback TCP connect fails within two seconds on 8130 or 8131 respectively. Listener reachability alone cannot establish save or sync health. |
| Release and backup | UTC switch time from the live symlink metadata, including rollbacks. Preserve symlink timestamps in fixtures. Red for missing, invalid or future evidence, or backup last_run at least 36 hours old. A local run does not establish remote recovery. |

## Decisions for the author

Choose the reviewer, backup reviewer and response deadline before opening.
Confirm the proposed storage, signup, rate and backup thresholds against
capacity. Decide on independent monitoring and restore verification separately.
No ongoing checks or paid integrations are enabled.

Run `python3 -B tests/test_pilot_status.py` offline.
