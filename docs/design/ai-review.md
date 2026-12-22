# A first pass for invited paper reviewers

AI draft, not reviewed by a person · GPT-6

A reviewer can ask for questions and evidence gaps before writing their own
assessment. The owner can do the same when triaging an open proposal. The
model has no vote. A missing citation is a lead to check, never proof that
the authors overlooked a source.

## What people see

With the pilot enabled, open an eligible English manuscript and use **More**.
Choose the paper or a listed proposal. Everyone with access to the paper's
Discussion can read the report. It covers summary, strengths, weaknesses,
questions to the authors, missing sources and unclear claims. The report
and any suggested change carry “AI draft, not reviewed by a person” and
the model name. The original draft attribution survives a decision.

One optional paragraph replacement appears separately in **Changes**.
The owner sees both wordings and can accept it or decline with a reason.
Accepting uses the existing decision, rollback and undo flow. The replacement
must still match the original document version and offset. A suggestion on
a proposal targets the current manuscript. It never amends or decides the
contributor's submission. No new public page, publication or person credit
is created by a review.

## Boundaries

* Both switches ship off. Set only `features.ai_review` in an isolated
  fixture for local practice. The default `local-fake` adapter uses fixed
  prompts for practice and may shorten “in order to” to “to”.
* The private editor POST `/api/ai-review` accepts a document ID, version
  and optional proposal ID. The server requires the editor header, same
  HTTPS origin and a human session with a paper reviewer or owner grant.
  It excludes WLF including aliases, blind and private roots, test users,
  guests, copies, agents and practice rooms. It rechecks access, manuscript
  and open submission after generation. No background runs.
* Only the cleaned manuscript body and optional proposal summary and open
  before/after pairs go to the adapter. No front matter, sidecar messages,
  cookies or account fields. The text itself can still identify people.
  The privacy check must be available and pass. Input is limited to 150,000
  characters. Each output field is a single printable line of up to 1,600
  characters. Unknown fields, commands disguised as decision fields and
  ambiguous replacements fail closed. Model text is displayed as text.
* The private SQLite ledger in the review directory reserves the adapter's
  maximum cost before a call under an immediate transaction. It keeps time,
  requester and reserved cents, pruning old entries on subsequent use.
  Failures count. Defaults are two calls per person and ten site-wide per
  rolling hour, zero cents per UTC day. Limits apply across editor workers
  sharing the ledger. A gateway must enforce the agreed per-call ceiling
  including all fees. The editor cannot enforce a supplier's billing terms.

## Adapter contract

An adapter supplies a trusted model name, maximum integer cost in cents and
`review(paper, proposal, *, key)`. The included HTTPS gateway requires
`ai_review.provider` set to `gateway`, `allow_external` true, a reviewed
`model`, positive `max_request_cents` and sufficient `daily_cents`.
Pin the approved public DNS name in `ai_review.gateway_host`.
Supply the identical lowercase `OSOS_AI_REVIEW_HOST` (hostname only) and `OSOS_AI_REVIEW_KEY`
through the runtime environment. Never put credentials in configuration,
client code or Git. The editor asks for confirmation before external transfer.

The adapter sends one bearer-authenticated JSON POST to HTTPS `/review`
with model, max_cents, instructions, fields, paper and proposal (null or
a summary paired with an array of wording pairs). It expects HTTP 200,
at most 64 KiB, no redirect, and an object containing the matching model
and a review object keyed by the six English headings in `ai_review.FIELDS`.
Optional `edit` has only `old` and `new`. Require a tool-free model and
no retention or training on submitted material. No provider is contracted
or configured. Run `python3 -B tests/test_ai_review.py` offline.

## Decisions for the author

* Should invited reviewers share reports with everyone in Discussion, and
  how long should private review history be kept?
* Is external processing ever acceptable? Choose consent requirements,
  provider, model, data location and retention terms before enabling it.
* Approve a currency, hard per-call ceiling, daily budget and rate limits,
  or keep external review disabled. Decide who verifies source suggestions
  before anyone relies on them.
