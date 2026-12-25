# Opening paper contributions

**First opening — anyone can make an account, copy the released Open science paper and propose a change.** A fork is a private working copy. A pull request asks a person to review a specific change. The author has decided who may participate. The remaining work is to prove that the review queue, privacy boundaries and recovery procedures work together.

This English plan includes the review queue and error pilot. States below describe checked-in settings only. Signup is open. The [access audit](access-audit.md) compares all 15 enabled features with what five readers actually see in offline tests. No deployment assumptions. Members can propose edits to the study manuscript. Its data and request files stay private.

## Recommended opening order

1. **Copy, propose and revise privately.** Keep open signup. For the one released paper keep `open_copies`, `proposal_pages` and `proposal_rounds` on together. Each new member proposal needs a moderator’s first look. Admission gives it a private numbered page. The owner can ask for changes there before deciding any edit. The contributor revises the same copy and sends round 2 under the same number. Public copies, shared typing in a private copy, paragraph comments and sentence review remain off.
2. **Help reviewers handle the queue.** The private author inbox, one-at-a-time review and proposal checks are enabled. The extra proposal activity feed and release status are off. Check that the ordinary account path still works.
3. **Coordinate invited work.** Issue lists, assignments, links, invited inbox access, mentions and review requests are enabled for existing paper grants. Pilot paragraph comments separately because members can participate. Require individual grants for any shared editing or delegated decisions.
4. **Take one kind of reader note.** Members can report English paragraph errors on one paper. The author reviews them at `/account/errors/` independently of the disabled group decision inbox. Verify coverage and receipt withdrawal before expanding. Add journeys before structured reviews. Keep discussion and general writing closed.
5. **Expand visibility separately.** Members can follow released work privately. Public waiting counts are off. Pilot one consenting public snapshot only after a takedown drill. Review independent papers separately. Never infer consent from sending a proposal.
6. **Consider additional channels individually.** Reassess moderation capacity before discussion, platform patches, automation or external delivery. Reserved and paused features stay closed. No step requires opening every row.

### Step 1 release source and controls

The Open science paper root in `editor/config.json` points to `site/projects/open-science-civic-tech` in the site repository. For a member’s first copy, `editor/proposals.py` reads the tagged manuscript from **that repository** and makes a clean released mirror. The branch starts there. Unreleased edits, the review repository and the public HTML are never the source. Existing copies reopen without refreshing the mirror.

The configured version is 2. At rehearsal the tag and manuscript both existed. From the repository root the author can verify them without changing anything.

```sh
python3 -B tools/paper_versions.py list open-science-civic-tech
git cat-file -e refs/tags/paper/open-science-civic-tech/v2:site/projects/open-science-civic-tech/open-science-civic-tech-paper.md
```

If a restored checkout lacks a published tag, restore the original tag from the trusted release record. For a **new** v2 release only, confirm that v1 is the latest tag, compare the proposed manuscript with the approved release and run `python3 -B tools/paper_versions.py next open-science-civic-tech APPROVED_COMMIT` in that repository, replacing the last argument with its exact reviewed commit. This creates the next annotated tag. Never move an existing tag or use a draft to fill a missing release. Recheck both commands above. Keep intake closed on any mismatch. An unreadable or empty tagged manuscript returns 503 with a message asking the owner to check the release tag.

Release the updated editor assets and paper bar once through normal review. On eligible reading pages the bar checks the uncached editor identity and, for signed-out readers, `/api/me?paper=open-science-civic-tech`. An explicit `may_copy` opens the account link. Once the service is using the new settings, changing the three switches requires no static rebuild for this JavaScript button. For scriptless links and paragraph shortcuts, build and publish with matching settings after a switch change. The server rechecks access even for stale links.

### Step 1 rehearsal and stop conditions

Run `python3 -B tests/test_open_step1.py` with Node and `python3 -B tests/test_fp0102.py`. With existing editor dependencies, Playwright and Chromium, run `python3 -B tests/open_step1_browser.py` for the two 375-pixel dialogs. These use synthetic data and no service.

Use synthetic accounts and a restored fixture. Check account schema upgrades, session revocation, signup limits and recovery. Confirm the effective signup mode and the paper allowlist. Follow the signed-out copy link through registration, save, send and return. A second account must be unable to read the copy. Deny guests, agents, blocked members, private and blind papers, study data and access requests. Check public output for private text, internal identifiers and filesystem paths.

In `editor/contributions.py` and `editor/server.py`, member intake allows **one copy and one held proposal per paper**. Across papers, proposals, comments and replies share a rolling 24-hour limit of **5 in the first seven days, then 50**. Declined and removed submissions count. Held intake stops at **500**. A submission payload over 1,000,000 bytes is refused. Race two sends, fill the queue and verify the contributor can still recover their work.

First comments and replies stay held until the account has an accepted or resolved contribution. Waiting a week or receiving a decline does not clear that hold. **Every member proposal goes through first look**, even after earlier approval. Use the contributor queue at `/account/inbox/` with a current human paper-author grant. Rehearse dismissal with a reason, blocking, removal and admission. Admission brings the proposal into private review. It does not accept any wording.

1. Open the numbered proposal from **Changes** in the editor. Verify that only the sender and authorized paper participants can read it. A copy-only sender sees their own admitted proposal and its rounds, without private reviewer discussion or access to the shared manuscript. Held work stays out of numbered review. Keep `public_copies` off.
2. Before any paragraph decision, choose **Ask for changes** and give a reason without private details. Check the owner grant, same-origin POST, current revision and exact marks. Reject stale or repeated requests. The sender follows **Go to my copy**, edits and sends round 2. Only the server links this revision to the admitted proposal by account, paper and branch. It counts against the daily limit and keeps the original number and prior reason. A new proposal needs fresh admission.
3. Accept one paragraph, decline another with a reason and check the manuscript. Verify the copy banner still reports both decisions after more edits. Check immediate credit for accepted wording on the contributor’s status and account pages. Public profiles update after the next profile export and site release. Paper publication is a separate decision.

Before each expansion, name the reviewer and backup, set a response target and test a restore. Stop on unauthorized access, lost saves, missed review targets or a full queue. Close the newest intake, preserve copies and outstanding tickets, reconcile them with their owners and retest before reopening. Rehearse access to existing copies during closure because copy access also checks the flag. Keep public reading available.

### Step 2 rehearsal

In an offline fixture, enable `inbox` and `review_session` for a human author or maintainer with a current paper grant. Open **For you → Waiting for you → Read proposals one at a time** at `/edit/inbox/`. Work oldest first. The history count covers earlier admitted proposals on this paper, excludes withdrawals and counts resubmissions once. The reply target uses the same effective days as the group inbox, starting from the latest submission in UTC. A missing target is shown explicitly.

| Key | Action |
|---|---|
| A | Accept the displayed edit. A conflict may offer to keep both paragraphs. |
| P | Accept selected sentence changes and explain why the others were declined. Requires `sentence_review` and an unambiguous split. |
| R | Ask for changes to the whole proposal before deciding any edit. Requires a numbered proposal, `proposal_pages` and `proposal_rounds`. |
| D | Decline the displayed edit with a reason. |
| N or S | N shows the next open edit. S leaves this proposal in the inbox and moves on. |

The action keys open a confirmation. Edit the suggested reason or write your own. Use Ctrl or Command + Enter to confirm and Escape to cancel. A confirmed decision applies immediately in the private manuscript. The group inbox uses scheduled delivery separately. Check that scheduled proposals stay out of the session until undone, a stale tab cannot decide, and skipped proposals and unresolved claims remain available. No decision publishes the paper.

Run `python3 -B tests/test_review_queue.py` with Node available. With the existing editor dependencies and Playwright installed, `python3 -B tests/review_viewports.py` captures the synthetic comparison, sentence selection and request at 375 and 1366 pixels under the sibling scratch directory. The fixture uses no editor service.

## Editor inventory

The first column uses exact keys from `editor/config.json` and `editor/features.py`. Registered flags require literal true. The final column gives proposed checks or work before wider use.

| Switch | State | Who gets what | Existing protection | Before opening or expanding |
|---|---|---|---|---|
| `signup` | open | Anyone can register a personal account | Single-use arithmetic challenge, invite mode via OSOS_SIGNUP, default attempt window 15 minutes with ceilings of 8 per client and 60 overall | Verify effective mode, client accounting, recovery and abuse handling |
| `open_copies` | on | Human members can fork eligible papers and send proposals without an invitation | Released canonical paper checks, reviewer fallback when closed, limits and holds above | Pass the first rehearsal including withdrawal and queue closure |
| `proposals.wlf_text` | on | Members open issues and propose changes to the study manuscript | Only the author accepts. Each copy holds one approved file | Test data and access request denials and scan all Git history before mirroring |
| `join` | off | Visitors can request paper or platform involvement | Separate say/join.json, private owner queue, 120/hour and 500 waiting, no automatic grant | Decide if extra requests are needed and set contact retention |
| `ai_review` | off | Signed-in people ask for an English first-pass review, labelled "AI draft, not reviewed by a person" | Private capability, per-person and site hourly limits, zero budget, no external provider allowed, nothing is accepted automatically, WLF excluded | Decide audience, consent, provider terms, caps and who checks evidence |
| `latex_import` | off | Members import or edit a private LaTeX paper in their own account | Private storage only, member check, ZIP size and entry limits, path traversal and symlinks rejected, nothing executed, no public output | Decide storage, retention, eligibility and upload limits |
| `latex_write` | on | Invited authors edit a configured LaTeX project together | Git history, private review threads, isolated PDF worker, restricted file types and no isolated manuscripts | Review the worker and approve each project before enabling |
| `mcp_agent` | off | Members connect their own AI agent to one paper through a private connection | Tokens scoped to one paper and revocable, stored only as hashes, seven-day expiry, 30 requests a minute per token, audit log, agent output labelled and queued for the member, agent can never accept, publish or change accounts, WLF excluded | Decide provider access to private material, token lifetime and request limits |
| `git_sync` | off | Owners of an OSOS copy can send Git changes as ordinary proposals | Private mirrors only, incoming changes stay in the private copy until the member sends a proposal, nothing reaches a paper without acceptance, Git run without a shell and with a fixed environment, no network access in tests, WLF excluded | Decide private mirror provisioning, revocation, storage limits and who verifies ownership |
| `git_guide` | off | Readers get the built Git contribution guide | Static instructions confer no repository rights | Check commands against a disposable project and label closed submission routes |
| `farsi_texts` | off, paused | Invited participants get a separate plain-text room | Room scope alone gives no manuscript access | Await explicit resumption and language review |
| `owner_invites` | off | Human paper owners can issue scoped invitations | Fresh session and role checks, revocation, separate co-writer gate | Drill expiry, mistaken recipient and revocation |
| `co_writers` | off | Granted co-writers type in the shared manuscript | Paper-specific role and separate decision rights | Test simultaneous saves, disconnect, revocation and restoration |
| `part_maintainers` | off | Named reviewers can accept eligible paragraphs in assigned sections | Human session, section grants and eligibility recheck | Test moved or duplicate headings and agree escalation rules |
| `rich_carets` | off | People already editing together see remote cursors in rich text | Uses existing live session awareness | Check displayed names, stale presence and disconnects |
| `public_live` | off, reserved | Would allow public live typing outside practice | No implementation grants this access | Keep closed pending a separate access and recovery design |
| `inbox` | on | Members see their own work. Authors get a paper queue | Rechecks access when listing and opening | Compare lists and counts after grant removal and source failures |
| `inbox_invited` | on | Invited reviewers see permitted work in the inbox | Requires inbox and existing document access | Test two reviewers with different papers and hidden files |
| `inbox_decisions` | off | Authorized people act on private queue items | Requires inbox and source-specific authority | Rehearse stale decisions, reasons and second opinions |
| `inbox_invites` | off | Global author handles invitations from the decision inbox | Decision gates and global role check | Verify redemption once, revocation and audit trail |
| `paragraph_comments` | off | Members and invited readers discuss eligible passages | Member first-contribution hold, shared limits and paper blocks | Test lost anchors, abusive replies after admission and removal |
| `mentions` | on | Authorized participants address a reply to a paper colleague | Inbox, scoped directory and recipient checks | Test ambiguous names, revoked access and notification abuse |
| `issue_lists` | on | Invited participants see paper issues. The separate reader report feed is closed | Paper grants and filtered public error projection | Inspect closed errors and private list separation |
| `assignments` | on | Paper teams allocate work from their lists | Scoped task and participant checks | Test reassignment when a person leaves |
| `proposal_links` | on | Participants connect proposals to issues they address | Issue list gate and paper scope | Verify stale links and partial acceptance leave unresolved work visible |
| `paragraph_restore` | off | Paper participants can propose restoring an earlier paragraph | Issue list access, pinned revision, unique match and privacy checks | Rehearse concurrent edits, moved paragraphs and undo |
| `public_waiting_count` | off | Readers see a paper's open change count | Issue lists, count only, publication filter for numbered changes | Assess whether small counts reveal private activity |
| `reviewers` | off | Review for OSOS at /account/reviewers/ with private applications, practice and per-paper grants | Requires platform account upgrade and person mode. Dashboard uses review_requests, proposal_pages, inbox and inbox_invited | Rehearse a question, decline, grant and revocation before opening |
| `notifications` | off | Private notification centre at /account/notifications/ with unread count in the header, read from records the member may already see | Members only. Access is rechecked at read and at delivery. Needs the account database | Decide enablement, what each kind of notice says, and opt-out defaults |
| `email_digest` | off | Optional daily or weekly email digest with one-click unsubscribe and no tracking | Requires notifications, OSOS_SMTP_HOST and OSOS_SMTP_FROM from the environment and a private recipient mapping. Nothing is sent otherwise | Decide mail provider and sender, address verification, log retention and tracking policy |
| `review_requests` | on | Authors ask eligible colleagues for advice on a proposal | Inbox and proposal pages, scoped recipients, round-specific advice | Test revocation and expiry across rounds |
| `review_session` | on | Paper authors or maintainers work through one proposal at a time | Inbox, eligible paper and revision checks | Race decisions and check outstanding claims survive |
| `sentence_review` | off | Decision makers accept selected sentences | Eligible changes only, server validates selection | Compare resulting text and credit for mixed outcomes |
| `proposal_checks` | on | Senders see checks on their submission. Authors see round checks on the numbered page | Server-side checks on eligible submissions and decisions | Test stale bases, failed checks and clear recovery instructions |
| `proposal_pages` | on | Admitted senders and authorized reviewers see numbered proposals | Sender ownership and admission checks, paper grants, separate public copy gate | Verify isolation, mounted links and no access to reviewer discussion for copy-only senders |
| `proposal_rounds` | on | Owners request changes and senders revise the same proposal | Requires pages, current revision and a reason before any decision | Check stale requests, round history and separate admission of new proposals |
| `proposal_comments` | off | Members discuss a numbered proposal or [a released item or paragraph](../system/discussion.md) | Proposal pages need public copies. Public threads need moderation, a pinned release and human review of every message | Rehearse both uses before enabling this shared switch |
| `record_links` | off | [Propose and decide links](../system/record-links.md) | Reviewed English addresses, first look and target maintainers | Rehearse both directions and withdrawal before opening |
| `record_proposals` | off | English record proposals and decisions under /account/records/ | Reviewed snapshots and private ownership grants | Rehearse first look, mixed decisions and credit before opening |
| `proposal_inbox` | off | Inbox users see numbered proposal activity | Requires proposal pages and inbox access | Check deduplication and removed permissions |
| `paper_release` | off | Paper authors review accepted edits, credits, the full diff and open checks before confirming a numbered edition | Requires proposal pages, a pinned tag, the private edition journal and offline PDF printing | Rehearse FP-14 and retry a stale confirmation before enabling |
| `release_status` | off | Proposal readers see whether accepted words reached a release | Compares snapshots against released material | Verify partial acceptance, later edits and rollback |
| `copy_updates` | off | Additional workspaces can update copies. Released member copies already use open_copies for updates | Copy access, conflict and revision checks | Rehearse conflicting edits and preserve outstanding proposals |
| `public_copies` | off | Owners offer a save for public reading and comparison | Explicit consent, separate author first look, scan and snapshot isolation | Test withdrawal, reporting, cache removal and private later edits |
| `project_start` | off | Members draft a project and send it for a private first look | Upgraded accounts, separate site author, private storage and Git | [Rehearse J11](../system/project-start.md) and agree on hosting, credit and removal before enabling |
| `project_join` | off | Take a task or ask the project lead to join | Current public project release, scoped leads and upgraded accounts. Before enabling, verify that the automatic editor or say startup upgrade on the configured accounts database has added `returned` to the `project_requests` decision CHECK | [Rehearse project participation](../system/project-join.md) before choosing projects |
| `own_paper_from_this` | off | Eligible contributors start an independent paper | Accepted change and licence checks | Agree attribution, stewardship, storage and removal rules |
| `follow_inbox` | off | Eligible inbox users follow released papers and items | Private subscriptions and explicit release catalogue | Configure approved release input and test disappearing records |
| `record_watch` | off | Last opened version and grouped record updates | Following and matching released History | [Rehearse](../system/record-watch.md) with two members before opening |
| `record_new_slots` | off | Export eligibility and daily rotation for one fifth of the first page | Record watch and explicit human first look | Confirm allocation before SCALE-LIVE uses these fields |
| `following` | on | FOLLOW-01 gives members a private feed for people, papers, projects, ideas and problems | Personal session, filtered release and permitted discussion | Reconcile account menu, deletion and export with ACC-AUDIT, test unfollow |
| `profile_credits` | off | Immediate credit for the signed-in contributor and links to already public proposals and fixes | Requires accounts, a matching released profile for public links and existing publication gates | Confirm consent, pin OSOS_NOTE_PUBLIC, rehearse removal and sign-out |
| `error_pilot` | on | Signed-in members can report an English paragraph on the released Open science paper | Account-only receipts, paper-author review and checked fixes | Rehearse step 4 below |
| `record_merge` | off | Propose merging duplicates or splitting a record | Reviewed English snapshots and upgraded accounts | [Check two-sided consent and redirects](../system/record-merge.md) before opening |
| `record_adopt` | off | Record maintainers, adoption and small fixes | Upgraded accounts, reviewed English records, trusted first looks and independent stewards | [Rehearse](../system/record-maintain.md) before opening |
| `reader_reports` | off | Readers submit private paragraph errors, also gates notes below | Paper queue checks anchors and privacy, 5 per visitor and 60 total per minute, 500 waiting | Verify scanner, public tree, moderation, receipt and redacted outcomes |
| `journeys` | off | Readers gain extended forms and receipt follow-ups | Matching site setting for extended notes, receipt ownership | Test removal, appeal and second reviewer routing |
| `paper_reports` | off | Eligible reviewers submit structured reviews and readers can report reproduction | Account panel needs journeys and inbox, separate reproduction gate below, reviewed export | Check credit choices, version binding and aggregate-only results |
| `public_discussion` | off, preview only | Readers discuss eligible ideas, problems and questions | Matching site flag, preview-only check and approval before display | Requires a live implementation, moderation coverage and takedown drill |
| `moderation` | off | Members report content and people with safety access review it | Private safety tables (needs the platform account upgrade), report and appeal pages, moderation counts | Requires chosen human moderators, independent appeal coverage, evidence retention and approval before activation |
| `assistant_drafts` | off | Assistants deposit private drafts for a person to inspect and send | Deposit-only access, five received and five sent per day, 20 pending, seven-day lifetime, journeys, reports and decision inbox required | Test ownership, expiry, AI labels and personal confirmation |
| `platform_proposals` | off | Members submit OSOS code changes for private review | Decision inbox, receipt controls, code queue and bounded rounds | Isolate evaluation, appoint independent reviewers and test rejection |
| `forge_bridge` | off | Batch 11 mirrors approved paper activity to Forgejo readers | One-way release input and injected transport | Review destination, rights, redaction and retry behavior |
| `forge_push` | off | Batch 11 lets authenticated contributors submit patches by Git | Virtual refs in disposable storage feed private review | Validate adapter isolation, limits and cleanup before exposing transport |
| `outside_delivery` | off | Opted-in inbox users could get external alerts | Batch 11 adapter rechecks unread status, access and consent, deduplicates generic alerts | No transport supplied. Decide provider, costs, unsubscribe and retention first |

Other configuration bounds scope. `proposals.allow` lists Sandbox, Open science paper and Farsi plain texts. Only Open science paper has a released paper mapping (version 2). Practice is capped at 50 guests, 24 hours and six admissions per minute. Private and blind roots, reviewer file filters, project mappings and publish roots remain separate restrictions. `mention_agents` is empty and `assistant_kinds` allows nothing. Review each agent and allowed kind separately before populating either.

## Step 4 rehearsal · member error reports

Run `python3 -B tests/test_err_pilot.py` offline. This exercises the paragraph link, sign-in boundary, private queue, receipt, withdrawal, author decision and public correction with temporary configuration and synthetic releases in memory. The checked-in `error_pilot` is on. The test exercises independent account review with `inbox_decisions` off. Leave anonymous reader reports, note kinds, general receipt services, discussion and copy access at their existing settings.

- The paper builder and account service must agree on the switch. Rebuild the paper, contribution pages and paper bar together for a future change. Set `OSOS_NOTE_PUBLIC` to a trusted released HTML tree with the matching activity file and version pin. The builder never opens private notes.
- Start at the English Open science paper. The paragraph link returns through sign-in to `/account/errors/`. Check the quoted passage. Send privately and keep the receipt. The account page lists the sender’s own reports and accepts a code by POST. Withdrawal while waiting erases the report, evidence, quoted passage, AI disclosure and credit. The receipt keeps its withdrawn status. A copied code gives another account no access.
- The pilot uses current paper authors and maintainers as reviewers. A different human with that grant checks the private queue on the same account page. Dismiss spam, decline with a private reason, or leave the report waiting while preparing the fix through ordinary review and release. A paper block stops further reports. Test accounts are marked and their reports never appear publicly.
- After a newer release, check the original and changed passage at the same unique anchor. A human must confirm the fix and supply a separate public answer. Stop if the anchor moved, the paragraph is ambiguous or the release changed during review. `/edit/api/error-fixes` returns the answer, versions, paragraph anchor and opted-in pen credit only while the corrected passage still matches. The paper shows these beside the fix and on Errors. Default credit is “a reader”. A rollback or further edit hides the answer. The receipt preserves the outcome.
- The existing locked reader note file holds one private row per report, including terminal outcomes. Its limits are 500 rows and 32 MiB. No new schema or service is required. The account intake table records only a quota event. Reports share the 5 then 50 per rolling day limit with proposals and comments, including after withdrawal. The editor also limits report attempts to 5 per visitor and 60 overall per minute. A missing privacy scanner blocks new reports and publication.
- Pause new intake with the existing site pause or error-kind pause. Receipt access and withdrawal stay available during a pause. Turning off the entire pilot hides the account route and public answers. Preserve the queue for reconciliation. Check both stores after an interrupted write because the file and account transaction commit separately. The rehearsal does not prove deployment permissions, disk recovery or browser operation.

## Reader notes and other say intake

In `say/notes.py`, both `note_kinds` lists in `site/chipin.yml` are empty. Each ordinary kind needs explicit listing for the site, reader reports, receipt withdrawal (off), a positive answer period (seven days configured) and no active pause. No reopening dates are set. Validate the public reading tree and privacy scanner before opening. Notes go to a private queue capped at 500 rows with hashed receipts. Basic text is capped at 2,000 characters. A receipt can authorize withdrawal of waiting work. Test that a stranger cannot read or withdraw it.

| Kind | State | Who can send what | Existing protection | Before opening |
|---|---|---|---|---|
| `error` | off | Anonymous note route only. Members have a separate account form | Public target validation and private review | Staff correction triage and test duplicate reports |
| `wording` | off | Reader suggests replacement words | Private suggestion, extended form checks original passage | Test changes to the quoted text |
| `source` | off | Reader supplies evidence | Private review, extended source and relationship fields | Assign a checker for contradictory evidence |
| `unclear` | off | Reader identifies confusing text | Private queue with duplicate support | Assign someone to explain or revise it |
| `fault` | off | Visitor reports a site fault | Restricted target and privacy scan | Provide safe instructions for sensitive reports |
| `preference` | off | Visitor explains a design preference | Private feedback with receipt | State how feedback informs the decision |
| `ask` | off | Reader asks a question | Requires both journeys settings | Assign an answerer and protect existing Q&A |
| `check` | off | Reader checks a claim against a source | Both journeys settings and structured claim form | Verify claim references and contested findings |
| `data` | off | Propose data or a correction | Private receipt and source and licence fields | Check provenance and rights |
| `resources` | off | Offer time or resources | Private receipt and optional contact | Decide who follows up and when contact details expire |
| `mediated` | off | Share another person’s idea | Private receipt and explicit consent | Agree how to confirm permission and credit |
| `reproduce` | off | Reader reports a reproduction result | Both journeys and both paper report settings, constrained results | Rehearse version mismatch and reject identifying data |
| `code` | off, separate | Member submits a platform patch | Separate platform gate outside note_kinds, one branch and up to ten rounds | Test isolation, receipt rotation and rollback |

The data, resources and mediated forms require reader reports, both journeys switches, receipt lookup and withdrawal, inbox decisions with the inbox enabled, and the corresponding allowed note kind. The site-side journeys and paper report flags are off. Optional DOI lookup and the contribution meter are off, with no aggregate file selected. Keep lookup offline pending a privacy review. Check small counts before enabling aggregates. The site ask-to-join display settings are off and separate from the join service. Invited replies are closed on live. The read-only ideas view is on.

### Separate open writing list

`say/server.py` also recognizes the following `open_writing` kinds. All are listed for preview and **none for live**. These allow visitors to submit under a pen without an account. They wait for moderation. Limits include five messages per address per minute, 30 per pen per day, slow mode at 120 per hour and a 500-message queue. Test abuse handling, pen-based withdrawal and appeals before admitting any kind. Keep reporting available during pauses if this channel opens.

| Kinds | Live | Reader action | Protection | Before opening |
|---|---|---|---|---|
| `comment`, `challenge`, `reason`, `answer` | off | Discuss, dispute, give reasons or answer | Private queue and field limits | Staff replies and disputes |
| `idea`, `feature`, `topic`, `problem`, `solution` | off | Suggest records or work | Title checks and moderation | Assign triage and check duplicates |
| `offer`, `metoo` | off | Offer help or support a report | Pen and queue limits | Protect contact details and guard against inflated counts |
| `edit`, `proposal` | off | Suggest a record edit or proposal | Bounded submissions and review | Check stale records and explain the separate paper workflow |
| `report` | off | Flag a contribution | Separate report handling exempt from ordinary pauses | Name a safety reviewer and rehearse removal |

## Decisions for the author

- Keep reviewers off until the author confirms eligible released papers, staffing, practice criteria, time estimates, response targets, profile visibility and application retention. The pilot allows one application per account per paper and one follow-up question. Account deletion removes the application. Turning off intake hides the page and dashboard. Previously approved roles remain ordinary paper grants and require separate revocation. No AI or test accounts may participate.

- Step 1 opened on 20 December 2026 (author decision: free accounts may copy and propose), after the rehearsal passed at 375 and 1366 and tests/e2e_journey.sh step1 passed. Release pin: paper/open-science-civic-tech/v2. No purchase is required.

- Confirm ongoing coverage for the error pilot, including the release pin, queue access, human reviewers, response target, public credit and removal policy, including later renames or account deletion. Decide how to archive terminal receipts before the queue fills. Rehearse a rollback and review the public answers before reopening.

- Name the first paper moderator, backup and appeal reviewer. Set response and queue closure targets, and agree how long rejected material is kept.
- Decide separately who may grant access, share typing or accept a section. Keep those permissions closed until assigned.
- Approve public credit, snapshot removal and licence terms before public copies or independent papers.
- Defer external delivery, paid hosting or storage, external lookup and forge connections until their operators, privacy terms and costs are approved.

## Profile credit rehearsal

The English profile keeps the released record available without scripts. The idea links use public item addresses and the author's selected ideas. The paper link leads to the accepted wording. Passage sizes count whitespace-separated words in the accepted text, including retained wording. A split decision counts only the accepted sentences. Older decisions without that evidence show the change and date.

Keep `profile_credits` off. To rehearse it in a fixture, run `python3 -B tests/test_profile_ux.py`. The current account sees its own receipts at `/account/#credits` before the next export, even when there is no public profile yet. A held registration still waits for admission. On a released profile, the account menu checks the signed-in address and reveals **Edit profile** only to the owner.

When enabled, the no-store credit request checks the account, canonical paper, and matching released profile in `OSOS_NOTE_PUBLIC`. Only a separately cleared public proposal can get a live public proposal link. Named reviews and error reports each have a separate choice for linking to a profile. An approved review joins the public profile with the reviewed snapshot in `OSOS_APPROVED_REPORTS`. An accepted report links to the corrected paragraph only while its released text still matches. Neither historical names nor anonymous receipts establish an account link. Profile text and new public addresses still require the regular export and site release.

### Decisions for the author

Confirm profile linking, the public passage size, removal of old credits, and the pinned release before enabling this switch. Rehearse sign-out, removal, and a changed paragraph. Keep public copies and profile export separate from private proposals and error reports. No new service, expense or schema migration is required.

## Optional opening rehearsals

Run `python3 -B tests/e2e_rehearse.py all` from the checkout, or replace
`all` with one name below. Git needs Node on PATH or in `NODE`. With
Playwright and cached Chromium available, append `--shots run-one` for a
fresh directory under the sibling `osos-scratch-rehearse`. The runner
uses in-memory settings, databases and repository fixtures. It prints a
result per step and exits unsuccessfully on failure. The browser check
renders fixture responses offline at 375 and 1366 in light and dark.
Keep screenshots private and remove the scratch run after review.

On 20 December all eight fixture paths passed. The separate Qt WebKit
layout check passed at both widths in both themes with CSS variables
resolved for that engine. The screenshots cover selected screens. The
editor controls use fixture responses, the Git mirror is simulated and
the account checks use fixture identities. A complete two-login Chromium
run through the service remains outstanding. The REVIEWERS application
switch was absent from this revision. Existing review requests do not
open that path. Keep each option closed pending its own review.

### Decisions for the author

**First-pass review (`ai_review`).** A reviewer can ask for comments on
a paper. The labelled report goes to Discussion and a person must accept
any wording change. The local example costs nothing and cannot verify
evidence. Decide who may ask, who checks the sources and what limits to
set. An external provider would receive unpublished work and could charge
for it. Leave external access off and the budget at zero.

**Private LaTeX import (`latex_import`).** A member uploads a ZIP, checks
the conversion report and edits a private manuscript. A second member
cannot open it. The download includes Markdown and a basic LaTeX version.
Complex commands and figures can lose meaning, so keep the original.
Decide who can upload, how much storage to provide and when to delete it.

**Personal agent (`mcp_agent`).** A member gives an assistant limited
access to one paper and can revoke it. Suggested words wait for the member
to accept for manual use. They never change the paper automatically.
Decide which material may leave OSOS, whether seven days and 30 requests
per minute are appropriate and who reviews the activity log. Revocation
cannot retrieve text already shared.

**Git changes (`git_sync`).** A member compares changes from a verified
private repository with the latest release and brings them into their
copy. Sending a proposal is a separate action. Decide who verifies and
disconnects repositories and caps storage. A mistaken binding could expose
private work, and two edits to the same paragraph need a careful comparison.

For the next three steps, list only the chosen kind in the fixture’s
`note_kinds.live`. They need reader reports, journeys on both sides,
the inbox and its decisions, receipt lookup and withdrawal, a positive
answer period and no pause. The sender uses a private receipt without
needing an account. A person reviews the offer. Acceptance records a
reply and credit choice without posting the submission.

**Data (`data`).** A reader identifies a claim, supplies a public source
and describes reuse terms. Choose a checker and a rule for acceptable
evidence and licences. A working link can still point to sensitive data
or material that cannot be reused.

**Resources (`resources`).** Someone offers time, skills or equipment
for a project and may leave private contact details. Decide who follows up,
how long to keep contact details and who may authorize any expense.
An offer can create expectations of payment or access.

**Assisted contributions (`mediated`).** A helper submits someone else’s
words after confirming that person approved the wording and credit.
Decide how to verify consent and handle disputes or withdrawal. A helper
could misrepresent the contributor or reveal their identity.

**Logic map (`logic_map`).** Building with `OSOS_LOGIC_MAP=1` adds a
reading guide with links to claims, evidence and unresolved questions.
WLF keeps a restricted public view. Decide who checks links and gaps after
each revision. Readers could mistake a missing link for missing evidence.
Omit the variable and rebuild to remove the guide.
