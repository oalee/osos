# SEC-DAY · Offline security review, 20 December 2026

**AI draft, not reviewed by a person.**

Keep the pilots closed. The review covers the requested editor, contribution
and public reading changes through `cd8f44ac`. Notification delivery was
absent from that main checkout. Its fixes are a separate change on the
notification merge `9ecb6906`. Apply both before considering enablement.
No feature flag, running service, account, credential or deployment was changed.

## Ranked findings

Severity describes potential impact after enablement. These are control
reviews with synthetic regression tests. They provide no evidence of an
incident. All high and medium items below have code changes.

| Severity | Scenario | Fix and offline regression |
| --- | --- | --- |
| High | An agent reading a contributor's proposal could receive private reviewer messages. A later author grant could also broaden an existing token. | `mcp_agent` limits contributors to their admitted proposal summaries and status. Private threads require ownership at issuance and current file access. Older grants stay restricted. Held and withdrawn work is excluded. See `test_mcp_agent.Agent.test_threads`. |
| High | A changed gateway environment value could redirect unpublished writing and the provider credential. | `ai_review` requires an independent exact host pin, validates the bearer format and all DNS answers, and connects to a checked numeric address with TLS verification against the original name. No redirects. See the gateway tests in `test_ai_review`. |
| High | A helper could assert consent for someone else's wording and attribution. An ordinary acceptance would then display credit on the receipt. | The private author queue requires a distinct confirmation of direct verification, bound to the reviewed entry. Both scheduling and delivery reject ordinary acceptance. The receipt credits only verified mediated decisions. See `test_contrib_kinds.test_mediated`. A person still has to do the verification. |
| High | A stale session could issue an agent credential across a change in account access. An author role alone could also expose applications after losing access to the manuscript. | Refresh the agent issuer in the write transaction. Check current document access for both the reviewer queue and the decision. See `test_stale_session_cannot_issue` and `test_owner_requires_current_file_access`. |
| Medium | A mismatched paper or document could put a private event into another notification context. Reused review request identifiers could share read state. | Check label, paper kind and document binding. Include document and thread in the request event key. Recheck recipient and settings at delivery. See `test_notify` paper binding, scoped review and delivery cases. |
| Medium | A mail scanner could cancel a subscription on GET. Ambiguous address or host fields could affect message routing. | GET shows a confirmation. POST requires a single random capability and the exact one-click form. Browser origin checks remain in force. Validate both single mailboxes, site hostname, cadence and key before sending. See `test_digest`, `test_unsubscribe_transport` and `test_headers_are_single_addresses` in the notification change. |
| Medium | A long series of Git commands could occupy a worker well beyond a single process timeout. A locally configured mirror must stay offline. | Refuse transport protocols, check elapsed time even with output available, and stop starting commands after 15 seconds. Each command retains its own five-second read deadline. Verify the base commit type, object ID widths and byte limit. See `test_git_sync.Copy` and `test_fp20.Receiver`. |
| Medium | Compressed files, multibyte sources and repeated unsupported commands could consume disproportionate resources during import. | Preflight the complete directory, bound each read, reject expansion over 200 times compressed size above 128 KiB, count source bytes before decoding and bound raw-block reporting. See `test_latex_import.Conversion`. Highly repetitive legitimate files can also be rejected. |
| Medium | A withheld record or an internal identifier in a public build input could reappear on a task card or the linked logic map. | Recheck visibility and identifiers on projection, including nested claims and anchors. Preserve the catalogue's public draft sentence when it matches the visible status. See `test_starter_tasks` and `test_logic_map`. |
| Low | A model can still produce persuasive but inaccurate text in response to a manuscript. | Keep model output labelled, limited to review sections and one exact plain paragraph suggestion. Human review remains mandatory. No automated factual verification is claimed. |

## Other controls checked

* **MCP** uses a random 32-byte bearer, a stored digest, seven-day expiry,
  eight active grants per member and 30 calls per minute per grant. The
  endpoint separately limits clients and refuses cookies, Origin and browser
  fetch metadata. Revocation, account reset, paper blocks and WLF exclusion
  apply independently of requested tool scope. The audit records tool and
  outcome without arguments or bearer values. A comment or replacement enters
  a private queue. Accepting it there has no manuscript or publication effect.
* **Git** uses fixed argument arrays, a minimal environment, a canonical
  operator-bound bare repository and a fixed main ref. External URLs select
  an exact preverified local binding. Owner, paper, preview and revision are
  rechecked. The linear series has at most 32 commits and 200,000 diff bytes.
  Every tree must contain only the ordinary manuscript blob.
* **LaTeX** stays in memory during conversion. The archive limits are 8 MiB
  incoming, 16 MiB expanded and 256 entries. Traversal, links, duplicate names
  and recursive includes are refused. No TeX engine, macro interpreter or shell
  runs. The private form escapes titles, reports and manuscript text. Export
  emits generated commands, escaped prose and restricted math. Figures and
  preserved source files remain untrusted. No public import route exists.
* **AI review** separates instructions from manuscript data, bounds responses,
  checks privacy, verifies the current revision and rechecks authorization.
  Charge the maximum in an immediate transaction before calling the adapter.
  Failed calls still consume quota. Reject invalid or imprecise budget limits,
  key echoes and attempts to return decisions. The external adapter must also
  enforce the price ceiling.
* **Reviewers** need a current human session, a practice answer and approval
  by another person with authority over that paper. The grant is scoped to
  reviewer. AI, test, pending, disabled and blocked accounts are excluded.
* **Delivery** derives notification counts from current access. Mail contains
  generic counts and links. Unsubscribe uses a random 32-byte value scoped to
  one subscription, ignores unknown values and clears the value on cancellation
  or email change. Protect its private storage and omit query strings from logs.

## HTTP and output checks

| Surface | Read boundary | Write and rendering boundary |
| --- | --- | --- |
| Account agents, LaTeX, reviewers, projects, errors, following, safety, inbox, settings and notifications | Current session and feature permissions. The signed-out reviewer guide contains no application data. Downloads check ownership. | Single same-origin request, bounded form, session and action specific CSRF check. Escape user text and quoted attributes, including textarea content. |
| Editor copy and Git operations, review requests, AI review and decisions | Account, paper and file permissions or copy ownership. Private responses use no-store. | Same origin, editor header and JSON checks. Decisions require current authority. The isolated MCP route accepts only its bearer. |
| Reader notes, research proposals and receipt lookup | Public forms depend on intake switches. Private status requires the receipt. | Origin and framing checks precede dispatch. The author sees details privately. Receipt output uses restricted decision text and approved credit. |
| Public paper, profile, first-contribution, error and task views | Use release or approved projections. The availability API accepts no arbitrary lookup and returns fixed public anchors. | Escape display text and restrict destinations. Editor rich rendering filters markup and disables trusted math. Public starter cards do not copy private queue text. |

The opt-out route uses the capability as its only authority. An isolated mail
client may POST without browser headers. GET performs no subscription change.
No public page was generated from a live account or editor store.

## Evidence and limits

Run the following from the repository root with the project's existing
dependencies and Node on PATH. The notification suite requires its companion
change. The selected Git suites use simulated repository boundaries.

```sh
for suite in mcp_agent ai_review reviewers latex_import contrib_kinds support \
    starter_tasks first_contributions sec_recheck err_pilot follow01 logic_map \
    landing_preview cj20 time_story
do
    python3 -B "tests/test_${suite}.py" || exit 1
done
python3 -B tests/test_git_sync.py Copy
python3 -B tests/test_project_start.py Journey RepositoryPlan
python3 -B tests/test_fp20.py
python3 -B tests/test_notify.py
node --check editor/src/inbox.mjs
```

173 distinct offline tests passed across the two changes, including 11
notification tests. A combined in-memory run repeated 39 of them. The
optional browser layout test and disk-backed Git cases were outside this
run. No real DNS, SMTP, provider, browser session, release build or deployment
was exercised. Static review and fixture coverage do not certify every
possible rendered page or a production configuration.

## Decisions for the author

* Keep agent access, reviewer applications, Git sync, LaTeX import and AI
  review off pending approval of disclosure, reviewer staffing, repository
  custody, file limits and retention. Keep WLF excluded.
* Choose a direct, accessible consent check and a withdrawal process before
  opening mediated intake. A helper assertion cannot establish consent.
* Keep external review off and the budget at zero pending approval of provider,
  pinned host, model, privacy terms and cost caps.
* Keep notifications and digest delivery off until mailbox verification,
  sender, SMTP service, log redaction and subscription retention are approved.
