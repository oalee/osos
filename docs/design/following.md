# Following

AI draft, not reviewed by a person.

The account menu offers Follow on a released person, paper, project, idea or
problem. For you at `/account/following/` also works without script. It has
a dated feed, a private list with one-click Unfollow and a catalogue to browse.
Following shows available history immediately. Removing a follow removes its
events unless another follow still matches.

* Gate the page, menu and API with `features.following` (default off). Use
  existing sessions, same-origin POST checks and account form protection.
  Store only the account and canonical reader URL in the accounts database,
  keyed together. Create on first write and clear on account deletion.
  No public relationship, email, background worker or change to editing rights.
* Resolve `follow_release_api` to the approved release's API directory on
  each request. Join public people credits, projects, papers, Atom updates
  and items by published routes and project slugs. Never guess a person
  from a pen name. Ignore hidden records and WLF. Only use member discussion
  metadata for papers the recipient can open, with approved parents for
  replies. Never include a quote, review or pending submission.
* Show a paper event once even if both paper and project are followed.
  A public profile credit has no matching Atom identifier, so it remains
  separate even on the same day. Sort newest first with a deterministic
  tie break and page the result. Item summaries have day precision and
  aggregate reply counts. Show their latest activity without inventing
  individual reply dates. Recompute on read so withdrawals take effect.
  The older follow_inbox pilot and private editor inbox stay separate.

## Decisions for the author

Whether to enable following after review and which approved release API
directory to use. Leave the switch off until then.

## Acceptance

Run `python3 -B tests/test_follow01.py` against disposable account and release
fixtures. Check all five targets, ordering, pages, overlapping matches,
withdrawals, sign-out, isolation, request protections and the off state.
Review English pages at 375 and 1366 pixels.
