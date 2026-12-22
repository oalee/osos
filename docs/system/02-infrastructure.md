# Infrastructure for shared work · level 2

18 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

**20 December 2026 · Current opening.** Public reading needs no account. Free
sign-up and private proposals on the Open science paper are live. Shared
manuscript access still requires a grant. WLF is excluded from collaborative
editing. Sections 2–5 describe targets, remaining checks and decisions.

## 1. Today

Evidence comes from main at `cd8f44ac` and the author’s opening status. No
runtime or private data was inspected. Use [editor configuration](../../editor/config.json)
and [message settings](../../site/chipin.yml) for the checked-in switches.
The [opening plan](../design/opening-plan.md) describes rehearsals. Step 1 matches the enabled flags. The migration numbers below are
independent of the opening steps.

### From sign-up to publication

1. **On.** `signup=open` allows a pen name without email. Save the recovery
   codes and confirm setup. The site and editor share a SQLite account,
   with scoped roles and revocable sessions. The operator can override signup.
   See [accounts](accounts.md) for the database prerequisite and legacy invitation fallback.
2. **On.** `open_copies` permits one private copy per member per eligible paper.
   The only released manuscript configured is the Open science paper at v2.
   New copies use the tagged text. A missing tag stops creation. Reopening
   preserves the owner's draft. Signup remembers the chosen paper through
   recovery setup. The account and paper bar help returning writers resume. Practice is separate.
3. **First look.** Sending pins a revision. Every new member proposal waits
   for a human with paper authority at `/account/inbox/`. They can dismiss,
   block, remove or admit. One held proposal per member per paper is allowed.
   The rolling 24-hour limit across proposals, comments and replies is five
   during the first week and fifty thereafter. Intake stops at 500 held items.
4. **On.** `proposal_pages` gives admitted proposals a private number.
   With `proposal_rounds`, the author can ask for changes before deciding any
   paragraph. Resubmission uses the same branch and number, retains the reason
   and spends another submission. The sender sees their rounds without gaining
   access to reviewer threads. Only accepted wording earns credit. Public
   profile export and manuscript release are separate.
5. **Public reads.** The build generates paper history, version PDFs, Atom
   feeds and search from public material. English search uses shards.
   [Items](items-index.md) and search must never expose private queue contents.

### Built and switched off

Every other editor feature flag is false. An available module or preview
does not authorize intake.

| Area | Boundary |
|---|---|
| Paper reading | `OSOS_LOGIC_MAP` is an opt-in build setting. It adds links between passages, public evidence and open questions. Section navigation, citations and figures work independently. |
| Private drafts | `latex_import` gates private LaTeX import, editing and archive export. It runs no TeX. [Git sync](git-sync.md) checks a private mirror manually and feeds the ordinary proposal form. |
| AI | `ai_review` provides a first pass with external calls disabled and zero budget. `mcp_agent` scopes a member’s own agent to one paper with revocable access. Drafts await human review. Public read-only MCP is separate. |
| Reviewers | `reviewers` gates practice, applications and per-paper grants. Requests and the reviewer dashboard need additional inbox permissions. Existing invited review remains separate. |
| Review | The optional author inbox, sequential review, sentence decisions, checks, assignments, comments and release notifications are off. First look works independently. [Journal recovery](infra-07-paper-journal.md) uses an isolated adapter. |
| Safety | The separate `moderation` pilot covers safety reports, holds and independent appeals. Ordinary proposal screening remains active. |
| Reader participation | The signed-in `error_pilot`, reader reports, [structured paper reports](paper-reports.md) and public discussion are off. Read-only ideas are on. Both live writing and note lists are empty. Data, resource and mediated submissions use private receipts in fixtures. Resource offers (`say/support.py`), design faults and preferences (`say/findings.py`) and optional uploads stay closed. |
| Following | Public feeds work independently of private follows, the personal feed, inbox updates and outside delivery. The separate NOTIFY handoff adds an account notification centre and preferences, still off. Main has no external transport. |
| New work | [Project start](project-start.md) can create a private repository after approval in a fixture. Public copies, shared live copies, independent paper creation and assistant drafts are off. New Farsi work is paused. |
| Code | The [forge bridge](forge-bridge.md) exports approved activity only. Git push intake (`editor/forge_receive.py`) and text patches (`editor/platform_proposals.py`) lead to private review in fixtures. All three are off. |

### Operational evidence

* [Security recheck](security-open-signup.md) covers private review access,
  public credit and size limits. [Load fixes](load-01.md) eliminated first-pass
  SQLite timeouts for 50 and 200 synthetic sign-ins. These figures measure a fixture.
* [Health checks and safe copy](05-safe-copy.md), [inventory](infra-03-recovery.md)
  and [encrypted local backup drills](backup.md) are implemented. Templates and
  local restores do not establish scheduled operation, independent alerts or
  recovery from another host.
* At this revision `tests/e2e_journey.sh` selects step 1 (copy, review and
  revision, including keyboard use), step 2 (author queue) and step 4
  (signed-in error report). Step 5 (private following and unfollowing) was
  handed off separately for integration. Only step 1 is open. Journey fixtures
  enable extra switches locally.

### Deployment layout

The diagram and routing notes describe the deployment templates. Check
actual upstreams separately. Preview can reach the editor. Use isolated
fixtures for rehearsals.

```mermaid
flowchart LR
  R[Reader] --> E[Host Caddy HTTPS 443]
  subgraph Home
    E -->|/git/| F[Forgejo 3001]
    F --> V[(osos-forge-data)]
    E -->|fallback| S[Site Caddy 8091]
    S --> H[html via live release]
    S -->|/edit/| W[Editor 8130]
    S -->|/edit/collab/| C[Node 8131]
    C --> W
    W --> G[(Private Git and files)]
    S -->|/mcp| M[Read-only MCP 8093]
    M --> H
    P[Preview 8094] --> T[staging/html]
    P -->|/say| Q[Scratch 8141]
    Y[Say 8140] --> D[(Private queue)]
  end
```

All backend ports above are intended for loopback. Paths below are relative to the
deployment checkout or its parent, never instructions to run deployment here.

| Evidence | What it establishes |
|---|---|
| `deploy/go-live.sh`, `site.Caddyfile`, `run-site.sh`, `run-mcp.sh` | Host forwards the fallback to Docker Caddy with a read-only build mount. Its routes include the editor despite the outer script's comment. Preview shares editor and MCP upstreams. Only preview enables the scratch say route. Snapshot cookie selects `site/_build/snapshots`, page versions use `/v/` and `pages/`. |
| `deploy/run-forge.sh` | Forgejo default 15.0.13, host 3001 to container 3000, SQLite and repos under `/data`. Registration and SSH disabled. The proxy does not enforce read-only methods. Check repository permissions independently. The older threat-model version is historical. |
| `editor/server.py`, `accounts.py`, `auth.py` | Python handles accounts and grants. Node handles live collaboration. Keep account storage, private review Git and member copies outside public builds. |
| `editor/review.py`, `sandbox.py`, `proposals.py` | Private YAML threads, locked copy registry and pinned submissions. Practice uses a shared sample with a 24-hour guest lifetime and a cap of 50. |
| `say/server.py`, `deploy/run-preview-say.sh` | Real queue `../osos-say/pending.jsonl`, scratch `site/_build/say-scratch/pending.jsonl`. A service file for 8140 does not imply a public form. |
| `tools/records.py`, `tools/osos_records/{core,threads,api}.py` | Markdown and YAML including `site/decisions.md` and `site/map/graph.yml`, schema and rules, optional private thread check. CLI defaults to diff, strict checks opt in. Writes lock and recheck originals. Person status relies on OSOS_MADE_BY. API template 8150 and unapplied Caddy snippet. HEAD archive → in-memory SQLite with blind filtering, GET health/kinds/records, author-authenticated POST previews only, real writes return 403. Static `/api/*.json` is separate. |
| `build-sites.sh`, `publish.sh`, `tools/promote_staging.sh` | Full build exchanges staging.new and staging under `site/_build`. Shell-only path mutates staging. Ordered hooks must pass. Docker `osos-pw` with host networking is a browser test tool, no automatic browser gate in publish. Publish stages all, scans text, commits and pushes before building. GitHub and some mirror failures are nonfatal. Shared lock, .build-ok and expected .build-run guard promotion. Promotion edits a copy for live flags, snapshots, flips `live` to `releases/<stamp>` behind html and variants, retains three. Page freeze can fail without blocking. |
| `deploy/backup.sh`, `backup/status.yml` under deploy | Last recorded 11 Dec, 529 MB, 27 repositories checked, unencrypted, offmachine false. Default local sibling `osos-backup`, three archives. Forge dump, platform bundle, editor local files, say and osos-private if present. Restore checks bundle HEAD, SQL presence and Git integrity. Daily 04:30 template. No demonstrated off-site recovery. |

The older local archive alone omits private review and external copies.
Verify manuscript tags and pending reviews explicitly. A successful Git
check alone cannot establish recovery. A failed build can leave the prior site
visible after source history has already been pushed.

## 2. Target and contracts

```mermaid
flowchart TB
  Reader --> Static[Released HTML, feeds, PDF and search]
  Reader -->|sign up| Account[Accounts and grants]
  Account --> Workspace[Workspace and review]
  Agent[Scoped AI identity] -->|draft only| Workspace
  Workspace --> Private[(Private Git, threads and inbox)]
  Private --> Human{Authorized person checks exact revision}
  Human -->|return with reason| Workspace
  Human -->|approved public fields| Core[Records core and clean candidate Git]
  Core --> Build[Isolated build and privacy checks]
  Build --> Gate{Person approves manifest}
  Gate -->|maintainer releases| Static
  Gate -->|clean history only| Forge[Public Forgejo]
  Private --> Backup[Encrypted independent recovery]
  Core --> Backup
  Forge --> Backup
```

### Ownership and boundaries

* **Edge and accounts.** Move the origin to a dedicated rented Linux VM
  (trial budget 4 vCPU, 8 GiB, 100 GB, measure before committing). Keep Caddy
  443 and existing paths. Bind backends locally, firewall the rest, administer via
  a private network. No tunnel back to the home checkout. Put preview on a
  separate origin with fake accounts, queues and WebSocket server. Keep Python
  and use one local SQLite database at `/var/lib/osos/private/accounts.db` for
  atomic single-use invitation redemption, opaque account ID, per-project pen,
  scoped roles, session hashes and recovery codes. No email requirement.
  Remove implicit local author. Require secure HttpOnly cookies, origin and CSRF
  checks, expiry and revocation on HTTP and active sockets. Preserve open sign-up and rate limits. Shared project access remains explicit.
* **Repositories.** Keep Forgejo for browsing and mirrors. The catalog binds
  slug to repository, path, language and owner (C5). A shared repo is safe only
  within one visibility boundary. Keep private drafts in separate repos under
  `/var/lib/osos/private/papers/`. Export approved paths into clean public commits
  with pen credit, never merge private ancestry. Protect main and version tags.
  Keep a fork that starts a new project distinct from a copy sent back for review.
  Withhold WLF history, feeds and PDF pending a separate decision and audit.
* **Workspace and threads.** Retain 8130 and 8131. Server checks project, role
  and copy owner on every read, diff, write and join. A live buffer becomes durable
  only after a Git save acknowledgement. Flush before switching or submitting.
  One writer per project serializes saves and decisions. Keep YAML threads in
  private review Git, separate from manuscript history. Each revision preserves
  base, submitted head, paragraph keys, evidence, AI assistance and audience.
  C2 stores slug, language, version, anchor, quote and context privately.
  Missing or ambiguous matches go to “Lost its place”. No automatic translation
  of anchors. Practice gets disposable storage outside every real grant and backup.
* **Decision protocol.** Submit an operation ID, expected manuscript and thread
  revisions, selected hunks and reason. Verify the person's grant and exact text,
  return 409 on drift. Journal intent privately before changing Git. Include the
  operation ID in each private commit, finish thread and credit writes, then mark
  complete. On restart reconcile unfinished IDs before taking more decisions.
  Retry returns the prior result. Only completed operations emit events. Declined
  hunks earn no accepted credit. Mixed claims stay pending for a person.
* **Records and API.** Keep Git authoritative and schema/rules in one core.
  Authorized people promote selected claims with sources or result links, or
  proof-needed checks with a settlement test. No public change-request kind.
  Run strict validation. Rebuild public indexes from the approved release commit,
  never a moving HEAD. Keep 8150 private until GET output matches public fixtures.
  Separate internal commands from public reads. Drop author-invite bearer reuse.
  Expose C1 from one workspace hook with schema version, slug, version, approved
  counts, life, tab and action URLs. No thread words or private counts. The C3
  paper-bar gets personal actions only from uncached authorized editor responses.
  Preserve no-script reading. Current tabs distinguish absent feeds from zero.
  Reconcile L1's old hide-zero and Research routing language with the Papers door.
* **Reports and notifications.** Keep say closed publicly. For invited reports
  use a private SQLite queue under `/var/lib/osos/private/` with target revision,
  category, text, audience and receipt. Reuse the reader-report work when merged.
  Moderators triage, request evidence, reject with reason or send a redacted
  candidate to the project reviewer. Separate abuse and safety reports from
  scientific disagreement. Limit body size, per-account and global rates and
  queue depth. Stop intake on saturation. Allow appeal to a second person.
  A transactional outbox feeds an in-app inbox keyed by event and recipient.
  Recheck access on delivery and open. No quote in alerts, no external mail.
* **AI and people.** Issue each agent its own revocable project-scoped draft
  identity with model, budget and expiry. Treat documents as untrusted input.
  No shell on production, private review export, deployment keys, moderation,
  reveal, approval or self-review. An environment variable is inadequate proof
  of personhood in a shared shell. Require a separate human session and fresh
  confirmation bound to the diff digest. Record proposer, tool, reviewer and
  reason separately. Carry “AI draft, not reviewed by a person” and model through
  summaries, diffs, PDF and search until human review. Keep provenance afterward
  and review status independent (C7). Exclude internal IDs from public copy.
* **Build and release.** Use ephemeral rootless containers on a separate builder
  with pinned dependencies, no production mounts, credentials, Docker socket or
  network for submitted code. A trusted runner checks the candidate tree, all
  outgoing history and metadata, then builds a full staging tree. Apply live
  omissions before link, privacy and browser checks. Inspect extracted PDF text,
  metadata, images, search, snapshots and public Git separately. Missing scanner,
  unreadable artifact or uncertain blind match blocks release. Bind approval to
  source SHAs, tool versions and SHA-256 file manifest. Promote those exact bytes
  under the lock. Retain prior release for rollback. Track mirror status and retry
  by digest. Never describe Git and site publication as one atomic operation.
  Keep C6 hook order and scoped styles, C9 video allow-list and C11 handoff.
  Claude coordinates release after human decisions. READY confers no authority.
* **Reading, versions and discovery.** Generate Chromium print PDFs from the
  same tagged HTML and C2 map, with embedded Farsi fonts, version, date, license
  and review line. Archive HTML, PDF, checksums and compare links by immutable
  `paper/<slug>/v<N>`. Keep the prior URL on correction with a supersession note
  unless safety requires withdrawal. Build language-specific static search
  indexes from released Learn pages, questions, papers and approved issues only.
  Normalize Arabic and Persian letter variants and spacing for matching while
  preserving display text. Rank exact titles first. Keep original question URLs,
  per-paper answers and old fragments (C4, C10). Verify real language twins or
  state English only (C8). Test RTL, bidi numbers, keyboard, 375 and 1366 px
  with native readers. C12 mockups guide layout, never supply translated words.

### One process for science and for OSOS

A learner follows a question to a result, reports a missing source at a pinned
paragraph, and submits a corrected copy. An invited reviewer checks the evidence.
The author accepts one paragraph and returns another. A new version links the
approved check back to the question and Learn explanation. The inbox tells the
proposer which part changed and why.

For a platform issue the target is OSOS, release SHA, route or repository path,
line range and context digest. A Farsi reader can report a reversed comparison,
attach a reproduction and propose a patch against that SHA. The same private
thread, review and credit rules apply. Test the patch in isolation. A maintainer
reviews the diff and a Farsi reader checks the result. Link the approved problem,
decision, commit, test and release. Publish a redacted explanation in Learn.
Route security reports privately until fixed. Changes to approval rules require
a second person using the previous rules. A patch cannot authorize itself.

### Operations and threat model

| Failure or adversary | Control and recovery owner |
|---|---|
| Home address exposure, host loss, provider access | Operator moves DNS only after a parallel restore, closes the old ingress, checks public records and removes home dependencies. Historical DNS and prior clones cannot be recalled. Provider can see running data. Keep sensitive research outside this deployment. |
| Identity correlation by timing, Git, logs, style or blind aliases | Moderator reviews bilingual metadata, strips contact and exact activity times from public exports, keeps per-project aliases apart. Disable request logs and redact exception paths, query strings and headers. Warn that pen names cannot guarantee anonymity. |
| Stolen session, malicious contribution or agent | Separate Unix users for edge, editor, builder and release. Root-owned credential files outside Git, per-service reads only, short-lived scoped Git credentials through a helper, never command arguments. Operator revokes sessions, rotates keys, suspends writes and audits accepted hashes. |
| Harmful publication | Safety lead freezes mirrors, removes affected routes, historical snapshots, PDFs and indexes, requests downstream removal and records a content-free withdrawal. Apply deletion ledger before any restored site reconnects. A symlink rollback alone leaves copies. |
| Flood, disk exhaustion, stale sync or dead backend | External probe every five minutes for en/fa, Git version and signed-out editor. Local checks for socket join with fixtures, free space, queue age, certificate expiry, backup age and release digest. Alert operator after two failed probes, disk below 20%, oldest untriaged report over 48 h or backup over 36 h. Keep static reads available, fail writes explicitly. Store aggregate counters only. |
| Disk loss or malicious deletion | Operator quiesces writes, flushes buffers, snapshots Forge dump, platform and project refs, draft worktrees, review repos, identity mappings, queue databases via SQLite backup, release manifests and irreplaceable assets. Exclude practice, caches and sessions. Inventory required inputs and fail on omissions. Encrypt with GPG recipient before rclone upload to independent versioned storage with deletion denied to uploader. Keep recovery key offline with a named custodian. |

Target at most 24 h lost work and 8 h to restore, unproven until timed.
Keep seven daily and four weekly encrypted copies subject to deletion policy.
Verify local consistency before encryption and remote checksum before rotation.
Every month a second operator downloads into an isolated empty VM, decrypts,
checks inventory and Git refs, imports Forge at the recorded version, validates
SQLite and thread links, opens a synthetic private review under correct and
incorrect roles, rebuilds both languages and compares hashes. Invalidate old
sessions, replay withdrawals, record only date, duration and outcome. Never
restore over the sole good copy. Maintain a separately readable public archive
of safe releases with another custodian.

## 3. Gaps in order of impact

| Rank | Component and missing proof | Blocks |
|---|---|---|
| 1 | Recovery, monitoring and secrets lack a complete remote restore and independent alert | Trusting OSOS with the only draft |
| 2 | Hosting, Forge permissions and historic exports still risk identifying people | Widening the audience |
| 3 | Accounts, AI authority, guest separation and preview share trust boundaries | Independent reviewers and agents |
| 4 | Editor, threads and credit need crash, conflict and revocation tests on a real allow-listed project | Joint authorship |
| 5 | Records, API and moderation lack one reviewed path from private evidence to public facts | Safe issue resolution |
| 6 | Build, mirrors, PDF and history lack one approved immutable artifact set | Releasing corrections |
| 7 | Search, language parity and notifications need release and audience checks | Finding and following work |
| 8 | Platform patches need isolated execution, staffed intake and appeals | Wider participation |

## 4. Migration with stop tests

Planning allowances in euros, excluding labor and tax. Time is person-days
unless marked hours. Recurring costs are incremental monthly estimates, not
vendor quotes. These are the original work packages. SQLite accounts, paper versions, search and the pilot adapters have landed. The remaining work includes operational verification and approved rollout. Steps 1 and 2 are offline and implemented here. Keep new routes
off until their tests pass. On failure retain the previous reader, disable the
new writer and reconcile pending operations before retrying.

| Step | Change and cost | Test before proceeding | Must survive |
|---|---|---|---|
| 1 | Check backup evidence, 2 h, €0 | Reject stale, future, incomplete, unencrypted, local-only and mismatched restore counts | Existing backup and status untouched |
| 2 | Check static release, 2 h, €0 | Reject missing RTL, damaged feeds and mixed commits | No server, build or promotion required |
| 3 | Inventory state, split verification from decryption, rehearse remote restore, 2–4 d, €3–12/month | Remove a required thread from a fixture, fail recovery, then restore a complete remote copy within targets | Existing local copies and private grants |
| 4 | Audit public history, restrict risky repos, isolate preview and credentials, 2–4 d, €0 | Synthetic blind EN/FA labels blocked in history and logs, preview writes only scratch | Safe Git links, practice and public reading |
| 5 | Parallel VPS restore, monitoring and DNS cutover, 2–3 d, €15–40/month | Freeze writes, final sync, compare refs, simulate outage and alert. Roll back to static safe copy if unhealthy | TLS, URLs, no two writable origins |
| 6 | Migrate grants to SQLite, separate agent credentials, 3–5 d, €0 | Redeem twice concurrently, one success. Revoke active socket. Agent cannot accept even with spoofed fields | Pen names, project isolation, intentional session renewal |
| 7 | Pilot civic paper with journal and inbox, 4–7 d, €0 | Two editors race, kill between commits, replay, verify exact accepted words, one credit, lost anchors and discarded edits | Practice reset cannot erase real work |
| 8 | Private reports, moderation and reviewed records, 3–5 d, €0 | Reject flood, exercise appeal and denied inbox access, strict schema check and public projection comparison | No public writes, existing Q&A |
| 9 | Isolated build, human manifest approval, PDF and rollback, 4–7 d, €5–20/month | Poison a fixture PDF and fail before push. Compare tags, printed text, RTL and previous release after rollback | Snapshot links, films, legacy readers and C1 fallback |
| 10 | Search and platform contribution pilot, 3–5 d, €0 | Find both spellings in Farsi, submit an OSOS fix, verify sandbox and independent approval | No draft search hits or production access |
| 11 | Only after approval, limited platform intake with existing accounts, 3–6 d, €0 plus moderator time | Rehearse spam, safety removal and queue closure with two moderators | Anonymous reading, invitation-only paper grants |

Run from the checkout with Python 3 and the project's PyYAML dependency.

```sh
python3 tools/infra_check.py backup deploy/backup/status.yml
python3 tools/infra_check.py release site/_build/staging/html
python3 -B tests/test_infra_check.py
```

Each check exits 0 on passing evidence and 1 on failed checks. Use the operator's
fresh status and a stable HTML tree. The committed sample fails step 1 as expected.
Step 2 checks landing markup and graph, records, projects and Q&A arrays sharing
a commit. It also passed against existing staging on 18 Dec. Neither check proves
archive contents, HTTP availability, full translation, privacy or authorization.

## 5. Decisions for the author

| Decision | Recommended default |
|---|---|
| Who holds recovery keys and pays for continuity? | Name an operator and independent recovery custodian before real work. Budget €23–72/month including builder, storage and host. Require a witnessed drill. |
| Where to host and what risk to accept? | Approve a dedicated VPS and separate backup provider after reviewing jurisdiction, operator access and the threat model. Keep sensitive source data offline. |
| What about WLF and prior public history? | Restrict repository access pending audit. No new mirror, history link, editor pilot or PDF. Document residual exposure honestly. |
| Which paper, visibility and credit? | Keep the Open science paper as the sole open manuscript. Invited project members see submitted changes on open papers. Blind submissions limited to proposer and assigned decision maker, public credit “a reviewer” until consent. |
| Who decides contested claims and AI work? | Author decides ordinary changes. Independent human closes challenges to the author's own analysis. Require second review for policy changes. AI proposes only. |
| What becomes public? | Approved claims, checks, reasons and sanitized releases. Keep raw threads private. Review closed private reports for deletion after 30 days, explain backup expiry and allow safety removal immediately. Keep API static initially. |
| How to publish versions and languages? | Print the reading page first. Label English-only work honestly. Require native review of critical Farsi instructions before expansion. |
| Who can join and report? | Keep free registration. Choose reviewers and response times before opening additional report channels. No automatic shared editing or review rights. |
