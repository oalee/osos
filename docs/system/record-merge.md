# Merging and splitting records

AI draft, not reviewed by a person.

The **Merge or split** link under **More** opens a private proposal in English. It uses the existing account session and For you. No similarity or ranking signal takes part in a decision. A merge keeps the wording of the chosen record. A split keeps the original as a readable parent.

## Opening the pilot

Leave `features.record_merge` false. Before enabling it, use the stopped account upgrade and include `record_changes`, `record_routes` and `moved_follows` in the same backup as intake, follows, discussion, credit and versions. Use the reviewed [record catalogue and ownership configuration](record-edit.md). Enrol only public English records with stable reader addresses. Exclude WLF, its aliases, private and blind work. The switch controls intake and decisions. Reviewed history and permanent redirects survive closing intake.

Run `python3 -B tests/test_record_merge.py` and `python3 -B tests/e2e_rehearse.py record_merge`. The rehearsal uses invented people, an in-memory database and the RECORD-LINK column contract. Rehearse again with the integrated link and watch features before opening.

## What changes

* A member chooses a record of the same kind to keep and explains why. Each side gives explicit consent with a reason. The second decision checks both grants, addresses and exact wording again. A refusal closes the request. The proposer can take back a pending request. A steward can represent an unmaintained side. A split always needs a maintainer. With adoption enabled, decisions use the current care roster. Otherwise they use the enrolled maintainers or project leads.
* A member names two to five parts and assigns each sentence number once. Numbering follows summary, body and needs, with boundaries at line breaks and sentence punctuation. A child gets its own title, body and readable address. The maintainer chooses the destination of each accepted link. Blank choices and undecided links remain on the parent. The parent closes to new links.
* Acceptance writes the version history in the same transaction as the private routes, subscriptions and link changes. Discussion keeps the original thread numbers and moderation state. Duplicate follows collapse. The older editor inbox pilot stays separate. Project membership, grants, manuscript rights and repositories never move.
* RECORD-LINK should check `record_merge.linkable(db, key)` at both ends on creation, including after intake closes. Moves update source or target and increment revision while preserving the original endpoints. Show “From the merged record” when an original endpoint redirects. RECORD-WATCH should follow updates to the canonical subscription URL. Preserve the kept subscription when both exist.

## Release review

On a stopped review copy, `record_merge.release_candidate(db, number)` returns the catalogue entries through one accepted proposal. Inspect every version and reason, check address collisions, then take the reviewed entries together into `site/record-versions.json` through the usual human release process. Include the reviewed link projection in the same release. Never export the proposal plan, account keys, tickets or raw intake. A new child retains its parent's writer credit. Enrol its maintainers separately.

A keeper version carries the old title in `merged` and the public slug in `origin`. The old version history remains under its original key with a final `redirect`. A parent snapshot has `children` and each child starts with `parent`. Rebuild English item and project details, list projections and the item reader index. Check each old address, both histories and each child's parent link. The static pages use canonical links and immediate redirects. The indexed item reader returns HTTP 301. No server configuration changes are included.

## Decisions for the author

Choose the enrolled records, confirm their maintainers and independent stewards, and review public credit and reasons. Confirm the new addresses and ownership of split projects. Check the combined release on a disposable restore before enabling the pilot. Keep the switch off until then.
