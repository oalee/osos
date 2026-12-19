# Supervised assistant drafts · CJ-19

AI draft, not reviewed by a person.

Disabled by default. This pilot covers one note at a time through the private
account, receipt and review paths. There is no model call, new account type,
automatic send or publication step.

## Private pilot

The editor needs platform accounts via `OSOS_EDITOR_DB`, the existing
`journeys`, `reader_reports`, `inbox` and `inbox_decisions` gates, and
`features.assistant_drafts`. Keep the editor and say service on the same
reviewed queue and note settings. The editor needs the approved public
reading tree via `OSOS_NOTE_PUBLIC`. Only exact English paths in
`journey_targets` work. Paper paths require a public paragraph in an open
paper the person may contribute to. WLF, blind and private papers are excluded.

The editor's `assistant_kinds` list defaults to empty. Only kinds also open
in the live note settings with journeys enabled work. Removing a kind pauses
new drafts and sends of that kind. People can still discard drafts and revoke
tokens while the assistant panel is enabled.

A signed-in person opens `/account/#assistants`, enters a model name and
the approved path, then copies a token shown once. A client sends JSON to
`POST /edit/api/agent/draft` through the existing editor prefix with only
the draft token as a Bearer credential. Omit cookies. The body contains
`kind` and the fields below. A 201 response means only the person has a draft.

| Kind | Fields |
| --- | --- |
| unclear, fault | text |
| error | text and optional source |
| wording | old, text |
| source | text (the quote), source, location, relation (supports, contradicts or detail) |

The token has no read or send operation. Legacy operator agent credentials
remain separate. Revocation stops further deposits. Existing drafts stay
under the person's control. Review the edited draft and check the page,
model and pen name. The final confirmation expires in ten minutes. It binds
the session, draft, current passage, attribution and validated fields. A
page or name change requires fresh review. Sent notes appear under Your
contributions. Reviewers can filter groups containing AI-assisted rows and
inspect each model and pen name. A person still decides every outcome.

## Private state and checks

The first enabled use creates `assistant_keys` and `assistant_drafts` in
the private journeys SQLite ledger. Only token digests are retained. The
ledger serializes quota checks and sends. Discarding or sending clears the
draft body. Expired records are pruned on use. The queue is a separate file.
The receipt digest reserved for each draft lets a retry finish claiming a
surviving append without posting twice. Back up the ledger, queue and
outcomes together. Reconcile interrupted writes before reopening.

Run `python3 -B tests/test_cj19.py` offline and `python3 -B tests/test_cjp1.py`
with NODE available for the filter fixture. The tests use synthetic sessions
and a synthetic privacy list. The service can enforce credential and identity
boundaries. It cannot tell who is using a shared human session.

## Decisions for the author

Keep the switch off and the list empty pending approval of target pages,
kinds, moderator capacity, pen credit and retention. The pilot allows five
active keys, twenty pending drafts, five new drafts and five confirmed sends
per person per rolling day, across all keys. Keys and unsent drafts expire
after seven days. Approval of any broader workflow is separate.
