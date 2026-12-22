# Five ways through the site

22 December 2026 · Codex · AI draft, not reviewed by a person.

**The biggest break is Following.** On the checked-in settings the account menu offers it, but the
account page returns 503. On a narrower problem a separate Follow control works in this browser.
A person who changes devices will lose sight of that choice. No setting or permission changed in this work.

## What was measured

These are the [five stories](experience.md#2-five-stories-every-page-must-serve) against main
`80dea2f8` plus the fixes below. The [editor settings](../../editor/config.json) enable open signup,
copies, numbered proposals, rounds, checks, inbox, sequential review, invited reviews, issue lists,
assignments, proposal links, mentions, review requests, member error reports and following.
Public discussion, general reader reports, joining projects and release status remain off.
The [writing settings](../../site/chipin.yml) have no open public submission kinds.

The links show **offline Qt WebKit captures** of the generated page or synthetic account response.
Times are median milliseconds to render that one state in memory over three runs, including layout and
painting, excluding fixture generation and PNG encoding. Local styles are inline. The two paper captures
run the reading script with a compatibility shim for older WebKit. Other client scripts, shared bar
injection and network loads are omitted. These are useful for inspecting the words and layout only.

| Walk and captured state | 375 × 812 | 1366 × 900 | Scripted clicks |
| --- | ---: | ---: | ---: |
| Curious visitor · opening claim | [56.2 ms](../../dev/shots/2026-12-22/journeys/curious-375.png) | [31.5 ms](../../dev/shots/2026-12-22/journeys/curious-1366.png) | 6 |
| Learner · lay summary | [54.9 ms](../../dev/shots/2026-12-22/journeys/learner-375.png) | [30.2 ms](../../dev/shots/2026-12-22/journeys/learner-1366.png) | 7 |
| Careful reader · private decision | [3.5 ms](../../dev/shots/2026-12-22/journeys/reader-375.png) | [3.3 ms](../../dev/shots/2026-12-22/journeys/reader-1366.png) | 6 |
| Researcher · first look | [5.3 ms](../../dev/shots/2026-12-22/journeys/researcher-375.png) | [4.8 ms](../../dev/shots/2026-12-22/journeys/researcher-1366.png) | 9 |
| Contributor · replication problem | [12.9 ms](../../dev/shots/2026-12-22/journeys/contributor-375.png) | [12.0 ms](../../dev/shots/2026-12-22/journeys/contributor-1366.png) | 11 |

**Full Chromium timings await Claude’s osos-pw run.** Click counts above count explicit activations in
the scripts, including other participants. Typing, choosing a select option, scrolling and opening a
starting link are separate from clicks. The runner records cumulative milliseconds and clicks at each
step from the initial navigation, excluding screenshots. It includes page and handler waits, with no
simulated reading time. The 30 second alarm on the first walk can detect a slow path. Only an unprompted
newcomer can establish whether the claim is understandable in that time.

## 1. A curious visitor checks a claim

[Walk](../../tests/journeys/curious.py) · Open the English paper from a shared link, choose **In short**,
then **Sections → What exists today**. Read the example in §3.3, open citation 12, close the source and
choose **Limits**. The cited eLife example describes publication with reviews. The proposed civic process
has yet to be tested on readers. The example alone cannot tell us whether it helps.

1. **High** — Knowing to look in §3.3 still requires a guide. Connect the plain claim to the exact
   passage and evidence, with a separate assessment of uncertainty. Track in `JOURNEYS-EVIDENCE`.
2. **Medium, fixed** — The first screen hid the lay summary inside About and left limitations in the
   section list. Two direct links beside the claim now use the paper’s actual headings. They disappear
   when a heading is absent.

## 2. A learner follows a question

[Walk](../../tests/journeys/learner.py) · Open **About this paper → Formats and sources**. Choose
**New to the subject** and read the plain example. Return to the selector and choose **Some background**
for Research questions, then **Expert → Academic text → Sections → A proposed evaluation**.
The thread is how someone might test whether review helps.

1. **High** — The level control reorders links. It takes two disclosures to find it and the learner must
   reconnect the question to §8. Keep the question visible across levels and link the example to the
   study design and back. Track in `JOURNEYS-DEPTH`.
2. **Medium, fixed** — The research questions link landed on a closed disclosure. Following it now
   reveals the questions, including on entry with that fragment.

## 3. A careful reader questions one sentence

[Walk](../../tests/journeys/reader.py) · A signed-in member opens the last paragraph of the introduction,
chooses **Contribute → Report an error**, adds a concern and source, then sends privately. The receipt
shows the report is waiting. A second session declines with a reason. The reader returns through
**All my reports** and checks the same outcome by receipt. Another member cannot retrieve it.
Acceptance would require a corrected passage at the same place in a newer release.

1. **Medium** — The reader must know that Contribute contains the report action. Give eligible paragraphs
   a direct entry point while retaining sign-in and the exact passage check. Track in `JOURNEYS-REPORT`.
2. **Medium, fixed** — An empty reports page led with a receipt field. It now links back to the paper,
   explains the paragraph action and clarifies that a receipt finds one report. The member can see
   decisions without entering a code.

## 4. An author reviews proposals

[Walk](../../tests/journeys/researcher.py) · From **First look**, admit two synthetic submissions.
Open the editor inbox and **Read proposals one at a time**. Accept the first edit and decline the next
with a reason. Inspect the second proposal’s claim and source, then ask for changes before deciding any
of its paragraphs. Reopen the first proposal as its sender to check partial acceptance and credit.

1. **High** — The review queue cannot produce a credited v3. Give authorized authors a separate review
   of eligible edits and credits before a human release decision. Track in `JOURNEYS-RELEASE`.
   The Step 2 bird manuscript deliberately simulates drift from v2 to v4. Its synthetic versions do
   not describe the public paper. No publication is simulated or attempted.
2. **Medium, fixed** — An empty queue could be mistaken for publication. The completion message now
   explains that accepted edits enter the manuscript and release is separate. First look is screening.
   A request for changes returns the whole proposal and disappears once a paragraph has been decided.

## 5. A contributor wants to help

[Walk](../../tests/journeys/contributor.py) · Choose **Problems → Hard to check → Proposals → Results**.
Inspect the related projects and help needs, then open the narrower replication problem. **Help with
this problem** lists sources as closed and a human check by invitation. Follow in this browser, verify
persistence after reload and find the Atom link. Check the proposal opening and account Following.

1. **Blocking** — The checked-in configuration lacks `follow_release_api`. The real handler returns
   503 with those settings. Independently, the four broad topics are outside the current item catalogue.
   Verify the approved release mapping and cover both levels in `JOURNEYS-FOLLOW`. A separate offline
   control supplies a synthetic catalogue and checks member isolation, follow, unfollow and the missing
   parent. The timed walk uses no such override on the current configuration.
2. **High** — Problem proposals and project joining are closed. A project card can name a need without
   a reachable person. Show an accountable contact, allowed next step and opening conditions per need.
   Track in `JOURNEYS-HELP`. The item’s error link goes to the open paper, so the script now names the
   paper explicitly. The static label still needs the same correction in the page generator.
3. **Medium, fixed** — The account 503 used to show raw JSON. It now offers **Try again** and **Your
   account**, preserving the status and API. The item Follow control explains device visibility and
   links to the browser’s Following filter after selection.

## Repeat the walks

Run the offline checks with `python3 -B tests/journeys/test_journeys.py`. In osos-pw use a network-disabled
container, cached editor dependencies at `editor/node_modules` or `NODE_PATH`, and write access to the
shots directory and the sibling scratch directory specified in the builder instructions.

```sh
for story in curious learner reader researcher contributor
do
  python3 -B "tests/journeys/$story.py" || exit 1
done
```

Each story uses fresh contexts at both widths. The Step 4 router intercepts requests, handles session
cookies and converts local navigation redirects to fresh GETs. Auxiliary API checks use a public tab
in the same context to respect the private pages’ content security policies. Unknown routes are traced.
The scripts print JSON and write `<story>-<width>.json` plus named PNG checkpoints beside the captures.
The receipt is masked. All participants and decisions are synthetic. No runtime service was inspected.

## Decisions for the author

No new access is requested. Confirm the approved release catalogue with the operator before enabling
account follows against it. Keep public submissions, joining and publication under their existing approvals.

[Public inventory](../board/inventory.yml) · Search the task IDs above for acceptance checks.
