# Watching a record

AI draft, not reviewed by a person.

The English reader uses the existing account follow menu and the same approved release as Following. The personal strip needs scripts. Public History and the account feed work without them. The older editor inbox pilot and browser bookmarks stay separate.

## Rehearsal and rollout

Leave both new switches off. Run `python3 -B tests/test_record_watch.py` and `python3 -B tests/e2e_rehearse.py record_watch` with synthetic accounts. The optional browser rehearsal exercises both themes at 375 and 1366 pixels. Translation work is listed in `editor/record-watch-waits-for-farsi.json`.

A future pilot needs `features.following`, `features.record_watch` and a matching `follow_release_api`. Rebuild English details and shared top bar assets together with the items API. The build emits `api/record-watch.json` only with watch enabled. It projects changed part names, credited pens, day, merged titles and accepted address times from reviewed history and links. Unversioned pages keep ordinary follows. Only canonical pages with matching History get a strip. Keep the approved release and the account service's record ownership map in sync.

The first follow saves a baseline. An existing follow without a baseline starts on the first visible visit. Status GETs and browsing For you never move it. When a signed-in follower opens the matching English page in a visible tab, the browser posts the displayed version to the existing following endpoint. The strip stays available on that visit. Mark as seen confirms the write, retries a failure and dismisses the summary. Stale versions cannot advance or roll back a position. See changes opens History and the intervening comparisons. A part shows its latest credit. All earlier credits stay in History.

The accounts database creates `record_watch` on first write. Each row has the account and canonical follow URL, version and time. Include it with account backups and exports. Unfollowing and account deletion remove the position. A merge should keep an existing position on the surviving record and start fresh when only the other record was followed. Never compare version numbers across histories. Switching watch off stops recording and showing positions.

For you groups before pagination and keeps private proposal actions with the corresponding update. The waiting figure on a strip counts only actions available to that member through the record proposal inbox. It grants no permissions and never includes other people's private work. No email, unread count or reminder job is added.

## SCALE-LIVE fields

The optional browse build receives a `ranking` object per eligible row. This task changes no sort order and renders no discovery lists.

* `last_accepted` is the latest released acceptance day. A direct edit does not count. `open_need` uses current needs on active or open records.
* `evidenced_links` counts distinct reviewed relationships with both a reason and a location from RECORD-LINK's `site/record-links.json`. Both ends must be available. A missing catalogue gives zero.
* `answering_maintainer` uses a released acceptance of someone else's proposal or a reviewed `maintainer_answered: true` on the record for other responses. No private decisions enter the build.
* `record_new_slots` separately enables a `reserved_share` of 0.2 on the first page. Only reviewed entries with explicit `first_look: true` and age from zero to less than 14 days have `reserved_new` set. `rotation` is a daily numeric tie break at build time. SCALE-LIVE owns slot placement and should fill spare slots normally.

## Decisions for the author

Choose whether to retain a last-opened time per follow and which reviewed records to enrol. Confirm what constitutes an answering maintainer and who certifies first looks. Approve the proposed one-fifth allocation and rotation before enabling it.
