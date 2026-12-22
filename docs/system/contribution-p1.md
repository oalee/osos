# Contribution review pilot

AI draft, not reviewed by a person.

This extends the existing private `/inbox/`, its signed group detail and its
twice-daily delivery and undo. The author sees a daily digest and can reopen
delegated outcomes for seven days. Reopening brings the proposal back for
review. It does not roll back an earlier Git commit or a released page.

Use j and k to move, x to select and Review selected to read all changes
together. Use a, r, d or m to open the corresponding action and u to undo
the latest pending decision. Confirmation still requires the reviewed rows.
Batch return and decline count individual senders, up to 50. Already said
requires a page link. The server rechecks measured edits and scopes when
queuing and checks the exact records and grants again on delivery.

## Private configuration

All new switches are off. Keep the existing account and inbox gates. The
additional editor gate is `features.journeys`. The say gate is `journeys`
in chipin.yml. Enable only reviewed kinds in note_kinds or open_writing.
Notes require the existing reader reports, withdrawal and reading tree gates.
The new note form actions are `ask` and `check`. The first stores questions.
The latter counts agreement separately, and routes negative or partial checks
to errors. Matching uses public question titles on the device. Only the
optional `doi_lookup` sends data outside the site. It uses a fixed Crossref
host with a DOI and no browser or account data.

Private editor settings are empty by default.

* `journey_grants` maps an account key to `scopes` and `kinds` lists.
  For example, a language scope of `language:fa` and kinds of `question`
  and `unclear` give no paper, invitation, release or account powers.
  Use an ordinary account. Never grant a site author role for this.
  A maintainer can recommend on the first twenty distinct reviewed rows.
  A claim change still needs its paper author. Use a handle or scope to assign.
* `journey_targets` maps exact public places to private candidate filenames
  under `file` and `bib` and optional additional `scopes`, such as
  `project:sample` or `area:design`. The paper slug supplies a paper scope.
  `journey_authors` maps paper slugs to account keys for claim decisions
  when a separate author is responsible. Keep actual paper author grants
  aligned with the assignment. `journey_answerers` lists invited answer writers.
* `OSOS_JOURNEY_DRAFT` must point at an independent private bare Git repository
  with a reviewed branch, flat tracked manuscript and bibliography files,
  contributions.yml containing a mapping and answers.yml containing a list.
  Seed it with the approved text and records. There is no checkout or push.
  Draft writes compare and swap the reviewed branch. Wording must match
  uniquely. A source must cite an exact sentence and carry a quote, location
  and relation. Multiple changes in one selection use one candidate commit.
  A failed match returns the work for fresh review.
* The offline open_queue tool also supports approve, merge, removed and kept
  on the newly covered kinds. Its extended commands need OSOS_MADE_BY set to
  person and OSOS_REVIEWER set to the reviewing person. Use only on stopped
  fixtures. Interactive decisions use the inbox and its batch clock.

## Review and privacy

The existing private scheduler gains recommendations, assignments and a
marker for gated jobs. The private queue directory gains journeys.sqlite
with claims, original rows for follow-up, requests, checks and decisions.
A receipt claim needs confirmation. Only its account can read the claimed
row on the account page. Second opinions preserve the original outcome.
Removal requires the author to supply the pages changed. Existing versions
and Git history keep earlier names. The offline credit_projection helper
can refresh an approved copy and list reviewed page credits for release
review. The static builder never opens the ledger. Rebuild editor assets and
the contribution pages together after review.

Run `python3 -B tests/test_cjp1.py` with NODE set for the keyboard and matching
fixture. The fresh interpreter test uses OSOS_EDITOR_DB with an in-memory
account database and checks login, identity and CSS without a socket.
Run the existing site route suite including the loopback startup case in
an isolated writable fixture environment before rollout.

## Decisions for the author

* Review the scope and named paper authors, safety responsibilities, invited
  answer writers, rehearsal data, public credit and release process. The
  candidate branch is independent of publication. No automatic release.
* Approve the receipt warning, second reviewer coverage, retention and deletion
  policy for the new private data. Rehearse recovery between Git, queue,
  scheduler and ledger writes. They are separate transactions.
* Review the question and answer wording before opening intake. Further
  translation is paused. Decide whether to permit DOI lookup. No paid
  integration or external notification is required.

## Code proposal release status

The English account list and private code proposal page distinguish a delivered
acceptance from a confirmed release. Both require the existing platform proposal
gates and `features.release_status`. No switch is enabled by this change.

After verifying the accepted patch is in the promoted site, the owner can
record its first release in the private editor configuration. The optional
`code_releases` object maps the accepted code outcome's `id` to the release
directory stamp in `YYYYMMDD-HHMMSS` format. Keep this mapping outside Git
and public builds. Use the same local clock as the promotion host. Each
round has its own outcome ID. Remove the entry if the change is rolled back.

This is an owner confirmation. The editor cannot establish deployment from
a Git reference or a review decision. Missing, invalid, future or pre-decision
stamps leave the release unconfirmed. The account list checks only the
person's latest twenty proposals. Existing outcome retention still applies.
Run `python3 -B tests/test_code_release.py` for offline acceptance checks.
