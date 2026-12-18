# UX-REVIEW-01 · Can I find the work and see what happened to it?

18 December 2026 · Codex · AI draft, not reviewed by a person.

**Build the author's private list first.** A wider invitation makes the cost of a lost reply worse. In parallel, fix the five missing routes for Persian readers. Measure success by asking someone to return tomorrow and locate the same question, proposal or decision without help.

## Evidence and limits

Independent walkthrough, not participant research. I examined the released HTML under both languages (release 20261218-201420), search data, Explorer and editor source at fc6d1d6, editor/README.md, contributor-path and system documents 02 and 03. No sign-in or editor requests. The release and branch differ. In particular, tasks and the reader-to-writer handoff are follow-up work. Reuse them. All large counts in wireframes are synthetic. Rank reflects consequence, frequency and how hard recovery is.

Screenshot links resolve beside the coordination copy. The first three English indexes and tree are existing Playwright captures from the live origin at 1280 × 900 (tree cropped to figure). Other shots are prior integration evidence at 375 × 800 or 1366 × 900, including one full scroll. Sandbox DNS and browser startup failed and Docker approval failed. No fresh HTTP or exact 390px verification. Do not infer a 390px layout failure from 375px. For a repeat capture use ux-codex-shots/x.py in the specified Playwright container. The editor findings rely on source only.

## 1 · Author · There is no single answer to “who is waiting on me?”

[Paper entry](ux-codex-shots/paper-en-1366.png). The public paper has Changes and Discussion. In editor/src/main.js, openChanges is about the current text, joinInbox and readerInbox have separate permission-dependent buttons. Neither a public dashboard nor a count of unread events tells an author which decisions still block someone. With 1,000 contributors even finding the paper becomes part of triage.

```text
My decisions    [All my papers v]    Oldest first
Paper proposals 100    Questions 8    Platform reviews 3
  9 days   Civic technology · Method   Check evidence   [Review]
  8 days   Civic technology · Abstract Wording only    [Review]
Restricted queues     [Reader reports] [Join requests]
Last refreshed 14:02   Platform reviews unavailable   [Retry]
```

[GitHub review filters](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests) distinguish requested review from general activity. Use “owes a decision” as the default. Group child suggestions under one request. Show waiting-on-contributor separately. Keep safety text, identities and even unauthorized totals out. Disabled sources disappear, failed ones never read zero.

**One run · Private queue prototype.** Build a read-only view over synthetic source adapters and existing review destinations. Include a separate release checklist link for authorized owners. No new grants or replicated inbox data. Test 100 proposals across five papers, duplicate events, revoked access, inaccessible reports and an unavailable source. Refresh after return. Pass if the oldest eligible request is reachable in two actions without opening a paper first.

## 2 · Author · The hundredth proposal is buried in the first ninety-nine

[Changes entry point](ux-codex-shots/paper-en-1366.png). changeThreads sorts newest first. paintChanges renders each full card, scanning threads again per change. It already handles before/after, AI, evidence, unplaced text and conflicts. “Accept all” can cover only a subset. After interruption I need the next unresolved decision and the exact scope of my click.

```text
Review 7 of 100    6 complete   [Skip for now] [Return to list]
Method · 2 wording edits · 1 overlap · 1 claim needs evidence
Current  |  Proposed          [Open source] [Show context]
[Accept 2 wording edits]    [Decline with reason…]
Still open  1 overlap       [Review overlap]
```

[GitHub file review](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/reviewing-proposed-changes-in-a-pull-request) lets reviewers mark files viewed. Keep viewed, skipped and decided distinct. On phone stack current above proposed, keep the heading and decision scope visible.

**One run · Review one request at a time.** Index suggestions by parent once, render one diff, keep a stable ordered session and resume position in memory. Reuse existing decision calls. Never accept across requests. Freeze actions on revision change until refreshed. Test skip, partial acceptance, unresolved claim, conflict, concurrent decision and keyboard focus at the end. A new arrival must not move item 7. After ten decisions and two skips, 90 remain if all ten were fully resolved.

## 3 · Farsi reader on a phone · Changing language removes the research trail

[English Questions](ux-codex-shots/en_questions.png) · [Persian Papers](ux-codex-shots/fa-papers.png). In released main content, /en/questions/ has five research links, /fa/questions/ has zero. Both retain ordinary Q&A. All three English paper rows link to related questions, none of the Persian rows do. A reader starting with علم باز can reach a summary yet miss the research question behind it.

```text
پرسش‌ها
[پرسش‌های عمومی]  [پرسش‌های پژوهشی (۵)]
علم باز چیست؟
[خلاصهٔ فارسی]  [متن پژوهشی به انگلیسی]
[بازگشت به مقاله‌ها]
```

[Stack Overflow search](https://stackoverflow.com/help/searching) separates questions and answers by type. Distinguish public explanations from research questions even when their titles coincide. Say where the language changes before the tap. Offer a Persian summary only where it exists.

**One run · Repair reciprocal links.** Generate both lists from the same public paper relationships. Retain every existing Q&A URL. Add a labeled English destination for missing research translations, isolate English spans and preserve the return link. Check all five links and each paper at 390 and 1280, RTL focus order and no-script navigation. Keep academic editing English-only. WLF remains read-only.

## 4 · Researcher · Search silently loses the thirteenth result

[Persian results](ux-codex-shots/search-375.png). The matches function in shell/topbar.js normalizes Persian forms and ranks titles well, then slices to 12. Count case-insensitive title substrings in the released search arrays and “science” alone finds 38 of 358 English rows, “علم” 19 of 318 Persian rows. These are lower bounds on matches, not unique studies. Rewording a query to force an unseen paper into the menu is guesswork.

```text
science                         [See all results]
[All] [Papers] [Questions] [People]    [Language v]
1–25 of 83    Relevance v             [Next 25]
Paper · English · AI draft   Carrying ideas further…
…open science as civic technology…    [Related questions]
```

[Stack Overflow's field search](https://stackoverflow.com/help/searching) lets a reader narrow by title or tag. Expose common choices as controls. Keep the header fast and place “See all” before suggestions. At 390 show two lines and a filter button with active count. Distinguish unavailable, empty and filtered-out results.

**One run · Results continuation.** Split ranking from truncation, reuse language normalization, page the same public results with stable tie-breaking. Keep filters and page on Back without logging private queries. Fixture 10,000 rows, identical titles, Arabic/Persian letter variants, half-spaces, a match at 13 and an empty index. Assert no duplicate or skipped rows and bounded rendered list. Measure payload and first input delay separately before choosing a new search service.

## 5 · Researcher · A map, a catalogue and a problem page answer different questions

[Problems](ux-codex-shots/en_problems.png) · [Text map](ux-codex-shots/en_idea-map.png). Problems spends most of its first screen explaining two entries and their stages. The text alternative already contains 1,857 main links in English and 1,856 in Farsi, with English group headings in Farsi. Explorer /explore/#/ideas has area groups and a local graph limit (Workspace.tsx, default 60). Explorer loads graph, records, projects and status together (810,411 bytes of uncompressed JSON in this release, explorer/src/data.ts). Capping the visible nodes does not cap that transfer. A local graph cannot tell me how many other education problems need evidence. The paper index's three summaries work today but will push later papers far down.

```text
Problems   [Education ×] [Needs evidence ×]   43 matches
[List] [Map of selection]             [Sort by title v]
A personal teacher…   Evidence needed    2 questions
  [Open problem]  [Show stages]          [Related papers]
1–25 of 43        [Next]       Map shows 12 neighbours
```

[GitHub issue lists](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests) combine filters and reproducible result URLs. Give each existing door its own default. Papers prioritize review state and version, Questions the distinction in §3, Problems the next missing step. Preserve the full text route for archival use.

**One run · Pilot on Problems with ITEMS-01.** Add a compact expansion and a selected neighbourhood link to the existing list work. Preserve selected row, filters, language and scroll on return. Label total versus visible neighbours. Generate static next/previous links. Test ten and 10,000 records, missing stage data, no JS and an empty filter. Do not infer “needs evidence” from a missing field.

## 6 · Invited collaborator · “Saved” and “sent” need different destinations

[Paper](ux-codex-shots/paper-en-1366.png) · [Contribution rules](ux-codex-shots/contribute-en-1366.png). The landing body links Papers and About but has no direct contribution link. On the branch, fromReading checks the grant, opens a copy and tries to match a paragraph. The button then changes among Propose, Go to my copy and Send for review. proposalPage is a useful receipt. The risk is returning through the article tomorrow and missing either a saved draft or one rejected paragraph. The author's role also needs its own destination (COLLABAUDIT).

```text
Civic technology › Method     Your private copy · saved, unsent
“Participation…”   [View original]   [Review and send 2 edits]
After send   Waiting for review        [Return to paragraph]
After review 1 accepted · 1 declined   [Read reason] [See version]
```

[Google Docs suggestions](https://support.google.com/docs/answer/6033474?hl=en) keep the proposed wording and decision close together. Keep the public paragraph link clean. Show private status only after authorization.

**One run · Resume the handoff.** Link landing → Contribute → eligible English paper → paragraph → copy → summary and AI disclosure → send → receipt → human decision → credited version when released. Add a resume strip to the authenticated view using existing status data. Send authors to shared wording. For missing anchors offer passage search and require reselection. Test stale grant, wrong paper, lost anchor, partial decline with reason and pending publication. No editing WLF, no identities in public links.

## 7 · Developer · A good first task ends before someone can accept it

[Task list](ux-codex-shots/tasks-en-375.png) · [Farsi contribution page](ux-codex-shots/contribute-fa-375.png). The released landing links straight to code. Follow-up tasks correctly say intake is closed and estimates are for checks. CONTRIBUTING.md still leaves the handoff undecided. A person can invest an afternoon before learning nobody can receive the patch.

```text
Contribute → Platform → Try a task locally
Check a missing backup alert   Python · small check
Submission closed · practice only      [Open fixture]
Expected failure › change › green test › [Save patch locally]
When open   Received › Changes requested › Accepted › Released
```

[GitHub good first issues](https://docs.github.com/en/get-started/exploring-projects-on-github/finding-ways-to-contribute-to-open-source-on-github) make starter work findable. Here, separate time to verify the issue from time to solve it. Show the boundary before task selection.

**One run · One worked task.** Reuse the tasks generator. Show one synthetic failure, expected output, offline rerun, patch checklist and a sample decision with credit. Check both languages and a clean scratch checkout. With intake OFF there is no upload or sign-up. With a fixture-only channel rehearse receipt, independent human review, changes requested, resubmission, maintainer acceptance and a later release link. An outside contribution cannot currently be accepted through this public path.

## 8 · Reader and author · Finding a collaborator competes with finding a historical figure

[People, earlier full scroll](ux-codex-shots/fa-375-people.png). The released /en/people/ already separates “Who works on OSOS” and “People of science” by headings, but puts 216 links in one main region. Even the test profile sits among current workers. A thousand profiles will make scrolling between those headings costly.

```text
People     [Contributors] [People in science]
[Find a public name…]    [Project v] [Contribution v]
Sam   ·  Civic technology    Translation   [See credited work]
Sam   ·  Education           Review        [See credited work]
```

[GitHub user search](https://docs.github.com/en/search-github/searching-on-github/searching-users) scopes matches to account fields. Use only published names and credited work here. A pen name is sufficient. Never suggest that two names belong to the same person.

**One run · Public directory.** Build two paged views with named anchors for old links. Normalize queries as in §4. Separate synthetic accounts. Test 1,000 profiles including homonyms, mixed scripts, an unlisted person and a blind reviewer. Verify that even totals and suggestion data exclude private records. No activity leaderboard.

## 9 · Vision and Explorer · A branch can be mistaken for a historical claim

![Six moments in the vision tree](ux-codex-shots/tree.png)

The six selectable moments in figure.vz-tree make a good introduction. The vertical fork puts Newton and Wegener on sibling branches. The top reads “Today” yet the upper-right stop says only “Accepted”. The dotted segment is keyed to pending acceptance. Ask what was accepted and by whom before revealing the caption. At graph scale, geometry alone could imply influence, consensus or a precise elapsed interval.

```text
Knowledge   [Connections] [Through time] [Dated list]
Earlier       1687       1912 1915                1960s   Later →
Physics         o Newton        o Einstein
Earth science              o proposal  ·········· [new evidence]
                           ^ selected           [Open questions]
1912 · Continental drift   [Source] [What changed?] [Related work]
Other records   Date unknown (4)   [Show separately]
```

[Wikipedia's scientific timeline](https://en.wikipedia.org/wiki/Timeline_of_scientific_discoveries) groups dated developments by period. Keep a chronological list as a peer to the graph. Retain the small vertical tree on Vision with a “Sketch, spacing is illustrative” caption and a deep link from the selected event. In Explorer use a linear left-to-right time axis even in Persian. Use RTL controls and text around it, isolate dates, label both ends «گذشته» and «امروز». The diagram above shows ordering only. On a real linear scale 1912 and 1915 need separate label rows.

**One run · Six-event fixture only.** Reuse the selected event across graph and list. Show event dates separately from OSOS edit dates, ranges as bands, approximate dates as approximate, undated entries outside the scale. Label each sourced relationship with a verb. Draw no inferred causal edge. Split a proposal from later evidence and name the specific claim supported. Hold historical wording for review. Default to the selected field plus one adjacent field. At low zoom cluster by period with counts. At 390 start with the dated list and a small axis, Previous/Next and a full-width detail below. Avoid drag-only controls. Test keyboard, reduced motion, RTL, zoom collisions, selection after Back and plain links without script. Ask readers to order three events and explain which connection has evidence.

## Decisions for the author

- Keep external platform intake OFF until a channel, independent reviewer and credit rules are chosen. Use the fixture in §7 first.
- Keep wider grants, delegation, public sign-up and external notifications OFF. Decide who can see and decide each queue and handle appeals before adding reviewers. No paid infrastructure proposed.
- Keep any new historical assertions and time view OFF pending source review and a decision on what counts as acceptance. Pilot the six events privately. WLF remains outside collaborative editing.

## Where I agree / disagree with Fable

I wrote the ranking independently. This first comparison concerns the working items-list.html and item-page.html prototypes in Fable's scale checkout and the existing contributor-path design. These are design comments for Fable to accept or reject with a reason. No implementation approval is implied.

| Point | Keep | Change and test that settles it |
|---|---|---|
| A · Entry | Counted tabs, removable filters and compact rows. The 375px Persian mock gives help needed a visible label. | The prototype changes from All to Needs help at 13 items. A reader can lose an item overnight when an unrelated one arrives. Make the ordinary door stable and deep-link from Contribute to Needs help. Try finding yesterday's answered question in lists of 12 and 13. |
| B · Scope | Distinct active, new and closed views. | The mock's All predicate excludes closed items. Even “see all” after an empty search can hide the intended result. Include closed or rename to Open and offer Search all states. Test a unique closed title in both languages. |
| C · Return | List state belongs in the address. | In the mock the breadcrumb resets to 10,000 items. The pager omits the current number at page 4 of 20 and therefore loses aria-current. Keep the current number and restore the row via both Back and the breadcrumb. Try a filtered Persian page 4, item 3, then return. |
| D · Item | One path, discussion with outcome and grouped links tell a useful story. | A reader needs the outcome before the transcript. Put the latest decision and reason above a collapsed thread. Test whether a newcomer can explain why a 100-reply thread ended before opening it. |
| E · Contribution | Separate paper and platform tracks, use the paragraph as the entry point, preserve the Persian plain-language track. | Show what can actually be sent before asking for effort. Ask a signed-out developer and an invited reviewer what each can send today. A prepared patch and a delivered proposal should elicit different answers. |

## Reproducing the evidence

Run `python3 -B tests/test_ux_review.py SHOTS HTML` with the coordination shots directory and the static HTML root of release 20261218-201420. Without arguments only the document structure is checked. The optional snapshot checks reproduce counts, not user behavior. For the phone retest use a 390 × 844 viewport, switch from Persian Questions to a paper and back, and verify that mixed-script titles, result counts and the return target survive. At 1280 × 900 repeat by keyboard. Record any dead end and the first action taken to recover.
