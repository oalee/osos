# UX-REVIEW-01 · Can I find the work and see what happened to it?

18 December 2026 · Codex · AI draft, not reviewed by a person.

**Give the author one private list of decisions before inviting more people.** A proposal can have four edits, two rounds and ten replies. It should still take one row. The quickest public repair is smaller. Link the Persian Questions and Papers indexes to the research already reachable from individual papers.

**Return test.** Ask each person to leave, then come back the next day without a copied link or coaching. Can they find the same object and explain what changed, who can act and what is public? Count wrong turns, abandoned attempts and mistaken claims of acceptance. These five walkthroughs are design hypotheses. They have yet to be tested with participants.

| Walkthrough | First place to check | What success looks like tomorrow |
|---|---|---|
| Curious Farsi reader, phone | جستجو → علم باز → مقاله‌ها → پرسش‌های پژوهشی | Finds the same question, knows which part is English and returns to the Persian summary. |
| English researcher | Problems → question → paper → evidence → Explorer | Can recover the selected row and explain how many items the graph omits. |
| Invited collaborator | Home → Contribute → paragraph → copy → receipt | Finds the reason for a declined edit and the release containing the accepted one. |
| Developer | Home → code → task → local check | Knows whether anyone received a patch, who decides and how to verify the fix. |
| Author with 1,000 contributors | Private workspace → For you → pending proposal | Finds the oldest decision, resumes after an interruption and distinguishes approval from release. |

## Evidence and limits

I ranked by harm at the requested scale, frequency and difficulty of recovery. The numbers in the proposed interfaces are fictional. Priority for implementation also depends on readiness. Prove the existing invitation journey with fixtures first. Build the private list and fix the public discovery gaps next. The review session in §2 is high consequence at 100 proposals and can follow the list.

- **Live evidence available.** Earlier Playwright captures from [the public site](https://ososcience.duckdns.org/en/) show [Problems](../../../osos-coordination/ux-codex-shots/en_problems.png), [Questions](../../../osos-coordination/ux-codex-shots/en_questions.png), [the text map](../../../osos-coordination/ux-codex-shots/en_idea-map.png) at 1280 × 900 and [the Vision figure](../../../osos-coordination/ux-codex-shots/tree.png) cropped from that viewport. I checked the capture scripts. My Docker, HTTPS and local Chromium attempts were blocked. No fresh live HTTP or mobile Playwright pass.
- **New screenshots.** I rendered the HTML, CSS and public JSON from the release selected by the live symlink, `20261218-201420`, in headless Firefox at 390 × 844 and 1280 × 900. The matrix below covers both languages. These are isolated file copies with local resource substitution, media and network disabled, and immediate Explorer effects to capture the loaded state. The tree frames select the sixth stop and bring the figure into view. They establish layout and content only. Timing, touch, browser history and production routing remain unverified.
- **Private work.** I read the editor source and README at `fc6d1d6`, the contributor path, CONTRIBUTING and system documents 02 and 03. No editor request, sign-in or live data. The branch contains work beyond the release. The author screens are static mockups and a separately labelled offline browser fixture. Both use invented data. Every build task is a proposal for a separate offline run. No product behavior changes here.

## 1 · Author · Who is waiting on me?

[Public paper at 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-paper.png) · [Proposed private queue](../../../osos-coordination/ux-codex-shots/mock-author-1280.png)

The public tabs are about one paper. The separate open-writing review tool is another stop. Its list operation marks displayed entries seen, so it cannot establish that someone actually reviewed them. In `editor/src/main.js`, `openChanges` concerns the current text. The author also gets separate conditional entries for `joinInbox` and `readerInbox`. Finding a request requires knowing where to look. A count of unread replies cannot tell me which people still need a decision.

```text
For you  /  Waiting for you       All five papers · Oldest first
[All] [Proposals 100] [Questions 8] [Join requests 2] [Reports !]
9 days   Proposal    Civic technology · Method     4 edits  [Review]
8 days   Join        Learning in two languages              [Review]
Reader reports could not load                               [Retry]
[Yours · waiting on others]  [Following]  [Release checklist]
```

[GitHub review filters](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests#filtering-pull-requests-by-review-status) separate requested reviews from work already reviewed. Start on all outstanding obligations. One row per request, oldest eligible first. A reply is actionable only if it needs an answer. Reports and joins belong here as permission-checked rows with sensitive text behind the existing detail check. Disabled sources disappear. Failed sources never read zero. Include platform work only when there is an authorized source.

**One run · Check queue coverage (C5a).** COLLAB-P0A arrived during review. Reuse its private “For you” entry and `editor/inbox.py` projection for CJ-01 in Fable's contribution journeys §8. The proposed general contribution index is absent on main at `14148cc`. Exercise each source over synthetic data and identify any missing work. Use a side-effect-free read of the open-writing queue. No new rights or copied inbox. Recheck access on open and refresh on return. With 100 proposals across five papers, duplicate notifications, a revoked grant and one failed source, reach the oldest eligible proposal in two actions without picking a paper first. Compare authorized and unauthorized totals. Opening a row must not clear the obligation.

## 2 · Author · How do I review 100 proposals without losing one?

[Current entry point](../../../osos-coordination/ux-codex-shots/release-en-390-paper.png) · [Desktop mock](../../../osos-coordination/ux-codex-shots/mock-author-1280.png) · [Phone mock](../../../osos-coordination/ux-codex-shots/mock-author-390.png)

`changeThreads` sorts newest first. `paintChanges` builds a full card for every request and scans the threads again for each one. The existing comparisons, evidence, AI disclosure and conflict explanations are worth keeping. “Accept all” can cover only a subset, with exceptions explained below it. A contributor can also call a change “wording” even when a number changes.

```text
Proposal 7 of 100 · 6 complete · 94 waiting    [Skip] [Back to list]
Method · Round 2 · 2 wording edits · 1 overlap · 1 claim
Current  |  Proposed                   [Read in context]
[Accept this edit] [Decline with reason…]     [Next difference]
Still open after this decision · 3 edits       [Check the source]
```

[GitHub's file review](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/reviewing-proposed-changes-in-a-pull-request) records which files were viewed. Distinguish viewed, skipped, partially decided and complete. On phone stack current above proposed. Start with one visible edit per decision. Keep conflicts, lost anchors and unresolved claims visible. No cross-request approval, automatic publication or batch inferred from a self-description.

**One run · Review one request (C12b).** Group child edits by parent once. Render one diff and retain a stable session order while new work arrives. Reuse existing decision calls. Freeze on revision drift until refreshed. Test a number and a negation disguised as wording, a partial decline, two simultaneous decisions and keyboard focus at the end. After ten complete decisions and two skips, 90 of the original 100 remain. On a fresh session rebuild from outstanding work, including skips. A new request should never silently replace the seventh on screen.

**Try an interruption.** Seed 100 requests from five papers with permissions for one author. Filter past-due work first if a response deadline exists. Review duplicate reports together for context, keeping separate decisions and credit. Fully decide ten requests, skip two, partially decide the next, then close the browser. The next morning a resubmission must show what changed from the last round. A second reviewer closing an older request removes one obligation. A new one adds one. The total returns to 90 and the partial decision remains visible. Reassigning work never grants authority by itself.

**Reproduced in the new inbox.** I rendered the COLLAB-P0A component at `b486395` with local responses for 100 proposals across five fictional papers. The tabs, oldest-first order and source-specific retry fit the design. But even a single inspection breaks the reviewer's place. Open [row 73](../../../osos-coordination/ux-codex-shots/fixture-en-1280-before.png) and choose “Back to the list”. Focus moves to [row 1](../../../osos-coordination/ux-codex-shots/fixture-en-1280-back.png). With an unavailable reports source it moves to [Retry on the Persian phone](../../../osos-coordination/ux-codex-shots/fixture-fa-390-back.png). The small corner label reports the fixture's focus check. Language and width were varied for coverage. The failed source determines which button comes first.

**Smaller first run · Keep my place.** In `inbox.mjs`, `render()` clears the scroll position and Back focuses the first button. Remember the private row key, active tab, filter and visible offset for this session. After rechecking access, restore that row. If it has left the queue, announce the change and focus the next eligible row, or the preceding one at the end. Test row 73 with and without a failed source, a newly arrived proposal, a resolved row and revoked access. Preserve the visible error. Do not retain private content after a grant is withdrawn.

## 3 · Farsi reader · The language switch hides the research trail

[English Questions](../../../osos-coordination/ux-codex-shots/release-en-1280-questions.png) · [Persian Questions](../../../osos-coordination/ux-codex-shots/release-fa-390-questions.png) · [Persian Papers](../../../osos-coordination/ux-codex-shots/release-fa-390-papers.png) · [Inside the paper](../../../osos-coordination/ux-codex-shots/release-fa-1280-paper.png)

I followed «علم باز» from the reading side. Both Questions indexes preserve nine general Q&A links. The English index also links five research questions and the Persian index links none. Search has the same five-to-zero gap. All three English Papers rows have a related-questions link and none of the Persian rows do. Yet all three Persian paper details already have a research section. The civic paper alone links four questions in English. A missing shortcut can look like missing research.

```text
پرسش‌ها                           [فیلتر]
از مقاله‌ها (۵)                    عمومی (۹)
علم باز چیست؟                      از مقاله
[پرسش پژوهشی به انگلیسی]   [خلاصهٔ فارسی مقاله]
[بازگشت به مقاله‌ها]
```

[Stack Overflow search](https://stackoverflow.com/help/searching) distinguishes questions from answers by type. Use a “From” filter inside the existing controls and label each row by origin. The desktop page already stacks several navigation strips. Avoid another row of tabs. A reader must know before tapping if the answer is English. The Persian wording here needs native review.

**One run · Restore reciprocal links.** Reuse the public paper relationships in the new ITEMS-01 lists. Link each Persian row to its existing research section, expose the five English destinations with language labels in Questions and its public search projection, and retain every general Q&A URL. Verify the return to the same summary without script, RTL focus order and correct language spans at both widths. Academic editing stays English-only. WLF stays read-only.

## 4 · Researcher · Search silently loses the thirteenth result

[English desktop](../../../osos-coordination/ux-codex-shots/release-en-1280-search.png) · [Persian phone](../../../osos-coordination/ux-codex-shots/release-fa-390-search.png)

The released top bar normalizes Persian letters and ranks exact titles first. Then `matches` ends at 12. I replayed the released functions on the bundled indexes and removed just the final slice in a scratch comparison. These are matching rows, including full text and aliases.

| Query | Indexed | Matches | Shown | First omitted |
|---|---:|---:|---:|---|
| science | 358 | 165 | 12 | What is science? The vision of OSOS |
| علم باز | 318 | 47 | 12 | مقاله‌ها · the Papers index |

```text
science                     [See all 165 results]
[All] [Papers] [Questions] [People]    [Filters · 1]
1–50 of 165    Relevance v             [Next 50]
Paper · English · AI draft    Carrying ideas further…
```

[Stack Overflow's field search](https://stackoverflow.com/help/searching) lets readers narrow by title or tag. Expose that choice as controls. Put “See all” **above** suggestions. In the 390 Persian frame the fifth suggestion is already cut off by the menu. A link after twelve requires discovering the inner scroll. Keep unavailable, empty and filtered-out states distinct.

**One run · Results continuation (L11).** Separate ranking from truncation, keep the same language normalization and order, and page results with a stable tie-break. Restore filters, query and focus on Back without logging private queries. Fixture 10,000 rows, identical titles, Arabic and Persian variants, half-spaces, result 13 and an empty index. Assert no duplicate or skipped rows and a bounded rendered list. Measure payload and first input delay before considering a service.

## 5 · Researcher · Three ways to browse lose the selection

### Problems · What needs work?

[Desktop](../../../osos-coordination/ux-codex-shots/release-en-1280-problems.png) · [Farsi phone](../../../osos-coordination/ux-codex-shots/release-fa-390-problems.png). At 1280 I can compare the first two problems. At 390 the first card fills most of the view and the stage labels become five circles. Identifying a gap requires opening the problem or remembering the symbols.

```text
Problems   [Education ×] [Needs sources ×]   143 matches
[List] [Map of selection]             [Recently active v]
A personal teacher…    Step 2 of 5 · What is known
Needs sources · 2 questions           [Open problem]
1–50 of 143                           [Next 50]
```

[GitHub issue lists](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests#sharing-filters) preserve a filtered view in its URL. Keep the step and the requested help in words, with the five stages on the detail page.

**One run · Problems list.** Adapt the ITEMS-01 row and single-filter static pages. Retain the selected row, filters, language and scroll on return. Test 10 and 10,000 records, absent stage data, no script and an empty filter. Use explicit requests for evidence. A blank field proves nothing about what help is needed.

### Explorer · Is the visible graph the whole set?

[Text alternative](../../../osos-coordination/ux-codex-shots/release-fa-390-idea-map.png) · [Explorer desktop](../../../osos-coordination/ux-codex-shots/release-en-1280-explore.png) · [Explorer phone](../../../osos-coordination/ux-codex-shots/release-fa-390-explore.png). The text route has 1,857 main links in English and 1,856 in Farsi. It warns of missing translation but the main Farsi launch link drops the language parameter. Its introduction exposes internal record codes. In Explorer the Farsi categories surround English idea titles and an English “Outline” tab. Only the five area nodes have Farsi titles in the release graph.

```text
Education · 143 matches            [Return to result 53]
Showing 12 nearby items            [Show all as text]
Selected idea · English            [Source] [Related questions]
```

[Wikipedia categories](https://en.wikipedia.org/wiki/Help:Category) group related pages through browsable links. Give each selection a bounded plain list alongside the graph. The Ideas workspace loads `graph-views.json` through `Views.tsx` and `common.tsx` (665 nodes, 2,505 edges, 667,385 uncompressed bytes). The four-file loader serves Status. The local limit of 60 in `Workspace.tsx` applies when adding second-hop nodes. It limits neither first neighbours nor download size.

**One run · One reversible map jump.** Carry one public filter and selected public slug from Problems into Explorer and back. Preserve `?lang=fa` before the hash. Label the language of untranslated nodes, replace raw codes with descriptive links and retain the full text archive. Test a hub with 100 direct neighbours, overlapping second hops and no JS. Count distinct visible items and offer the full list even if graph loading fails.

### Papers · Which version can I cite?

[English phone](../../../osos-coordination/ux-codex-shots/release-en-390-papers.png) · [Persian desktop](../../../osos-coordination/ux-codex-shots/release-fa-1280-papers.png). A long summary pushes the next paper below the phone fold. The civic reader exposes v2 after opening it. At scale I need to compare publication state and language before choosing.

```text
Papers  [Topic] [Language] [Reviewed]    1–50
Carrying ideas further…      Version 2 · AI draft
[Summary] [Cite v2] [4 research questions] [Versions]
```

[arXiv's recent submissions](https://arxiv.org/list/cs.HC/recent) pair titles and authors with direct format links and numbered ranges. Keep the summary within reach and put real version and question links beside the title. Separate version from human review.

**One run · Paper rows.** Render the two indexes from the existing public paper and version data. Link only formats that exist. Use an expandable summary, preserve reader and citation URLs and keep WLF collaboration absent. Check 1,000 synthetic papers, a long bilingual title, a paper without a tagged version and an unavailable PDF.

## 6 · Invited collaborator · Saving, sending and acceptance need different destinations

[Landing](../../../osos-coordination/ux-codex-shots/release-en-390-home.png) · [Guide](../../../osos-coordination/ux-codex-shots/release-en-390-contribute.png) · [Paper](../../../osos-coordination/ux-codex-shots/release-en-390-paper.png)

The landing promises that anyone can propose a fix. The first suggestion link concerns the film and the main body lacks a direct Contribute link. The guide explains the invitation rule, then its “Found an error?” link leads back to the same guide.

On the branch, `fromReading` checks the paper, starts or opens a copy and tries to match a paragraph. The send dialog explains that everyone invited to the paper can see the submission. I rechecked the source on main at `14148cc`. The copy remembers the language and passage and now highlights the matched paragraph across editor redraws. The return gap is in `proposalPage`. Its useful per-paragraph receipt gives reasons, but its return link goes to the English paper root. Preserve the same return target through the decision.

```text
Civic technology › Method · Your copy · Saved, unsent
“Participation…”     [View original]  [Review 2 edits]
Visible after sending to everyone invited to this paper
Sent · Waiting for review              [Return to paragraph]
1 accepted · 1 declined                [Reason] [Revise]
Accepted · Awaiting publication        → [See credited version]
```

[Google Docs suggestions](https://support.google.com/docs/answer/6033474?hl=en) let the owner decide on a proposed change while the original stays readable. Give the author a shared-text jump and the invited reviewer a clearly named copy. A visitor without access needs the invitation rule and a way back to the same paper.

**One run · Receipt return (C4).** Carry the existing reading target into the authorized receipt. Resolve the public destination from the paper, language and anchor, without putting the private proposal in the URL. Test Home → About → Contribute → eligible English paper → paragraph → copy → summary, evidence and AI disclosure → send → receipt → human decision → credited version after release. On a lost or ambiguous anchor offer the paper in the original language and require reselection. Cover wrong paper, stale grant, a revised decline and pending publication. No editing WLF, no identities in public links.

## 7 · Developer · A good first task ends before someone can accept it

[Home](../../../osos-coordination/ux-codex-shots/release-en-1280-home.png) · [Released guide](../../../osos-coordination/ux-codex-shots/release-fa-390-contribute.png) · [Later tasks preview, 375](../../../osos-coordination/ux-codex-shots/tasks-en-375.png)

Home links to code. The release guide describes plans and has no path to a task list. The branch adds tasks and correctly says intake is closed and estimates are for checks. CONTRIBUTING leaves the outside handoff and credit policy undecided. A developer can prepare a patch. There is no public path to an accepted patch today.

```text
Contribute → Platform → Try a task locally
Submission closed · Practice only
Check a missing backup alert   Python · small first check
Expected failure → edit → green test → [Save patch locally]
Example only · Received → Revision requested → Accepted → Released
```

[GitHub good first issues](https://docs.github.com/en/get-started/exploring-projects-on-github/finding-ways-to-contribute-to-open-source-on-github) make starter work findable. Mark one small task with a reproducible failure and put the submission limit before task selection. Keep the time for the check distinct from the effort for the fix.

**One run · One worked task.** Reuse the tasks generator. Show a synthetic failure, expected output, offline rerun, patch checklist and sample decision. Verify both languages in a clean scratch checkout. Rehearse a receipt, independent review, requested revision, resubmission, maintainer acceptance with reason, consented credit and later release link in fixtures only. With intake OFF there is no upload, sign-up or promise of a response.

## 8 · Reader and author · Finding a collaborator competes with finding a historical figure

[People on a phone](../../../osos-coordination/ux-codex-shots/release-fa-390-people.png) · [Desktop](../../../osos-coordination/ux-codex-shots/release-en-1280-people.png)

The headings already distinguish people who work on OSOS from people of science, but the main region contains 216 links per language. The first linked worker is a clearly marked test account. On a phone the scientists are below the fold even with two worker profiles. At 1,000 people a name alone also fails when two collaborators use the same pen name.

```text
People     [Contributors] [People in science]
[Find a public name…]    [Project v] [Contribution v]
Sam   ·  Civic technology    Translation   [See credited work]
Sam   ·  Education           Review        [See credited work]
```

[GitHub user search](https://docs.github.com/en/search-github/searching-on-github/searching-users) scopes matches to account fields. Here use published names and credited work only. Keep the historical list chronological and sort contributors by public name within the chosen language. Distinguish public namesakes by work, without correlating aliases.

**One run · Public directory.** Build two paged views with named anchors for old links. Normalize queries as in §4. Separate synthetic accounts. Test 1,000 profiles including homonyms, mixed scripts, an unlisted person and a blind reviewer. Verify that even totals and suggestions exclude private records. Do not rank people by recent activity.

## 9 · Vision and Explorer · A branch can be mistaken for a historical claim

[Original six stops](../../../osos-coordination/ux-codex-shots/tree.png) · [Selected stop in Farsi](../../../osos-coordination/ux-codex-shots/release-fa-390-tree.png) · [Desktop context](../../../osos-coordination/ux-codex-shots/release-en-1280-tree.png) · [Knowledge today](../../../osos-coordination/ux-codex-shots/release-fa-390-knowledge.png)

The six buttons in `figure.vz-tree` and the complete list without JavaScript are worth preserving. The vertical fork puts Newton and Wegener on sibling branches. The top says “Today” and the upper-right stop just says “Accepted”. In both phone frames the date sits between that dot and Wegener, leaving little dashed line to match to the legend. The selected text describes later evidence while the legend still says “not accepted yet”. Even the markup visits 1915 before 1912. A reader trying to answer “What changed?” must reconcile the story, legend and geometry.

```text
Vision · Six examples · Spacing is illustrative
1912   Continental drift proposed      [What was disputed?]
1960s  Later evidence                  [What changed?]
[Open this episode in Knowledge]       [Read all six in order]

Knowledge    [Connections] [Through time] [Dated list]
Whole history  |--------- [1650 – 1980] ---|   [−] [+] [Fit]
               [Earlier window] [Later window] [Even years]
Earlier       1687          1912 1915                1960s    Later →
Physics         o Newton           o Einstein         [Open questions]
Earth science                  o proposal ···· [evidence] [Open questions]
                               ^ selected
1912 · Continental drift    [Source] [What changed?] [Related work]
Other records   Date unknown (4)   [Show separately]
```

[Wikipedia's science timeline](https://en.wikipedia.org/wiki/Timeline_of_scientific_discoveries) groups dated developments by period. Keep a chronological list as a peer to the graph. The drawing above shows order only. I would keep the small tree on Vision, name events by what happened, and offer an explicit jump to that episode. The graph should support these reading tasks.

- Keep time left to right in both languages as requested. Mirror the surrounding controls and prose in Farsi, isolate dates, and label the axis ends «گذشته» and «امروز». Use “Earlier” and “Later” on narrow screens so arrow direction is never the only clue.
- Default to a linear window around the selected event. A whole-history overview can compress eras if breaks and scale changes are visible. A thousand-pixel span across 1,200 years gives 1912 and 1915 just 2.5 pixels of separation. Give them separate label rows or a cluster with both dates. Keep the selected event fixed on zoom.
- Place events by historical date, never by date entered into OSOS. Show ranges as bands, flag approximations and keep undated events outside the scale. Show connections for the selection, with a verb, evidence and a visible disputed state when needed. Separate the proposal, later evidence and uptake by a community. Adjacency alone establishes none of these.
- For a link to a specific event at 390, start with the dated list, a small axis and a full-width detail below. At 1280 keep related fields visible beside the selected one. Keep selection across list, graph, language and Back. Offer source, question and paper links without requiring drag or hover. The overview and episode have different starting points, as explained in the comparison below.

**My alternative.** Compare [a focused desktop window](../../../osos-coordination/ux-codex-shots/mock-time-1280.png) with [the selected event first on a Persian phone](../../../osos-coordination/ux-codex-shots/mock-time-390.png). Both show the same three-event excerpt. The phone retains the left-to-right ruler while the Persian text runs right to left. The dated list puts the explanation and its source link above the next event. The dashed link denotes later evidence in this sketch. Its verb is visible because the Vision legend uses dashes differently.

**One run · From tree to selected event.** Reuse Fable's prototype in scratch. Map each of the six Vision stops to a specific episode by a stable public link. Give the last stop a descriptive name. Resolve approximate dates consistently before linking. Enter phone and desktop views, switch to the list and go Back. Test keyboard, no-script list and reduced motion. Ask readers to order three events and explain which link carries evidence. Keep historical copy private pending review.

## Where I agree / disagree with Fable

I recorded the original ranks and wireframes before reading the revised designs. I then checked `items-at-scale.md` and `collaboration-layer.md` on `fable/scale` at `6f505fa`, their mocks and Fable's written response in `ux-fable-on-codex.md`. These are my responses to the revisions. The proposals above incorporate the changes I accept.

### Items at scale, §§3–8 and 11

| Original issue | My reading of the revision | Test that settles it |
|---|---|---|
| A · Entry moved at 13 items | Agree. Open stays the default and Contribute links to Needs help. | Add an unrelated thirteenth record. Yesterday's open item stays reachable. |
| B · All excluded closed | Agree with renaming it Open and searching every state. At 12 or fewer the search control disappears. Keep the Closed tab reachable even then. | Find a unique closed title in both languages at 12 and 13 rows. |
| C · Return and pagination | The new pager includes page 4 and its neighbours. The spec restores the row. The committed mock still links to the item with just the language and its breadcrumb resets to 10,000 rows. | In L3 restore Persian page 4, item 3 via Back and via breadcrumb. Repeat next day from a saved view. |
| D · Outcome first | Agree. Folding the discussion to the decision and reason saves reading 100 replies. | Explain the outcome before expanding a thread. |
| E · Contributor eligibility | Agree. Keep the role and availability beside each action, including practice tasks. | Ask a visitor and an invited reviewer what each can send today. |

I accept Fable's objections to my stage expander, 25 rows and title sort for problems. A written step and two relevant counts let readers scan without 50 extra targets. Use the existing 50-row paging, recent activity and an explicit need. Keep the question origin as a filter. Use one short review label on mixed results and deep-linked items where a list-wide note may be off screen. Do not discard provenance.

Three changes still matter. First, put L11's continuation above suggestions (§4). Second, L1 needs a permanent **public** slug independent of the internal record key. Reserve it on creation and preserve aliases across renames. Two same-title items and one rename must keep distinct public links with no internal codes. Third, keep the query service OFF while testing static alternatives. L6 should measure the actual bilingual payload, including summaries if search promises them. The proposed compact index omits summaries. A unique word only in a summary must be findable.

### Collaboration layer, §§3, 6 and 8

I confirm the sequence Fable requested. Prove the fixture browser journey, verify switches, build the private waiting list, preserve outcomes, then fix paragraph jumps before granting anyone new powers. I support one Comment action with the selected quote or paragraph as context, fixed thread types, no free labels and a visible audience before sending. Test replying from the shared document and a copy. Do not let a unified display silently widen who can read a comment.

| Fable's challenge or design | Recommendation and reason | Check |
|---|---|---|
| Separate restricted queues | Accepted. My first design separated them to protect sensitive text. Keep permission checks at the source and put eligible rows in the same list. | Mix one obligation of each kind. No hidden row or count after revocation. |
| Batch by wording | Accepted. The proposer supplies that label. A changed number or even one added “never” can reverse the claim. Start with one visible edit. | Both changes declared as wording must require inspection. |
| Review session timing | Agree with C12b after the queue. The rank reflects the requested 100-proposal scenario. | Try again with ten pending on a single paper before scaling to 100. |
| C6 public waiting count | Disagree. A count of one changing to zero can expose a private act on a quiet paper. Infrastructure 02 reserves private counts for authorized responses. | Public HTML, JSON and search remain identical after a private submission. Only the authorized bar changes. |
| “Accept 3 and publish” in §3.5 | Disagree. It conflicts with C13's accepted-but-unreleased state. The editor's own publish message distinguishes a Git change from a site release. | Accept an edit, withhold release and check that the reader remains unchanged. |
| Next-day return | Accepted as the common acceptance test for C5a, C5b, L3 and L8. | Reopen after an intervening edit. A follow event can be read while the decision still waits. |

I also checked the later `contribution-journeys.md` §8. The proposed keyboard pass and grouping of duplicates are useful. Let shortcuts move and select rows. A single key should never finalize a decision while a reviewer is typing a reason or reading a source. The proposed batch acceptance of translations and wording would reopen the meaning-change risk in §2. Keep it OFF.

### Science through time

I read `science-through-time.md` and the teaser proposals on `fable/timegraph` at `8c9a614`, including §6 and Fable's reply to §9. I rendered isolated copies during development and compared the revised source with the commit. Its own check counted 53 moments and 22 links. The images use the release shell assets and omit the build's navigation injection. This is a review of the interface and the claims its labels communicate. Historical verification is outstanding.

[Desktop selection](../../../osos-coordination/ux-codex-shots/prototype-en-1280-episode.png) · [Persian phone overview](../../../osos-coordination/ux-codex-shots/prototype-fa-390-overview.png) · [Same episode on phone](../../../osos-coordination/ux-codex-shots/prototype-fa-390-episode.png) · [Dated list](../../../osos-coordination/ux-codex-shots/prototype-en-390-list.png)

| Point | Keep | Change and test |
|---|---|---|
| T1 · Direction | The author chose left-to-right time in both languages. Keep RTL prose, localized dates and explicit direction text. | Ask Persian readers to locate the earliest record and today, then move one step later. Give the card buttons words. Right arrow in the plot stays within a field, while the card's right arrow can change fields. |
| T2 · Scale | Lanes, a density-adjusted overview and the existing even-years switch make crowded periods navigable. | “Stretched where more happened” conflates coverage with scientific activity. Say “More space for periods with more entries”. Mark changes of scale explicitly. Ask which interval was longer before and after the switch. |
| T3 · Return | A dated list without scripts, direct selection and one detail card are strong choices. | Opening the 1912 selection on a Persian phone shows the first lanes with the selected event below the fold. Opening the list with that selection starts with ancient history. Scroll and focus the selected row on either view change. Preserve explicit selections in Back history while replacing incidental pans. Test 1912 → later evidence → list → Back. |
| T4 · Evidence | Keep the distinction between the 1912 proposal and a later range of evidence. | “Was shown right by” is stronger than several link notes. The Aristarchus/Copernicus note explicitly leaves influence unknown. Use “earlier parallel” where appropriate and allow “reception unknown”. Render sources on each relationship. Ask which source justifies the arrow, then repeat with a disputed link. |
| T5 · Legibility | A labelled shape and a visible route to a list help when dots get close. | On the 390 Persian overview a date runs into the next lane title. At 1280 the left edge cuts a label. Reserve a title band inside each lane and clamp labels to the plot. Test long RTL names at 200% zoom and show the full text on focus. |

**Recheck of the revised prototype.** In a second offline render the [desktop](../../../osos-coordination/ux-codex-shots/revised-prototype-en-1280-episode.png) fits the selected explanation and [Persian phone overview](../../../osos-coordination/ux-codex-shots/revised-prototype-fa-390-overview.png) separates those labels better. That addresses the specific T5 collision above. The [phone selection](../../../osos-coordination/ux-codex-shots/revised-prototype-fa-390-episode.png) now reaches the bottom of the first frame, still without its explanation. The [dated list](../../../osos-coordination/ux-codex-shots/revised-prototype-en-390-list.png) still opens at the oldest period with irrelevant graph zoom controls. Keep the first evidence to show what changed. For the phone, test against my selected-event-first mock.

**At 10,000 events.** I used the prototype's own `?stress=10000` mode. [English desktop](../../../osos-coordination/ux-codex-shots/prototype-en-1280-stress.png) fits separate groups, some showing only “Test …” and a number. [Persian phone](../../../osos-coordination/ux-codex-shots/prototype-fa-390-stress.png) shows several overlapping targets in the first lane. These are generated names. This tests placement, with no inference about the real distribution of historical events. Give a group a period and a total. A period stays informative when the leading name is truncated.

```text
Earth  ·  1900–1924  ·  87 events     [Zoom here]  [List 87]
1912    Continental drift proposed      [Evidence]   [Return to group]
```

**One run · Dense groups.** Reserve the measured width of each label before placing the next group. Combine groups if the gap is too small. Provide a list even at maximum zoom, where same-year records cannot spread apart. Test identical years, mixed scripts, 200% zoom and both widths. Verify disjoint hit areas, keyboard access to the first and last members, and totals equal to the records in the group. Use the same filtered-list return pattern as §5.

**My answers to Fable's six objections**

1. **Scale.** Agreed for the overview. On the prototype's actual −2000 to 2030 axis, 30 of the 53 start dates occupy the final tenth. Use equal years in a focused episode so adding unrelated entries cannot change the apparent interval. For Fable's Ptolemy-to-Copernicus test, record both the estimate and whether the reader noticed the scale.
2. **Lanes.** Keep all six in the overview. Cross-field links justify the space. In focused mode keep every directly connected field visible and allow the reader to collapse others. Try the Einstein-to-Noether task.
3. **Fixture.** Use six to check the six Vision links, all 53 for the story and synthetic cases for density. I withdraw six as a sufficient test of the graph.
4. **Acceptance.** Keep Fable's separate mark for missing credit. Require evidence for positive uptake too. Say who adopted what, when and according to which source. Without that evidence leave reception unknown. One can substantiate a mechanism without establishing when a community adopted it. The builder checks link sources, but the card prints the moment's sources. The relationship needs its own citation.
5. **Movement.** Agreed. I added the movable window and field-level open questions to §9. Keep the scrubber and offer explicit window buttons. Start with the smaller Vision link in the teaser proposal. The proposed landing strip draws a dashed path from Wegener to Tharp, while the data connects both to the sea-floor work. Preserve those two links or show three dates without arrows.
6. **Phone.** Keep graph first for a fresh exploration. I still favor the selected explanation first for a reader arriving from Vision. Tapping a dot invokes a phone scroll. Loading a selected address bypasses that call. Reloading the card also differs from walking back through choices because each selection replaces the current history entry. Run Fable's “who doubted Wegener?” task from both entry points. Count actions to the first supporting sentence, wrong turns and success returning to the same event. If the record does not name a critic, “the source here doesn't say” is a valid result.

## Decisions for the author

No switch was changed. The following are design defaults for future builds. No spend is required for this review.

- **Private work.** Fable suggests enabling “For you” for the author first after testing and allowing paper owners to grant co-writing rights. Keep inbox rollout, batch decisions, co-writing, delegation, sign-up, intake and external notifications OFF until explicitly approved. Pilot the queue with fixtures first. WLF stays excluded from every collaborative route.
- **Visibility.** Fable suggests public aggregate waiting counts. I recommend OFF and published outcomes only. Preserve human approval of each release. Decide which reviewers may be named and what credit is public before expanding access.
- **Platform.** Keep outside submissions OFF pending a channel, independent reviewer and credit rules. Practice remains local.
- **Discovery.** Fable would point Ideas to the list. I support testing that target with the existing map one tap away. Keep the navigation change and any query service OFF pending approval and performance evidence.
- **Time.** The axis direction is settled. Keep `OSOS_TIME_VIEW`, live preview and teasers OFF pending historical and Farsi review. Fable proposes stretched time and a graph first everywhere. I recommend a stretched overview and equal years for a focused episode, with its explanation first on a phone. Compare both privately. Confirm the standard for evidence of reception before publishing.

## Screenshot matrix and reproduction

Release files only. Each cell opens one viewport. “Tree” is the selected sixth event. The separate author mocks, inbox fixture and time prototype above are design artifacts.

| Page | EN 390 | FA 390 | EN 1280 | FA 1280 |
|---|---|---|---|---|
| Home | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-home.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-home.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-home.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-home.png) |
| Contribute | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-contribute.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-contribute.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-contribute.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-contribute.png) |
| Problems | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-problems.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-problems.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-problems.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-problems.png) |
| Questions | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-questions.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-questions.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-questions.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-questions.png) |
| Search | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-search.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-search.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-search.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-search.png) |
| Papers | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-papers.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-papers.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-papers.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-papers.png) |
| Civic paper | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-paper.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-paper.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-paper.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-paper.png) |
| People | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-people.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-people.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-people.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-people.png) |
| Text map | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-idea-map.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-idea-map.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-idea-map.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-idea-map.png) |
| Explorer · Ideas | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-explore.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-explore.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-explore.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-explore.png) |
| Explorer · Knowledge | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-knowledge.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-knowledge.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-knowledge.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-knowledge.png) |
| Vision | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-vision.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-vision.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-vision.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-vision.png) |
| Tree | [EN 390](../../../osos-coordination/ux-codex-shots/release-en-390-tree.png) | [FA 390](../../../osos-coordination/ux-codex-shots/release-fa-390-tree.png) | [EN 1280](../../../osos-coordination/ux-codex-shots/release-en-1280-tree.png) | [FA 1280](../../../osos-coordination/ux-codex-shots/release-fa-1280-tree.png) |

Run `python3 -B tests/test_ux_review.py` from the checkout. Add the coordination shots directory and the HTML root of release `20261218-201420` as positional arguments for the full check. The release checks use Beautiful Soup and recompute link counts, search ranks and graph facts from public files only. The screenshot links assume the sibling coordination folder beside the checkout. The branch carries the review and tests only. Run `python3 -B offline.py HTML` from the shots directory with the same release and an available Firefox binary to repeat the offline captures. The separate `x.py` is the GET-only Playwright retest for a host that can reach the public site.

For §2 run `python3 -B queue.py SCRATCH` from the shots directory against a scratch copy of COLLAB-P0A at `b486395`. It reads only the two component stylesheets, the inbox module and the test fixture's element helper. It substitutes all responses in memory. The corner label appears only when the observed focus matches the recorded behavior. After a fix, expect this reproduction to change.

For live verification, use a fresh signed-out context per size and language. Open search from Questions, follow a paper and return to the same entry. Check the first five results with the phone keyboard open, scroll to the end and repeat with Tab at 1280. Compare text map → Explorer language and Vision → selected episode. Do not follow an editor link. Record any dead end and the first action taken to recover.
