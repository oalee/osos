# CJ-02 and CJ-07 review notes

AI draft, not reviewed by a person.

The existing contribute hook builds `/contribute/status/` in English and
`/{en,fa}/contribute/status/` in both languages. These are empty HTML forms.
They post to `/say?status`. Only the body carries the code. The private HTML
response uses no-store, same-origin referrers and a same-origin resource
policy. The page uses no cookie. The optional script remembers one code only
on request. Forget clears contribution keys in web storage. Browser history,
copies and other account sessions are outside its reach.

The private queue and outcome file carry a one-message digest. The new
plain join form uses the digest as the existing 32-character moderation key.
Old requests that never issued a code cannot be claimed. No migration or
public index is needed. A decision must carry a sender-safe sentence. Public
version and comparison links are optional reviewed paths. Raw queue ids,
targets, contacts and submissions stay out of HTML. The current review CLI
supplies only a reference id on approval, so no change link is invented.
The other stores and the CLI do not yet produce every designed state.

Paper reports stay with the editor. When enabled the guide links to the
plain report form and the status page offers a separate submit button for
that store. The editor accepts its legacy 32-character receipts and the
plain form's 12-character codes. Only the open science paper is eligible.
New reports leave the visitor column empty. Per-client duplicate and
rate checks last one minute in memory and reset on process restart.
This narrows the old persistent duplicate check. Existing rows are untouched.

The old response settings are replaced by `site/chipin.yml` → `answer_days`
(7). Rebuild static pages, Explorer and assets together when integrating.
CJ-15 owns the measured median. The 30 days in the specified unknown-code
message refer to possible expiry, never to response time. No purge policy
was changed. Existing open-writing outcomes have a 90-day pruning rule.
CJ-10 owns public name removal, claims and second review. Until then the
guide directs invited people to their inviter.

## Decisions for the author

- Keep public writing, join requests, reader reports and WLF collaboration
  off. Keep the new `receipt_withdraw` switch false until deletion is
  approved. When enabled it applies only to waiting queue and join entries.
  Existing pen undo is unchanged. The plain report form and report lookup
  use the existing reader-report switch. No live editor or private data was
  used for these tests.
- The host Caddyfile and both checked-in site and preview Caddyfiles have
  no access-log directive. The application suppresses request logging.
  The live site configuration leaves the /say proxy closed. Neither
  effective runtime logging nor error logs, upstreams or retention were
  verified. No server configuration changed. Before opening writing,
  confirm that no layer records addresses, forwarded headers or request
  URLs on errors or success. If access logging is enabled, the exact
  proposed exclusion inside each relevant Caddy site block is

  ```caddyfile
  @private_receipts path /say /say/ /edit/api/reader-reports /edit/api/reader-reports/*
  log_skip @private_receipts
  ```

  Check error logging separately using failures with a synthetic address.
  Keep intake off until reviewed. Do not promise network anonymity.
- Review Persian wording, the response target, retention and the shorter
  duplicate window before opening. The safety review and hosting decisions
  in section 9.3 remain outstanding. No spending is required for this work.

## Offline evidence

Run `python3 -B tests/test_contribution_status.py` with NODE and FIREFOX
pointing to existing binaries if needed. The test uses scratch handlers,
a script-disabled Firefox frame matrix, a storage simulation and resource
and copy checks on generated pages and sources. It distinguishes outbound
links from subresource requests. It does not exercise production routing,
the full deployed site or downstream logging. Run the existing
`tests/test_say.py`, `tests/test_reader_reports.py`, `tests/test_join.py`
and `tests/test_contribute.py` the same way. The last suite's site-wide
link test needs an integrated scratch build.
