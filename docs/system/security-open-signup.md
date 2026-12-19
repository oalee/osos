# Security review for open sign-up and paper proposals

**SEC-OPEN · 19 December 2026 · Offline review for the author**

Keep `features.open_copies` off pending the decisions below. The author reports that free registration is already live. This change leaves that setting alone. A registered reader can enter a moderated discussion where enabled. A private copy starts from a designated release. Admission to review, merging and making a copy public are separate decisions.

This review covers the account store and forms, the editor's copy, proposal, patch and comment handlers, the reader note queue, the offline account tool and the site proxy source. It uses synthetic identities and manuscripts. Severity describes the consequence of a missing control when access expands. The tests exercise the proposed controls locally. No production exposure, incident or deployed configuration was verified.

## Ranked findings

| Rank | Concern before opening | Change and regression evidence |
| --- | --- | --- |
| High 1 | A session chosen from ambiguous cookies or a mismatched account grant could give the wrong person access. An old sign-in can outlive an offline change of identity. | Require one well-formed host cookie, bind the session row to its grant and active account, restrict the legacy cookie to practice guests on the platform and revoke sessions on administrative rename. Confirmation rotates the pending session. Recovery replaces all codes and sessions. Tests cover ambiguous cookies, rotation, stale grants and recovery in `test_sec_open.py`, `test_claim_name.py` and `test_acc_audit.py`. |
| High 2 | Some state-changing routes had different rules for missing or opaque origins. A browser can attach credentials to a forged request. | Check one allowed Host, exact Origin, same-origin fetch metadata when present, body framing and the expected media type. Keep action-bound form proof on account forms and the editor header on ordinary JSON writes. Verify origin on leave beacons and reader forms too. Tests cover missing, duplicate and foreign headers, form proof, editor and reader routes in `test_sec_open.py` and `test_fp1011.py`. |
| High 3 | Broad grants, stale copy records or a path alias could mix private manuscripts, expose unreleased work or delete another person's replacement copy. WLF requires an unconditional collaboration exclusion. | Check owner before wildcard permission, enforce one canonical manuscript and the server-issued folder, require the released mirror for member copies, reject unexpected tracked files in the mirror and recheck the record under the deletion lock. Git must remove the registered worktree. The server disables the isolated WLF prose option, denies WLF targets on writes and live collaboration and excludes blind and private papers from member access. See the owner, mirror, discard and WLF cases in `test_sec_open.py`, plus `test_open_signup.py`, `test_copy_update.py` and `test_public_copies.py`. |
| High 4 | Stored markup from a draft could reach a reviewer's browser through Markdown rendering, rich editing or pasted HTML. Pen names and proposal text also appear in HTML. | Parse submitted Markdown output in an inert template and retain a short list of elements, attributes and URL forms. Use the same filter before rich parsing and on paste. Render formulae with trust disabled and figures through the editor asset route. Restrict scripts to same-origin code and the specific theme bootstrap, isolate SVG responses and keep form pages script-free. Tests check the attribute policy, script hash, escaped proposal diff and held comments, invalid credit and profile strings in `test_sec_open.py` and `test_open_signup.py`. |
| Medium 1 | A client-selected forwarding address or repeated aliases could split registration and password budgets. Expensive checks can also crowd out real readers. | The loopback proxy selects one client. Both handlers verify the socket peer, normalize IPv4-mapped addresses and bucket IPv6 visitors by /64. Bound the in-memory counters. Combine site, client and per-account login limits across pen name and handle. Keep recovery separate. Test forwarding, alternate aliases, site limits, challenge reuse and signup rates in `test_sec_open.py` and `test_open_signup.py`. |
| Medium 2 | Repeated worktree creation, saved revisions, history comparison and queued patch rounds consume CPU, disk and review capacity even after an individual draft is discarded. | Reserve a daily start and byte budget in SQLite, check free space, bound manuscript size before merging, limit expensive reads and count encoded queue history before writing. Limit patch submissions, paths and total files across transports. Tests cover the low-space stop, early save and merge refusal, storage accounting, file and patch limits, and full replacement queues in `test_sec_open.py`, `test_fp1011.py` and `test_fp20.py`. |
| Medium 3 | Private follows, account details, handles, editor identifiers and local paths must stay out of public credit and public text. | Derive subscriptions and the private download from the current session. Scope review and copy visibility separately. Check the existing profile's address before export and skip disabled accounts unless processing removal. Reject private references in intake, keep public rendering restricted to cleared text and return generic repository failures. See `test_sec_open.py`, `test_follow01.py`, `test_acc_audit.py` and `test_public_copies.py`. |
| Medium 4 | A submitted field could be mistaken for an authenticated author, AI label or review decision. | Enforce boolean disclosures and consistent optional model fields on proposals. Require a model with AI-marked reader notes. Reject identity and review fields on comments and proposals. Derive credit, test status and decision authority from the server. Agent credentials stay draft-only. See the disclosure and held comment tests in `test_sec_open.py`, the decision cases in `test_open_signup.py` and the assistant tests in `test_cj19.py`. |

### Trust boundaries

- The site proxy listens on loopback behind the HTTPS edge. The edge must append or replace the actual visitor address. The site proxy trusts only the specified loopback peers and uses [Caddy's strict right-to-left proxy handling](https://caddyserver.com/docs/caddyfile/options#trusted-proxies-strict). The application also accepts the prior local two-hop format. Malformed forwarding information shares the peer's budget. Confirm the edge topology and Caddy version in staging before adopting this configuration.
- The browser policy follows [OWASP's CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) and [session management guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html). The exceptions to the browser origin rule are internal collaboration writes with a local secret, bearer-only draft intake and the cookie-free JSON patch client with a one-use code. These credentials do not authorize a browser decision. A same-origin page is inside the trust boundary.
- A paper needs an explicit allowed manuscript and a release version. A held contribution is private to the sender and its reviewers. A reader cannot see another member's branch through a broad paper grant. Existing shared comments stay separate from invitation-only threads. Public editions require the approved revision. WLF stays outside collaborative editing, including when a legacy configuration names it.
- Treat code as untrusted throughout review. Validate the text diff from mail, confirmation and forge intake. Keep isolated checks and human review separate. The default site route limits account requests to 64 KB, below the application patch ceiling. Larger uploads need a separate routing decision.

### Resource defaults

| Resource | Current application limit |
| --- | --- |
| Registration | 8 attempts per client and 60 site-wide per default 15-minute window. Single-use challenge valid for up to 10 minutes. |
| Login and recovery | 30 attempts per subject across aliases and 240 site-wide for each action per window, with the existing client ceiling and retry delay. Up to 12 concurrent sessions per account. |
| Member copies | One per paper per person and 20 open per paper. Up to 12 starts per account and 250 site-wide in a fixed 24-hour window. |
| Changed member drafts | 512,000 UTF-8 bytes, 2,000 paragraphs and 10,000 line breaks. Charge the full save plus 4 KiB against 128 MiB per account and 1 GiB site-wide per 24-hour window. Require at least 1 GiB free before reserving. |
| Review workload | 5 submissions daily in the first week, then 50 per account across paper comments, replies and proposals. One held proposal per person per paper. At most 500 held items. |
| Code and reader queue | 10 code attempts per account and 60 site-wide per window, including previews. Up to 200,000 patch bytes, 32 messages and 128 files. Reader queue limited to 500 records and 32 MiB including replacement history. |

## Remaining low risks and operational checks

The arithmetic challenge adds friction. It cannot establish that an applicant is human. Shared networks can hit a common limit, and sustained unwanted attempts can temporarily delay sign-in. AI assistance remains a self-declaration. A reviewer must judge the contribution and disclosure.

Daily write accounting estimates repository growth. Git object retention, backups, SQLite history and discarded work still need capacity monitoring. Review free space and moderation backlog during a pilot. If storage or reviewer capacity is low, pause new intake and preserve private work. An oversized existing queue needs private operator review before new submissions. No automatic deletion or history rewrite is included.

SEC-OPEN uses the existing attempts table. Apply the prerequisite account upgrades on a stopped private snapshot through the existing process. Rebuild the editor assets from source when integrating. Recheck the theme script hash if the bootstrap changes. Confirm that legitimate review forms, images, math and sign-in redirects work with the response headers in a browser before opening access.

## Offline verification

Run from the checkout with synthetic data. The focused suite uses an in-memory database, a fake HTTP transport and a small DOM fixture. Node enables the renderer case.

    python3 -B tests/test_sec_open.py
    python3 -B tests/test_open_signup.py
    python3 -B tests/test_acc_audit.py
    python3 -B tests/test_follow01.py
    python3 -B tests/test_site_routes.py Routes

The broader run covers copy updates, public editions, comments, patch mail, forge intake, reports and collaboration. The editor compiled in memory. Browser interaction, filesystem-backed project and patch rehearsals, startup in a real unit and proxy configuration loading remain unverified. No live service or private data was used.

## Decisions for the author

1. Choose the pilot manuscript, release pin, reviewers and queue owner before enabling `features.open_copies`. Keep public editions, independent papers and public live editing off pending separate approval.
2. Confirm capacity, retention and the proposed daily budgets. Decide how to handle moderation delays and false positives on shared networks. No paid anti-abuse service is enabled.
3. Keep `features.platform_proposals` and `features.forge_push` off until the isolated test environment, account upload ceiling and reviewer coverage have been approved. Confirm any reader intake and receipt routing separately.
