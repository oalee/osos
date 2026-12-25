# Who can see a paper correction?

22 December 2026 · Based on main `19ea503a` · AI draft, not reviewed by a person.

**A second member and a reviewer whose grant was removed could read none of the first member’s private work in these tests.** An invited reviewer could read the admitted proposal and the paper discussion. They could not read the working copy, an unsent edit, the sender’s error report or the sender’s personal lists. A private page can return 200 with an empty list. The tests check the contents as well as the status.

These are offline observations from the editor HTTP handlers. They establish neither deployment settings nor staffing. We used the [checked-in switches](../../editor/config.json), actual session and grant lookups, synthetic SQLite accounts, in-memory review files, synthetic releases and substitutes for Git and the privacy scanner. No live requests. The paper fixture uses short aliases and a newer release to exercise version warnings. The audit fixture uses the English Open science paper, version 2. Practice is separate. A second study manuscript now accepts member issues and proposals. Only the author accepts changes. Data and access requests stay private. See the [separate manuscript walk](../../tests/test_wlf_open.py).

## Reader guidance and configuration

All fifteen feature rows below are **on**. Signup is separately **open**. The first two columns of guidance describe the corrected [How it works](../../site/how-it-works.yml) and [Contribute](../../site/contribute.yml) pages. A dash means the page makes no specific promise. The [opening plan](opening-plan.md#editor-inventory) names each switch. The last column points to the measured requests below.

| Switch | How it works | Contribute | Opening plan and effective scope | Requests |
|---|---|---|---|---|
| `open_copies` | One private copy, first look | Free pen name, copy and propose | Step 1. One release-based copy per eligible member and paper. Another person needs separate access to the shared text | C1–C9, P1 |
| `proposal_pages` | Private page after screening | Check the proposal in your account | Step 1. Sender and paper team. Public copies off | P1–P4 |
| `proposal_rounds` | Revise under the same number | Author can request another round | Step 1. Author returns before any paragraph decision. Sender resubmits | P3–P5 |
| `proposal_checks` | Submission warnings | — | Step 2. Checks on send and status. Detailed page for author or a sender with a paper grant | C8, P1, P4 |
| `inbox` | Check For you | Account for proposal status | Step 2. Personal summary and paper queue. First look is separate | I1–I5 |
| `review_session` | Author reviews one at a time | Author accepts individual edits | Step 2. Current human author or maintainer decides against a revision | I5–I6 |
| `inbox_invited` | Review requests in the inbox | Review needs an invitation | Step 3. Only currently granted papers | I2–I4, T1 |
| `review_requests` | Advice by invitation | Formal review applications closed | Step 3. Author asks a known reviewer for advice on the current round | P3, I3, T4 |
| `issue_lists` | Private paper issues | — | Step 3. Shared document access required. Public counts and anonymous report feed off | T1–T2, G |
| `assignments` | Volunteer or be assigned | — | Step 3. Self-claim an open item. Author can reassign | T2–T3 |
| `proposal_links` | Author links proposals to issues | — | Step 3. Requires issue access. Author can link this member’s proposal | P3, T2–T3 |
| `mentions` | Mention a colleague in a private reply | — | Step 3. Eligible, unambiguous paper pens. A mention grants no access | I3–I4, T1–T2 |
| `error_pilot` | Signed-in paragraph error and receipt | Report an error from the English paper | Step 4. Author or maintainer reviews pending reports on the account page. Anonymous forms stay closed | E1–E4 |
| `latex_write` | — | — | Configured LaTeX projects only. The study manuscript uses Markdown | [Separate tests](../../tests/test_latex_write.py) |
| `following` | Private updates in Following | — | Step 5. Personal subscriptions to released people, papers, projects, ideas and problems. No email | F1–F4 |

## Observed access

**Member** owns the first copy and sent the proposal and report. **Second** has an independent account. **Invited** has one reviewer grant and a request for advice. **Revoked** uses that same signed-in session after deletion of the grant. Where a person starts a copy or follows something, the new record belongs to that person. The author is a separate control. Each group starts with fresh fixtures.

Requests are GET unless marked POST. `api/` below starts at `/edit/api/`. The public identity check has its own full path. **P** stands for `/edit/en/papers/{paper}/changes/1/`, **list** for its parent. The tests supply actual fixture labels, ticket, document, item, event and receipt. “Own” means scoped to the current session. A 401 requests sign-in, 403 denies the action and 404 returns no private item. Redirects are measured before following them.

### Entry and copies

| Request | Signed out | Member | Second | Invited | Revoked |
|---|---|---|---|---|---|
| C1 `/api/me?paper=…` | 200 signup and copy offer | 200 own identity | 200 own | 200 own, two waiting | 200 own |
| C2 `/account/?next=…` with copy destination | 200 join | 303 resume | 200 continue | 200 continue | 200 continue, or 303 with own copy |
| C3 `/edit/?do=copy&paper=…&lang=en` before others make copies | 404 | 200 unsent text | 404 | 404 | 404 |
| C4 `api/me?paper=…`, `api/files` | 401 | 200 own copy | 200 no copy or roots | 200 paper, no member copy | 200 no paper or copy |
| C5 `api/file?id=…` for member copy | 401 | 200 draft | 403 | 403 | 403 |
| C6 `api/copy?label=…` | 401 | 200 diff and status | 404 | 404 | 404 |
| C7 POST `api/copy` start or account continuation POST `/account/copy/` | 401 API | 200 start, 409 duplicate | 303 to own copy | 303 to own copy | 303 resume own via C2 |
| C8 POST `api/copy` check or send on member copy | 401 | 200 checks or held ticket | 404 | 404 | 404 |
| C9 POST `api/copyupdate` preview on member copy | 401 | 200 comparison | 404 | 404 | 404 |

C7 also returned 503 for a missing release. A copy starts from the published version. Its owner can preview an update under open copies even though the broader copy update switch is off.

### Proposals and decisions

| Request | Signed out | Member | Second | Invited | Revoked |
|---|---|---|---|---|---|
| P1 `api/proposal?id=…&paper=…` | 401 | 200 submission, checks and state | 404 | 404 | 404 |
| P2 list and `?count=1` during review | 200 zero | 200 zero | 200 zero | 200 one proposal | 200 zero |
| P3 P, changes, discussion and rounds tabs | 404 | 200 own wording and rounds, no team discussion | 404 | 200 changes, linked issue and advice | 404 |
| P4 P `?tab=checks` | 404 | 200 unavailable | 404 | 200 unavailable | 404 |
| P5 POST P return | 404 | 403 | 404 | 403 | 404 |
| I1 `/account/` and `/account/inbox/` | 303 login | 200 own status | 200 no submissions | 200 no submissions | 200 no submissions |
| I2 `/account/for-you/` | 303 login | 200 own proposal | 200 empty | 200 review and reply tasks | 200 empty |
| I3 `/edit/inbox/` | 404 | 302 editor | 302 editor | 302 editor | 302 editor |
| I3 `api/inbox` and `?count=1` | 401 | 200 zero | 200 zero | 200 request and mention, count 2 | 200 zero |
| I4 POST `api/inbox/read` with reviewer event | 401 | 404 | 404 | 200 own event, no reply text | 404 |
| I5 `api/inbox?id=…` with `review` or `proposal` | 401 | 404 | 404 | 404 | 404 |
| I6 POST `api/changedecide` | 401 | 403 | 403 | 403 | 403 |

The paper author saw the held diff at I1 and admitted it by POST (303). Before admission even the reviewer got 404 at P. After admission the author saw checks at P4 and both I5 details (200). A copy-only sender gets the submission checks through P1. The checks tab does not expose those results. The author’s return (303) and sender’s resubmission (200) retained the number and reason. A separate I6 decision succeeded (200) and replay of the stale revision failed (409). The Farsi detail URL gave the same access boundary as P.

### Team work

| Request | Signed out | Member | Second | Invited | Revoked |
|---|---|---|---|---|---|
| T1 `api/file?id=…` shared paper | 401 | 403 | 403 | 200 paper, discussion, mention choices | 403 |
| T1 POST `api/thread` reply | 401 | 403 | 403 | 200 updated thread | 403 |
| T2 `api/paper-work?paper=…` | 401 | 404 | 404 | 200 copy mode | 404 |
| T2 add `list=1`, with or without `suggest=1` | 401 | 404 | 404 | 200 issues, links, people eligible for mentions | 404 |
| T3 POST `api/assignment` self | 401 | 403 | 403 | 200 claimed | 403 |
| T3 POST `api/proposal-link` on member’s proposal | 401 | 403 | 403 | 403 | 403 |
| T4 POST P answer request | 404 | 403 | 404 | 303 advice saved | 404 stale form |
| G `api/paper-waiting`, `api/reader-reports` | 404 | 404 | 404 | 404 | 404 |

The author linked the issue (200) and asked for advice (303). The team can see the reply in the shared thread. Delivery and read status belong to the recipient. In a separate case the first member gained a paper grant and received a mention. Another reviewer could not open that event either before or after losing access (404).

### Reports and following

| Request | Signed out | Member | Second | Invited | Revoked |
|---|---|---|---|---|---|
| E1 `/account/errors/?paragraph=…` | 303 login | 200 quoted paragraph | 200 same form | 200 same form | 200 same form |
| E2 `/account/errors/` | 303 login | 200 own pending text | 200 empty | 200 empty | 200 empty |
| E3 POST E2 with member receipt | 403 without session | 200 own report | 404 | 404 | 404 |
| E4 `api/error-fixes` | 200 public answers | 200 same | 200 same | 200 same | 200 same |
| F1 `/account/following/` updates and `?view=saved` | 303 login | 200 one paper | 200 empty | 200 empty | 200 empty |
| F2 `api/following?url=…` | 401 | 200 true | 200 false | 200 false | 200 false |
| F2 POST `api/following` unfollow | 401 | 200 own change | 200 own change | 200 own change | 200 own change |
| F3 `/account/data/` | 303 login | 200 one saved address | 200 none | 200 none | 200 none |
| F4 legacy `api/follow?url=…` | 401 | 404 | 404 | 404 | 404 |

E2 POST submission returned 200 with a receipt. A different person with author authority saw the pending text and confirmed a correction after a newer release (200). The group decision route returned 404 with `inbox_decisions` off. E4 went from an empty list to the separate answer and version details. The report and receipt stayed private. POST withdrawal with another member’s ticket returned 404.

Discovery at F1 `?view=paper` shows the released catalogue even to a member with no follows (200). POST there redirects to the person’s own list (303). Removing the release input caused F1 and F2 reads to return 503. Check the release catalogue if this happens. A working subscription does not enable email or the legacy inbox feed.

## Repeat before changing access

Run `python3 -B tests/test_access_audit.py` and `python3 -B tests/test_opening_plan.py`. The browser pass renders the same handler responses at 375 and 1366 pixels. To keep test dependencies outside the cached image, pipe the synthetic responses into Chromium from the repository root.

```sh
python3 -B tests/access_audit_browser.py --prepare |
  docker run --pull=never --rm -i --network none \
    -v "$PWD/tests/access_audit_browser.py:/audit.py:ro" osos-pw python3 -B /audit.py --stdin
```

With the repository and Python test dependencies already available in osos-pw, run `python3 -B tests/access_audit_browser.py` directly. This checks rendered responses on fresh navigation, including the same reviewer tab after revocation. It does not test the live proxy, browser history, stored screenshots or an already open connection. Revocation cannot retract words already delivered.

## Decisions for the author

Confirm who monitors first look and the separate error queue, who covers absences and what response time can be sustained. The form shows a target. A successful fixture decision gives no evidence that someone will answer in time.
