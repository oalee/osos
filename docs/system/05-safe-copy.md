# Step 5 · Monitoring and the static safe copy

AI draft, not reviewed by a person. Internal operations plan. No installation,
remote probe, alert delivery, DNS change or failover is enabled by this draft.

## Rehearse offline

Run `python3 -B tests/test_health.py` with the repository's Python and PyYAML.
The fixtures simulate an outage, capture an alert in memory and exercise the
CLI without contacting any host. For a future approved run the syntax is

```
python3 -B tools/health.py --host HOSTNAME --services SNAPSHOT --backup STATUS --disk RELEASE_DIRECTORY --json
```

Omit `--json` for text. Exit 0 means all checks passed, 1 means at least
one failed or lacked evidence, and 2 means invalid arguments. JSON has
`at` (UTC), `ok` and `checks` keyed by path or metric. Each has an `ok`
flag. Keep reports private. Never collect response bodies in logs.

* The explicit hostname opts into eight anonymous HTTPS GETs and one
  verified TLS handshake on port 443. Redirects fail. Markers use the first
  512 KiB of HTML, the complete civic paper activity JSON within that bound
  and the five-byte PDF signature. Confirm the Forgejo header and asset
  prefix on approved staging. These probes cannot verify PDF integrity,
  authenticated collaboration or a working save.
* The proposed certificate floor is 14 full days. An expired or untrusted
  certificate fails verification. Disk needs at least 20% free on the chosen
  filesystem. Use the actual release mount. The user unit assumes the
  checkout shares that mount.
* Supply the backup job's current status YAML with quoted UTC `last_run`
  as written by deploy/backup.sh. Age must be 0–36 hours. A checked-in
  sample cannot attest to a running job. Check restore evidence separately
  with `tools/infra_check.py backup`.
* A separate trusted operator process would atomically replace a private
  read-only snapshot at least every five minutes using service manager
  states for osos-editor and osos-say. Example fixture
  `{"at":"2026-12-18T12:00:00Z","editor":"active","say":"active"}`.
  Only active passes. Future, unreadable or over ten minutes old fails.
  No exporter is installed or included. No editor files or service
  control privileges are needed by the probe.

The uninstalled user units in deploy/ propose five-minute checks. Both a
separate enable file and an environment file named in the service are
required. They are absent by design. Provide a hostname and absolute
evidence paths in the three environment variables shown there. The CLI
has no alert transport. The optional Python adapter receives failed names
only. A future independent observer must track consecutive reports
(including successes), detect missing runs and escalate after two failed
probes, immediately for low disk or stale backup. A local timer alone
cannot report a host outage.

## Static fallback drill

1. Before cutover, retain the previous approved public release and its
   digest manifest on independent read-only storage. Record the previous
   DNS targets, TTL and TLS coverage privately. Copy only reviewed public
   HTML, assets, public feeds and PDFs. Exclude symlinks, source trees,
   private status, grants, queues, drafts and all service data. Verify
   hashes and the release privacy checks in scratch.
2. Stage a static-only origin with the same hostname and valid TLS. Allow
   GET and HEAD for reviewed paths only. Disable forms and write controls,
   show a bilingual read-only notice, and return 503 with Retry-After for
   dynamic routes including edit, Git, say and MCP, all write methods and
   socket upgrades. Never queue requests or report a successful save.
   Check both landing pages, RTL, papers, PDF and activity links on a
   disposable copy. Verify a simulated write fails without changing files.
3. For an approved migration freeze writes at the old origin, drain and
   snapshot pending work, final-sync to the isolated candidate and compare
   all refs and release hashes. Keep both origins fenced during testing.
   Simulate loss of the candidate and verify the alarm. On unhealthy
   cutover stop promotion, keep writes fenced even for cached DNS clients,
   and have the operator route reads to the verified safe copy. Check
   TLS and public URLs again. Expect dynamic probe failures throughout
   fallback and keep the incident open.
4. Before recovery reconcile pending work and compare refs again. Verify
   the repaired candidate in isolation, including a disposable save and
   restore. Confirm the former writer is fenced before allowing exactly
   one writer. Recheck from outside after DNS propagation and require two
   healthy rounds before closing. On regression return to static mode.
   WLF remains excluded from collaborative editing throughout.

## Decisions for the author

* Choose the independent host, budget, operator, DNS window and rollback
  authority. Provisioning and cutover remain off.
* Approve the snapshot producer, mount, paths, proposed TLS and freshness
  thresholds and scheduling before enabling any service or probe.
* Choose an independent observer, recipients, escalation and retention
  before connecting an alert adapter. Delivery remains off.
