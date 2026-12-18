# Paper results and private reader reports

AI draft (Codex), not reviewed by a person. The Farsi copy is also an AI draft.

## Reviewing an accepted change

Use the private change YAML file saved by the editor and the claim's position in the request, starting at 1. Keep the preview in a private terminal. Only the open science paper is enabled for promotion.

```sh
python3 tools/claims_promote.py "$CHANGE_FILE" 1
```

The command reads the change and its sibling suggestion files, checks the paper, the pinned submission and the accepted wording, and previews one diff. A changed paragraph number refers to its order in the submission. No quote, name or thread key is copied. A stable key prevents a repeated import. The private word list is required.

* For a source, use an existing work key or HTTPS link. For a written citation without a link, supply a verified link with `--url`.
* For a result, name its exact statement or study key. A missing, withdrawn or disputed finding cannot back a new claim.
* For a claim that needs proof, supply `--settle` if the request left out what would show it. The public register is `site/projects/open-science-civic-tech/checks.yml`. It uses the project record for validation because checks have no separate record kind.

A person reviews the source, wording, privacy and diff. Only a person with `OSOS_MADE_BY=person` in their own shell can repeat the command with `--write`. This uses the records core to check the candidate and commit changed files. No editor decision changes. An AI must never set that variable or run the write step.

## Results and C1

The hook runs after the catalog. For each eligible paper it writes `/api/papers/<slug>/results.json` with `schema_version` 1, `slug`, `findings` and `claims`, plus English and Farsi pages at `/<lang>/papers/<slug>/results/`. WLF stays excluded. Findings carry the public statement, caveat, run label, record availability and review state. Claims show the source or finding they rest on. Only current findings and accepted paper claims count. An unavailable finding behind an accepted claim stops the build for review.

The activity writer owns C1 in `docs/system/01-subsystems.md`. The writer counts findings and claims in the built feed for `counts.results` and `life.evidence`. The English HTML path in `tab_urls.results` stays available even at zero. The reader localizes the path. The feed’s `doubts` list contains only the statement and settlement test of each open proof-needed check. These checks add to open questions in `life.doubted` and appear separately on the results page. No reader reports enter these counts.

Run `python3 tests/check_results.py` for isolated tests, `python3 tools/records.py check --strict` for disagreements and `python3 tests/check_results.py "$DIST"` after the activity build for count and link checks.

## Reader reports

`say/reader_reports.json` defaults to off. No route is installed. Keep it off pending a separate release decision. A future server adapter must use a private directory outside Git and all served directories, a stable server secret of at least 32 bytes, a trusted visitor token and the privacy scanner with a loaded word list. Restart after config changes. Never log the body or visitor token.

The server checks the anchor against the published version before calling `Queue.submit`. Store the C2 selection and context privately. An ambiguous match goes to “Lost its place”. The store allows five submissions per minute per visitor and one open report per paragraph, including across version changes. Links, handles and private words are refused. Only a keyed digest of the visitor token is stored. Return the opaque receipt privately.

Only a local human moderator may use `waiting()` and `decide()`. Decline keeps the report private. Approval rechecks the fields and returns input for a private error thread. The adapter must keep the receipt with the thread for recovery and close the report when resolved. Before enabling, add authenticated moderation, thread delivery and retry, a retention policy and a privacy notice. Any later public check follows the separate author review in `tools/raise.py`. No build reads this database.
