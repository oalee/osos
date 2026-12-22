# V2 read experiment

This is the first slice of [strategy §4](../design/strategy.md). It reads a disposable mirror of the public record. The current reader and the existing Python write policies remain in charge. There is no public route, service unit, deployment hook or write endpoint.

## Run the checks

From the repository root with Python and the existing build dependencies, run the offline checks and static baseline.

```sh
python3 -B tests/test_v2_import.py
python3 -B tools/v2_import.py
python3 -B core/tests/benchmark.py
SQLX_OFFLINE=true cargo test --offline --manifest-path core/Cargo.toml
```

The last command needs a populated Cargo cache. SQLx uses runtime queries so the Rust unit tests need no database. For the integration check, use a Linux development host with Cargo, Docker, the PostgreSQL 17 image and cgroup v2.

```sh
python3 -B core/tests/benchmark.py --postgres
```

This opt-in run builds the release binary, creates a disposable `postgres:17` container on an ephemeral loopback port, applies the migration, loads the current checkout twice, and compares revision and event counts. It probes [database invariants](../../core/tests/invariants.sql) and all three HTTP routes before replacing the projection with the scale fixture. It stops both processes on exit. No existing database URL is used.

To inspect the import separately, use **only a fresh, isolated cluster**. The migration creates a cluster role. The snapshot transaction owns the whole public projection and withdraws missing rows. Never aim it at a shared writer or a live database. These commands assume `psql` already points at the throwaway cluster as owner.

```sh
psql -X -v ON_ERROR_STOP=1 -1 -f core/migrations/0001_core.sql
python3 -B tools/v2_import.py --sql | psql -X -v ON_ERROR_STOP=1
```

## Model and boundaries

The [migration](../../core/migrations/0001_core.sql) creates 17 tables in schema `v2`. Every table defaults to private and has row-level security enabled. The owner performs imports. A separate login inherits `osos_v2_reader`, which has SELECT policies on just seven tables. The binary checks active row security on every table for each connection and sets transactions read-only. Keep the login free of other memberships and privileges. Owners and administrators remain trusted.

| Tables | Contract |
|---|---|
| `person`, `credential`, `session`, `"grant"` | Human or AI identity, optional model, separate private verifiers, expiring sessions and scoped roles. A composite foreign key binds grant kind to the stored identity. A check limits AI roles to draft and review. Only public identity fields are readable. |
| `item`, `item_text`, `link` | Stable scoped key, kind, placement level, status, current revision, one title and summary per language, directed typed edges with state and attribution. Both endpoints must be public. |
| `revision`, `event` | Append-only snapshots and audit events. Statement triggers reject updates, deletes and truncation. The current pointer must belong to that item. Provenance includes `made_by`, `on_behalf_of` and `checked_by`. A checker must be human. Only revision metadata with public item and actors can be read. Raw snapshots and events stay closed. |
| `paper`, `version`, `block` | Project, paper, Git tag and peeled commit, stable paragraph anchors. Paper text stays in Git. Versions require a visible paper and project. Blocks stay closed. |
| `proposal`, `review`, `note` | A change against an exact item revision, optionally a paper block, plus reviews and item notes. Closed. |
| `decision`, `assessment` | A human editorial verdict with reason per proposal, separately recorded evidence verdicts per claim revision. Both stay closed. Acceptance never changes evidence. |

The closed tables reserve the model. There is no proposal writer here. Before adding one, verify live grants, bind operation keys to actor and exact request, check expected revisions and commit pointer, decision, credit, pending event and retry receipt atomically. Claim-kind validation also belongs at that boundary.

## Snapshot semantics

[The importer](../../tools/v2_import.py) reuses the records loader, the public record gate, graph placements, idea wording, problem decisions, public pens and paper catalogue. It copies selected card fields and explicit English and Farsi text. It omits issue records, hidden or withheld rows, test accounts, blind projects, excluded study material and orphan links. It takes no account data, manuscript bodies, profile bios, raw YAML, private reviews or inferred human approvals. The civic paper has a public AI notice in its draft field. Only that matching notice is exempt from the draft flag. A clean, reviewed source checkout is required. Flags and field selection cannot vet arbitrary prose.

Project keys have the form `project/osos`. Problem pages use `problem/<slug>` to match graph placements. Other scoped record keys are preserved. Proposed addresses keep their state and model. A rejection takes precedence over suggested addresses. Only tags matching `paper/<allowed-slug>/vN` are peeled. A shallow checkout without tags has no version history to import.

The [transaction](../../core/import.sql) takes a writer lock, reads CSV-escaped JSON via COPY, compares each card to its head, and appends one revision and import event only on change. Reverting to earlier text creates a fresh revision. The history starts at import time. Links and tags are separate current projections. Removing a card hides its history from the reader. Old snapshots remain owner-only data in the disposable cluster, so discard that cluster after testing.

## HTTP contract

The binary reads `V2_DATABASE_URL` for the reader login and binds only to IPv4 loopback on `V2_PORT` (default 8182). It accepts a numeric port only. Missing and private keys both give 404.

* `GET /v2/items?kind=idea&level=world&part=problem%2Ftaking-part-between-elections` returns up to 50 English cards in bytewise ID order. Use the returned `next` as `after` with the same filters. Each filter is optional. Levels are `world`, `open-science` or `project`. Part selects a direct parent, project or subject through part-of, addresses, works-on, asked-about, asks-about, reports-on or serves. It includes proposed links. No transitive roll-up is implied.
* `GET /v2/items/osos%2FI-003` returns the item, available texts, incoming and outgoing links, revision metadata and Git versions in one statement. Slashes can also be literal. The binary parses commit IDs with gix.
* `GET /v2/people/maintainer` returns the public pen ID, display name, kind and optional model.

## Comparison

[The benchmark](../../core/tests/benchmark.py) takes 30,000 rows from [the scale fixture](../../tests/benchmark_scale_live.py), adds stable keys, rotating levels and direct parent links, and uses the existing items JSON serializer. One process parses and sorts the array once. It then filters warm in-memory rows in Python. The other path fetches and decodes the same page over persistent loopback HTTP. Each case warms once, checks complete row and cursor equality, and times 100 answers. The four cases cover kind, kind with level, both with part, and a late cursor.

Report parse and sort separately, then median and p95 milliseconds, peak resident memory per reader process and current PostgreSQL container memory including cache. Fixture generation is outside the timings. This compares local answers, excluding static transfer and rendering. It does not measure a browser, a cold network request or concurrent traffic. Keep the existing reader until the measured comparison passes.
