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

INFRA-08 adds an editor adapter for the private RESULTS-01 queue. The sole deployment switch is `reader_reports` in `editor/config.json`. It defaults to false. The earlier standalone configuration is retired. No build reads the queue. Claims and their separate promotion process are unchanged.

When enabled, the bar on the open science paper uses `/edit/api/reader-reports`. GET returns reviewed errors for the Errors tab. POST needs no session and returns a private receipt. Reports identify a paragraph of the current published English manuscript and its version. The Persian page links to the same manuscript with a Persian form. Sources are plain citations without links. The privacy scanner must be available for intake and acceptance. WLF is excluded.

The editor stores SQLite under `review_dir/reader-reports` outside Git and served directories. It creates the reviews table alongside the original reports table. The server stores a keyed digest of the proxy-supplied visitor address. Keep the proxy boundary and stable secret private. Never log submissions or receipts. The body limit is 16 KiB, with up to 1,500 characters each for problem and source and 48 for the pen name. Intake stops at five submissions per visitor or 60 globally per minute and at 500 waiting. Duplicate open reports by the same visitor for one paragraph and language are refused.

Only a signed-in author with access to that paper can open Reader reports in the editor (More on phones). The inbox uses `/edit/api/reader-reports/inbox`. Accept requires a new public summary and confirmation. Check the wording and any pen name for identifying details before accepting. Only the summary, paragraph anchor, version and optional pen name appear on the public tab. Decline requires a private reason. Spam stays private. The static activity file remains unchanged. Turning the switch off hides the tab updates and closes all three routes without deleting data.

### Decisions for the author

Keep reporting off pending approval of moderation staffing, the privacy wording below, retention and deletion including backup expiry, and a second reviewer for appeals. The `/appeal` suffix returns 501 while reporting is enabled and collects nothing. No notifications are sent. Before opening, verify the trusted proxy, private storage permissions, scanner and current build on staging. Include the editor bundle and paper assets in the normal release and reload the editor configuration through the approved deployment process.

### Privacy wording (AI draft, not reviewed by a person)

No email or account is needed, and your report stays private for human review. Only a reviewed summary and any public pen name you choose can appear here.

نیازی به ایمیل یا حساب کاربری نیست و گزارش شما برای بررسی انسانی محرمانه می‌ماند. فقط خلاصهٔ بررسی‌شده و نام مستعاری که برای انتشار انتخاب می‌کنید ممکن است اینجا نمایش داده شود.

Run `python3 -B tests/test_reader_reports.py` for offline HTTP and storage checks.
