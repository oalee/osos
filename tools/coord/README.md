# OSOS draft queue

The queue is private. Keep it beside the checkout in `../osos-coordination/tasks/`
with the shared `COMMON.md` and one UTF-8 Markdown file per task. Keep task
descriptions, logs, bundles and builder state out of the site and repository.

## Prepare a draft

For example, save this as `tasks/PAPER-EXAMPLE.md` only when assigning the work.

```markdown
---
id: PAPER-EXAMPLE
goal: Add an offline check for the paper title
files: [tests/test_paper_title.py]
done-when: ["python3 -B tests/test_paper_title.py passes against a fixture"]
owner: codex
effort: high
status: open
depends: []
---
Use a local English paper fixture. Explain which missing title the test catches.
```

Use uppercase IDs with digits, underscores, plus signs or hyphens. The filename
must match. List literal repository paths or directories, one top-level status
line, and a list of prerequisite IDs. Use medium, high or xhigh effort.
Codex owns papers and landing video. Claude owns main and coordinates releases
outside this queue. Use the actual assignee for delegated drafts. Keep edits to
the queue with trusted maintainers. Avoid overlapping scopes.

## Run by hand

From a checkout with these scripts, run the offline suite first.

```sh
python3 -B tests/test_coord.py
```

The tests use fake CLIs on PATH and memory-backed files. They inspect Git and
Bubblewrap arguments without mounting namespaces or changing shared Git state.
For live dispatch use a trusted Linux builder with Python 3, PyYAML, Git, native
CLI executables on PATH and /usr/bin/bwrap with nested sandbox support. Use a
dedicated private `../osos-coordination/builder-home` prepared for the two model
clients only. Do not copy a production home. Keep Git credentials, signing keys,
hooks, plugins and service access out. Check that the host allows sibling
worktrees, scratch directories and Git writes. Verify isolation on a disposable
host before enabling model usage. Leave the switch unset until approved.

Run one task **or** drain eligible work once. The default is four concurrent jobs.

```sh
OSOS_COORD_RUN=1 tools/coord/run-task.sh PAPER-EXAMPLE
OSOS_COORD_RUN=1 tools/coord/coordinator.sh -j 2
```

A batch lock prevents overlapping coordinators. Both commands claim each task
with a nonblocking file lock and recheck the inputs before starting. Only open
tasks run. A dependency must be ready or reviewed. Missing or cyclic prerequisites
cannot start. Dependencies impose order only. Each new branch starts from the
current main commit. Integrate required code separately before opening dependent
work that needs those changes.

A claim changes open to running. The builder works in `osos-codex-<lowercase-id>`
on `codex/<lowercase-id>`. A failed or interrupted run leaves its checkout for
inspection. No branch or bundle is reused. Logs append to `logs/<ID>.log`.
The runner records milestones in CODEX.md and a batch or manual summary in CLAUDE.md.

Claude-owned work uses `claude -p --verbose --output-format stream-json`.
Only a positive failure exit and a rejected
[rate limit event](https://code.claude.com/docs/en/agent-sdk/typescript#sdkratelimitevent)
on stdout without a success result trigger one Codex attempt in the same checkout.
The [CLI changelog](https://code.claude.com/docs/en/changelog) documents headless
events. Warnings, stderr text, missing binaries and other failures block the task.
A successful fallback becomes `done-by-codex-needs-review`. The original owner
checks the draft before changing it to reviewed. Ordinary successful drafts
become ready. Both require the builder's acceptance report, scoped changes,
a clean Git diff check and a verified bundle. Review the actual tests in the
log. A model's report alone cannot authorize integration or release.

On a failed Codex run with a limit diagnostic, the runner blocks the task and
writes `../osos-coordination/CODEX-LIMIT`. Already running jobs can finish.
No further dispatch occurs until the operator confirms capacity and clears that
marker. Check blocked or stranded running tasks against both logs, checkout,
branch and bundle. Confirm ownership and arrange a new ID for a fresh attempt.
Never reset another worker's checkout.

## Boundaries

The runner rejects release and service requests in the shared rules, task
metadata and body before creating a worktree. The exact common prohibition is
exempt. Use plain build instructions since even incidental references can block.
The outer Bubblewrap namespace hides shared Git, the queue, the host service
bus and other checkouts. The two add-dir paths expose an empty Git directory
and a private directory with read-only protocol and log mounts. The builder
cannot use the host Git executables, release scripts or deploy tree.
Only the runner stages scoped files, commits on the expected branch and creates
`<ID>.bundle`. Scratch space is created exclusively and removed on exit.

The model clients need network access. The outer namespace shares the host
network. Shell isolation relies on Codex workspace-write and Claude's sandbox.
Use a dedicated builder with provider-only egress and no access to production
or local editor endpoints. Treat queue authors, builder programs and their
dedicated home as trusted. Do not run untrusted submissions through this queue.

## Decisions for the author

- **Model usage stays off.** Approve capacity, spending limits and an isolated
  builder before setting `OSOS_COORD_RUN=1`. No client runs in the offline suite.
- **Scheduling stays off.** The proposed user units in [systemd](systemd/)
  run a one-shot batch ten minutes after startup and then thirty minutes after
  each completion. They assume the integrated checkout at `%h/claude/osos`.
  Review paths, budget, concurrency and the first manual handoff before approving
  any installation or changing the service's disabled switch. No timer is installed.
