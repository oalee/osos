# Record text proposals

AI draft, not reviewed by a person.

The English detail pages for ideas, problems, questions and projects read reviewed snapshots from `site/record-versions.json`. The catalogue starts empty. History, comparisons and credit on those pages remain readable when intake is off. Only an explicitly enrolled record gets a proposal link.

## Enrolment and review

Use the stopped account database upgrade before enabling `features.record_proposals`. It adds `record_versions`, `record_proposals` and an index. Keep the private database and its intake ledger together in backups. No new server or listener is needed.

Give a record a stable, human-readable address. This example shows an invented initial entry in the public catalogue.

```json
{
  "river-levels": {
    "kind": "idea",
    "url": "/en/ideas/river-levels/",
    "writer": "Alder",
    "created": "2026-12-20T12:00:00+00:00",
    "versions": [
      {"parts": {"title": "River levels", "summary": "Check the gauge.", "body": "Walk to the bridge.", "needs": "A notebook"}}
    ]
  }
}
```

Use the original creation time with its time zone. Match the canonical English address and the existing public text. Never enrol blind material, WLF or aliases of either. In the account configuration, `record_owners` maps the same slug to a private `author` account key and optional `maintainers` array. The static build checks enrolment but emits only the public slug. Projects use the current lead grants on the project scope for decisions. A project writer can edit directly only while also a lead.

The first author has seven days from creation to save directly. Thereafter everyone proposes. The first proposal waits for a human first look. Until screened, further proposals also wait. The shared rolling intake limits and queue capacity apply. Each send, including another round, spends one of five first-week submissions until the first accepted record part.

For you links to numbered proposals under `/account/records/`. Only the proposer and current maintainers can read a proposal. Reviewers choose a decision and give a reason for each part. Returned parts go back together when all open parts have a decision. A new round keeps the same number. Only the sole maintainer can accept their own proposal. Each acceptance creates a version. If that part has changed in the meantime, request a revision or decline it.

## Release boundary

Acceptance changes the private history immediately. For release review, select only the ordered `snapshot` values from `record_versions` for the chosen record through the approved version. Check the credited names, text and reasons before extending the matching Git catalogue entry. Leave the proposal rows, intake, grants and declined wording private. The public build never reads the database. A changed released prefix blocks further decisions. Restore the matching reviewed prefix before retrying. Switching intake off keeps the journal.

## Offline verification

Run `python3 -B tests/test_record_edit.py` and `python3 -B tests/e2e_rehearse.py record_edit`. The optional browser rehearsal checks keyboard navigation and page width at 375 and 1366 in both themes. English interface strings awaiting translation are listed in `editor/record-edit-waits-for-farsi.json`.

## Decisions for the author

Choose the first records, confirm their original authors and leads, and review their starting snapshots before enabling the switch. Decide which accepted versions to release through the ordinary publication review.
