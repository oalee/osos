# Maintaining an English record

AI draft, not reviewed by a person.

Keep `features.record_adopt` off. Run the existing stopped account upgrade before a pilot. It adds the care history, adoption window, proposal clock, merge queue references and paper credit table. Back up these tables with accounts and intake. Disabling the switch hides the route and controls and preserves the journal. No service, timer, port or external delivery is required.

## Enrolment

Use RECORD-EDIT’s reviewed `site/record-versions.json` catalogue. Without that catalogue there are no eligible records. In the private configuration, `record_owners[slug]` has the original `author` account key, a public `topic` slug and optionally up to two initial `maintainers`. Never enrol WLF, its aliases, private records or blind material. Project records use their canonical project slug and existing project lead grants. Naming, stepping back or adopting changes only that project's scoped lead grants. The author shown on the record always comes from the released version.

The English detail build reads the switch and enrolment to add More. A reviewed `maintained: false` snapshot on the enrolment adds the vacancy notice. The build never opens accounts. The link opens the uncached public `/account/maintain/?record=<slug>` page for the current state, adoption window and recent history. Reasons on this page are public. Use the existing privacy checks. New English strings are in `editor/record-maintain-waits-for-farsi.json`.

A step back removes the person taking the action. The last departure leaves a vacancy. A proposal waiting for review for 30 days vacates the whole team. A new adopter has 30 days to answer inherited work. An eligible person has at least one credited proposal part anywhere, including eligible public papers. First look alone gives no credit. Former maintainers can answer or object during the seven days. Without an objection the rule takes effect at the deadline. After an objection an independent steward must decide with a reason. Account removal or loss of eligibility invalidates an outstanding request. Deadlines are evaluated on access inside the account write transaction.

## Integration notes

Use the following calls in `editor/record_maintain.py` when the switch is on. Keep the existing proposal page, private rounds and version journal in RECORD-EDIT. These calls are integration points for that separate branch. Keep both switches closed until wired and rehearsed together.

* Resolve the public slug through the same reviewed catalogue. In the record screen and inbox use `maintainers(db, cfg, key, error)` for the current account set. Use `accounts.connect(write=True)` even for deadline checks. SCALE-LIVE takes only `projection(db, cfg, key, error)["maintained"]`.
* Call `sync_credit(store, actor)` before opening the write transaction to project completed account credits from allowed paper journals. The maintenance page already does this. A record acceptance sets the existing intake state to `credited`.
* Pass `record_cfg=store.cfg` to `contributions.admit` for `record` proposals, `new-record`, `record-link` and `merge`. Keep the competing RECORD-EDIT first-week branch only as fallback when maintenance is off. OPEN-SIGNUP supplies the rolling daily, queue and site limits. A first look is required per kind, including repeated attempts until screened. New accounts can send three records, up to NEW_DAILY proposals and links per kind and have one open merge or adoption until day seven or their first accepted proposal. Use `merge_status(db, ticket, contested=True)` or `closed=True` inside the future merge transaction.
* In the proposal transaction call `track(db, cfg, key, number, ticket, state, error, fix=None)` on each submission and review transition. Backfill outstanding work with its original last activity in Unix seconds via `touched=` before rollout. Only a trusted human screening the exact revision may classify the whole change as `typo` or `dead-link`. Never copy a sender's classification. Mixed or uncertain changes wait. Returned work waits on the sender and leaves the clock until resubmitted.
* Use `topic_queue(db, cfg, topic, actor, session, error)` for small fixes or add `first_look=True` for screening. The maintenance page offers one link at a time. Use `authorize(db, cfg, key, number, actor, session, error)` before showing a queue proposal and again before deciding the same revision. Only screening operations pass `first_look=True`. This check grants no authority over other proposals. Keep the existing revision, text, reason and privacy checks. Never grant a queue reviewer the maintainer role.
* After refreshing, overlay `status(db, key, number) == "undecided"` as **Not decided** in the proposal page and inbox. Suppress ordinary decisions until the proposer uses `reopen(db, cfg, key, number, actor, session, error)`. The maintenance page also offers this action. After 90 days untouched while unmaintained, a held submission frees its first-look slot and reclaims one on reopening. Its original number and text stay with RECORD-EDIT.

Run `python3 -B tests/test_record_maintain.py` and `python3 -B tests/e2e_rehearse.py record_maintain`. The rehearsal uses invented people and an in-memory database. Its browser mode exercises keyboard focus at 375 and 1366 pixels in both themes.

## Decisions for the author

* Confirm the initial records, public history and reasons, project lead handover and the people who will screen minor changes before enabling the pilot.
* Confirm steward coverage. The default uses the site author grant. Set `record_stewards` to explicit human accounts for independent decisions, particularly when the author is involved.
* Set `record_steward_limit` after measuring capacity. The draft uses OPEN-SIGNUP's queue capacity and halves new-account caps above it, with a minimum of one. The count combines contested adoptions and merges, open safety cases and held reports.
