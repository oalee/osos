# Starting a project · J11

`features.project_start` is off. The English contribution door and signed-in account link to `/account/projects/` only with the flag enabled. The editor checks the same flag on every request. Rebuild the contribution pages with the matching configuration. Existing paper copies, forks, collaborative roots and WLF permissions stay unchanged.

## Private first look

The form follows the eight numbered questions on the public template. A title is enough to save a private draft. Before sending, answer all eight, using “I don’t know” where necessary. Preview shows the account pen name, test status and any AI model the member names. Sending requires agreement to credit and CC BY 4.0. No request field chooses an owner, grant or repository path.

A different signed-in person with the site-wide author grant decides one proposal at a time with a reason. The member sees the outcome through Your contributions. Returning it reopens the draft for the member alone. The proposer can reply privately on resubmission. Declining closes the proposal. Accepting creates a private project page and a fresh Git repository with one root commit on main. The member receives the scoped maintainer grant and can download that initial Git bundle. Publication and external hosting remain separate author decisions.

## Storage and recovery

Use the existing stopped-snapshot account upgrade before enabling. It adds `project_starts` and an owner index. Include the private accounts database and `started-projects` under the private review directory in a consistent backup. The database binds the accepted slug to the member, the scoped role is `project:<slug>`, and the repository directory is the slug. Only the approved page and README enter Git. Replies, reasons, session data and receipt identifiers stay out of the history and download. A successful account deletion removes editable drafts and grants. Submitted decisions and existing Git history remain.

The accounts write transaction checks the active session, role, owner and revision. A held ticket precedes creation. Creation uses an isolated directory and verifies the bundle before renaming the directory into place. A failed operation rolls back the database transaction. If the process stops after rename, retry acceptance with the same ticket and unchanged files. Treat a mismatched directory as a recovery case. Inspect it privately before retrying and never overwrite its history. Switching the feature off hides the route and preserves the records.

Draft creation and storage share the [open sign-up limits](security-open-signup.md). At most 12 editable drafts and one pending first look per account. Every submission counts toward the shared daily and held-item limits. Inputs are bounded to 100 characters for titles, 420 per answer, 60 for the model and 700 for private notes and reasons. Privacy checks run on send and again before acceptance.

## Offline rehearsal

Run `python3 -B tests/test_project_start.py` and `python3 -B tests/test_opening_plan.py`. The rehearsal uses a temporary in-memory configuration, synthetic sessions and SQLite. The real Git case runs when the sibling directory `osos-scratch-projstart` exists and is writable. It uses a self-cleaning directory there. No listener or live account database is required.

## Decisions for the author

- Confirm the first-look reviewers, storage budget, backup coverage and response capacity before enabling.
- Confirm credit, licence, retention and takedown rules, including what happens if a maintainer leaves.
- Choose whether to release each project and where to host its Git remote. This pilot creates no remote and incurs no hosting charge.

## Projects built on an idea or problem

With `project_start` on, the English item build writes `api/project-sources.json` from public ideas and problems. A unique title supplies a readable link to the form. The editor resolves it in the current release under `OSOS_NOTE_PUBLIC`. The first draft pins the public title, credit and address. Later saves preserve them. Sending and acceptance recheck all three. If the source changes, start again with its current credit.

The project page and README retain the source. Acceptance alone stays private. When a person releases the generated project page at `/en/projects/<name>/`, stage that page before the item build. The build looks for matching source credit in those public pages. It never opens a private project repository or account database. Remove the released page and rebuild to withdraw the reverse link.

Run `python3 -B tests/test_fork_tree.py` for the offline account, public list and item fixtures.
