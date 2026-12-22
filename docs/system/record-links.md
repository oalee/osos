# Link proposals

AI draft, not reviewed by a person.

The repository keeps `features.record_links` off. The switch opens the English account route, proposals, review, live summaries and withdrawals. It grants no editing access. Use the existing stopped account upgrade and include `record_links` with `intake` in backups. Rebuild the English detail pages and their assets with the same configuration. There is no separate service.

## Addresses and authority

Use the reviewed RECORD-EDIT catalogue and its private ownership configuration. Choose distinct public slugs and reserve the prefix `paper-` for released papers. Do not enrol aliases, test records, private or blind material, WLF or related records. Project authority comes from the current project leads. RECORD-MAINTAIN supplies current maintainers when adoption is open. Supply the topic on each enrolled record in that case. A merged address or split parent stays closed to new links.

Papers must have an eligible released manuscript and a matching English title and URL in the pinned `follow_release_api` papers catalogue. Use the scoped author or maintainer grant on that manuscript. Only FORK-TREE supplies the separate “Built on” credit. A project can propose a “Works on” link independently.

## What readers see

On the source, open More and choose Propose a link. Search for a title or paste the English address. The form only offers valid directions. Any active member can propose with a reason and a place to check. Shared intake limits apply alongside a permanent cap of five undecided links. A human maintainer on the target screens the first submission. Until a first look passes, new submissions also wait privately.

For you opens a proposal for the sender and the current target maintainers. After screening, the source shows a claim and its maintainers can also open it. Only a target maintainer decides, with a reason. Self-acceptance is possible only for a sole maintainer and is labelled. Acceptance puts the link and evidence on both records. Either maintainer team can withdraw with a reason. The proposer can take back an undecided claim. Withdrawn links leave the active counts. History retains the decision and withdrawal. A declined claim never appears on its target. Work refused at first look stays private.

The public account page at `/account/links/?record=<public-slug>` works without scripts. A script on enrolled English pages requests the signed-out summary for each enrolled detail page. Each group links to its count and shows up to three examples. Lists contain up to 25 entries per page.

## Release and rollback

The public build never reads accounts. To keep accepted links readable with intake closed, have a person check the current nonremoved, accepted rows against both records and review the public evidence. Keep only the following fields in `site/record-links.json`. The time is in Unix seconds. This example uses invented records.

```json
[{"source":"rain-gauges","target":"missing-rainfall","relation":"addresses","why":"The gauges cover the missing weeks.","location":"Result two","accepted":1797800000}]
```

The other relations are `partly-addresses`, `works-on`, `asked-about` and `reports-on`. Reconcile withdrawals and moves before each release. Closed builds use this snapshot to generate both directions and counted pages under `/en/links/`. With the switch open, the account journal supplies current lists and history. Closing the route preserves the journal privately. Confirm a matching snapshot before switching modes.

Run `python3 -B tests/test_record_links.py` and `python3 -B tests/e2e_rehearse.py record_links` with fixtures.

## Decisions for the author

Choose the records and paper reviewers, confirm screening capacity and agree on public pen names, evidence, reasons and retention after withdrawal. Review the initial snapshot and the policy allowing members to suggest a link from someone else’s record. Keep the switch off pending these decisions.
