# Can I send this change with a free account?

English first visits, 20 December 2026 · AI draft, not reviewed by a person.

**Both paper edits reached a moderator’s private queue at both widths.** A student could correct a question mark and a researcher could suggest a narrower claim with evidence. The likeliest point of abandonment came earlier. Several links next to the very sentence I wanted to change told me that contributions were closed or that I needed an invitation.

**A developer can practise and save a patch locally.** Signing up adds no way to send code. Someone who came to submit a fix should learn that before setting up the project.

## Ranked findings

These are risks from one reviewer walking three roles, without participant data. I ranked an apparent dead end or loss of the selected passage above extra scrolling or a confusing receipt. P1 means a visitor could reasonably give up or change course. P2 means a recoverable detour. I found no repeat of the first audit’s P0 dead copy link on the eligible paper.

| Rank | Before this pass | Change checked on the second walk |
|---|---|---|
| 1 · P1 | **The paper guide suggested waiting.** Follow “Contribute to this paper” or “Which papers can I work on?” to the paper card. It suggested waiting for requests to join to reopen. At phone width the expanded step was for invitees. “Check or review” offered closed actions and examples. A researcher could conclude that disagreement had to wait. | The eligible card explains what a free account can do and links to “Make your copy” before the invitation steps. Fix and Review both lead with a private edit, including on their separate pages with scripts off. Paragraph menus distinguish short notes from proposals. No copy prompt for excluded papers. |
| 2 · P1 | **A detour cost me my sentence.** Choose “Suggest better wording” or “Add or correct a source” at a paragraph. The closed option focused a generic example. The copy link went to the paper bar. Even from a correctly targeted sign-up, following the paper title took me back to the top. | For a closed note on the eligible paper, the dialog focuses a proposal for that paragraph. The example and link back remain available. The account screens keep the same paragraph on the visible return link as on the forward route. Generic visits still go to the reader. |
| 3 · P1 | **Four paper exercises came before every other way to help.** On Contribute, someone with a particular typo or a code fix could mistake the list for the whole choice. | “Try a small edit to the civic technology paper” now expands on request. The six choices follow immediately. Finding a suggested edit costs one extra tap. The passage and copy links inside still match. |
| 4 · P1 | **The code shortcut skipped the warning.** “Save a patch locally” jumps to `#send`, past “Practice only”. The page heading promised sending and the upload closure came after setup commands. | The heading says “Prepare a code change locally”. The target itself explains that upload is closed, before the build and test link or commands. No account prompt or submission form. |
| 5 · P2 | **Did I change the wrong paragraph?** Status said “Paragraph 1 · Waiting” for a single change deep in either section 3 or section 6. | “Change 1 · Waiting” counts the edits in this proposal. The original and suggested text identify the passage. |

## Six walks

I started signed out each time. The paper was [Open science as civic technology](/en/papers/open-science-civic-tech/). I tried the paragraph menu, the relevant [Contribute](/en/contribute/) choices and the direct copy link. The two paper visitors each joined with a fresh account at each size, confirmed the pen name, finished the account checks and acknowledged saving recovery codes. I checked the return to the passage, supplied one saved change, sent the proposal and reopened it through **Account → Recent private proposals**.

| Visitor and task | 375 × 812 | 1366 × 768 |
|---|---|---|
| **Student** · [the question ending “shape the conversation.”](/en/papers/open-science-civic-tech/#p-6-7) | The short wording option looked like the cheapest way in. The new proposal link kept the question in view on return. After changing the full stop to a question mark, choosing “Only wording” removed the claim fields. I still needed to scroll to send. | The paragraph menu offered the same choice. With “Only wording” checked, the send control came up to the lower edge of the window. I could reopen the held change and recognise the sentence. |
| **Researcher** · [“A rejected paper leaves no public trace of why.”](/en/papers/open-science-civic-tech/#p-3-17) | I looked for a source correction first. The revised route led back to the claim. I changed “leaves” to “may leave”, entered a claim and used a sample reference. The claim field was near the bottom, with the source and send controls further down. | The preview and claim were easier to compare. I still had to scroll for the source and send controls. The private status showed the first look and both versions. Someone who wants to challenge the evidence without proposing text still runs out of options. |
| **Developer** · [Browse code tasks](/en/contribute/tasks/code/) | I had to get past the paper exercises before “Make something with a skill”. With the exercises folded, I could scan for code sooner. The [patch shortcut](/en/contribute/tasks/send/#send) now explains the limit where I land. | The task list already disclosed the closure. Following the same shortcut now agrees with the [local build guide](/en/contribute/code/). The backup alert exercise has a clear finish. The first general task leads to a description of a gap and leaves me to locate the file. |

The paper receipts showed **waiting for a first look by a moderator** at both sizes. The original paper stayed unchanged. The research example tested how to submit evidence. I did not verify the sample citation or decide the claim. The developer example went from `AssertionError: missing backup` to `OK` in the offline test. I stopped at local preparation without cloning a remote, sending a patch or requesting access.

### Remaining friction

1. **P1 for a one-character correction.** Committing to an account, recovery codes and a private copy is a large ask for a question mark. The proposal then shows a prefilled title and asks for a one-line summary. Try a shorter summary step for a single wording edit in a future usability test. Keep recovery and the private review explicit.
2. **P1 for a disagreement without replacement wording.** A private proposal works for an alternative sentence. Standalone reports, claim checks and discussion remain closed. The new copy explains what the open route actually takes.
3. **P2 for a first code fix.** Link a selected task to one file and its smallest failing test when a concrete starter is available. The backup exercise already demonstrates this pattern.

## What changed since the [first audit](contribution-audit.md)

| Earlier finding | Result on the open-copy configuration |
|---|---|
| 1, 4 and FP-01/02 · account access and return | The free-account path now worked from the released paper through first look. The earlier fix kept the forward destination. This pass also kept the visible way back. |
| 5, 6, J1–J3 and J9a · discovery, wording and evidence | Labels for closed notes were useful while intake was closed. They became ambiguous beside an open copy. “Only wording” already precedes the claim questions and hides them when selected. The new work connects the reader’s intended action to that route. |
| 8 and FP-12 · finding the outcome | For these edits the useful destination is the private proposal in Account. No separate receipt lookup was needed. A first look promises neither acceptance nor public credit. |
| J13 and FP-10/11/20 · code | The task list and local guide already say that submission is closed. The remaining gap was the deep link past the notice. The earlier simulated upload and second round are outside a free visitor’s reach here. |
| FP-13/14 · verification | The two paper paths now run with free accounts through the private hold. Moderator action, later rounds and publication were outside this first-visit pass. A full modern-browser run remains outstanding. |

## Evidence and limits

I used main `f7e395cd` with the integrated READY work through `eb261b68`. The focused local build generated the English reader, contribution pages, paper workspace links, first exercises and code guides in memory. The editor used the checked-in open sign-up setting and enabled `open_copies`, `proposal_pages` and `proposal_rounds`. All other optional features stayed off. The isolated workspace used the paper’s tagged v2 text. Both selected passages matched the reader. WLF stayed excluded.

The sandbox blocked loopback and Chromium startup. I exercised the local editor’s HTTP handlers in process with temporary in-memory SQLite and fixture accounts. I checked the copy destination against the fallback reader, simulated the saved edit and passed the editor form’s generated request to the handler. Git writes, surrounding build artifacts and unrelated pages used stand-ins. I checked focus and link construction separately with the JavaScript fixture. This did not exercise a live typing caret, a complete site build or a network server.

Offscreen Qt WebKit used compatibility rules for newer CSS and JavaScript. As a relative check, the first Fix tile moved from roughly 1,560 to 690 CSS pixels down the guide at 375, and from 1,250 to 510 at 1366. These measurements omit the outer site header. Grid, fonts and native dialogs can differ in current browsers. Use the difference to gauge the effect of folding the examples. The public page may place the tiles differently.

Recheck the routes and outcomes offline with Node available for the interaction tests.

```sh
python3 -B tests/test_contribution_audit_2.py
python3 -B tests/test_first_contributions.py
python3 -B tests/test_site_ux_p1.py
python3 -B tests/test_open_step1.py
python3 -B tests/test_ux2_account.py
python3 -B tests/test_uxfix03.py Reader.test_developer_route
```

## Decisions for the author

None needed for these fixes. A shorter reporting channel or accepting code would require a separate decision about who reviews incoming work. Both remain off.
