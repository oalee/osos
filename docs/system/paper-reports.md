# Paper reviews and reproduction reports

AI draft, not reviewed by a person.

Run `python3 -B tests/test_cj1718.py` offline. The fixtures use an in-memory
CJ-P1 ledger, synthetic accounts, a synthetic privacy list and public recipes.
There is no release job.

## Pilot boundaries

The editor requires `features.journeys`, `inbox` and `paper_reports`.
Reviewers also need `inbox_invited`. The invitations are existing paper grants.
The private forms at `/account/#reviews` and `/account/#results` post to
`/account/reports/`. They use the current human session and paper grant.
Each answer must give a same-paper change link or a reason. Every save
invalidates older approval forms. Reviewers can change credit until the author
approves that revision for the release candidate. Any later change needs a
new human review before release. WLF and blind papers are excluded.

The report form uses `/say?note` and `/say?status`. It also requires the usual
reader reports, reading tree, promise, withdrawal, pause and privacy gates,
`journeys` and `paper_reports` in chipin.yml and `reproduce` in the site's
note kinds. Keep the editor and say on the same private queue directory.
The first enabled use adds sheets and reproductions to journeys.sqlite.
Only receipt digests are retained. The form accepts a single aggregate
number or SHA-256 checksum. A failed run can omit the output. There is no
upload or execution. A different outcome requires a paper author to write
the public error. A failed run creates a private instructions task.

## Approved inputs

`OSOS_REPORT_CATALOG` selects a reviewed JSON file shared by the services and
builder. Leave it unset by default. Use immutable version numbers and stable
public result fragments. A synthetic example follows.

```json
{
  "sample": {
    "public": true,
    "versions": {"2": ["The estimate is reliable"]},
    "results": {
      "estimate": {
        "statement": "The estimate is twelve.",
        "tier": "public aggregate",
        "code": "/en/projects/sample/",
        "command": "run estimate",
        "expected": "12",
        "duration": "2 min"
      }
    }
  }
}
```

On an isolated private fixture, pass the open CJ-P1 ledger connection to
`say.paper_reports.projection(db)`. Review its JSON output and the exact
numbered versions, links and result statements before accepting a snapshot.
Only that approved JSON goes to the static builder via `OSOS_APPROVED_REPORTS`.
The Versions and Results hooks never read the ledger. Unset the snapshot
to omit all reports from a fresh build. Approval does not publish anything.

## Decisions for the author

Keep the switches off and the two inputs unset. Choose eligible public
versions, main claims, aggregate recipes, invited reviewers and paper
authors. Agree on retention, the approval cutoff for credit changes and
who checks the public wording and snapshot before release. The screening
rules are conservative and cannot identify every disclosure written as prose.
No payment or external service is required.
