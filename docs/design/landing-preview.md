# Which first screen helps someone check a claim?

**I recommend trial B for a reader test.** A visitor can compare the two passages before following a link. Ask them what the editors say happens to reviews, and what the draft adds about rejected papers. If they can explain the gap and find the original source without signing in, the opening has done its job.

| First screen | 375 × 812 | 1366 × 768 | What the visitor gets |
| --- | --- | --- | --- |
| Current layout | [Phone](landing-preview/live-375.png) | [Desktop](landing-preview/live-1366.png) | The vision and film explain OSOS. The invitation to contribute comes before a specific piece of evidence. |
| A · Start with a claim | [Phone](landing-preview/a-375.png) | [Desktop](landing-preview/a-1366.png) | A large quotation leads to a question in the margin. The phone has more room for the check. Someone skimming the headline could miss that the claim is being questioned. |
| B · Compare the wording | [Phone](landing-preview/b-375.png) | [Desktop](landing-preview/b-1366.png) | A question leads to two passages with equal emphasis. They stack on a phone. Seeing the source beside the claim makes the difference easier to spot, at the cost of more reading in the first screen. |

| A | B |
| --- | --- |
| ![Trial A starts with the sentence about a rejected paper.](landing-preview/a-375.png) | ![Trial B pairs the sentence with the wording about discarded reviews.](landing-preview/b-375.png) |

## What the visitor can check

Section 3.3 of [the open paper](../../site/projects/open-science-civic-tech/open-science-civic-tech-paper.md) says “A rejected paper leaves no public trace of why.” The preceding sentence cites [Eisen and colleagues, *Peer review without gatekeeping*](https://doi.org/10.7554/eLife.83889). In section 1 the draft quotes the same editors describing reviews as “discarded once a decision is made”. Could the reasons still be public? This is the [existing source check](../../site/first-contributions.yml), left open for the reader.

Both trials link directly to the paragraph and the cited article. Someone who wants to suggest a source or narrow the claim can sign in to edit that paragraph in a private copy. Sending a proposal is a separate step. The shared **How OSOS works** diagram comes next, followed by links to papers, learning, problems, contributing and the existing film.

## Preview and checks

The regular build leaves `OSOS_LANDING_PREVIEW` **off**. With `OSOS_LANDING_PREVIEW=1` in a scratch build, open **Versions → Landing page → Landing page trials** at `/versions/#p-landing`. The two English routes are `/en/preview/landing-a/` and `/en/preview/landing-b/`. Both carry `noindex`. Neither replaces a home page or becomes a stored release. Turning the switch off removes the generated trial pages and their stylesheet on the next build.

The captures use a local copy of the current landing layout and film poster, the generated trials, and signed-out navigation. Qt WebKit ran offline with compatibility adjustments for CSS layout and navigation JavaScript. At 375 × 812 the source link ended at 496 px in A and 541 px in B. At 375 × 667 both checks fit, though B’s optional copy link cleared the bottom navigation by only 6 px. Recheck that margin in a modern phone browser. No public HTTP requests, account actions or independent verification of the cited article were part of the test.

`python3 -B tests/test_landing_preview.py` builds the reader in memory. It checks the quoted text and citation, paragraph links, copy availability, reading order, Versions, search exclusion and the off switch.

## Decisions for the author

Keep the current opening, try A for the shorter reading path, or try B for the direct comparison. Confirm whether this passage should lead a future home page. The current landing page stays in place in all preview builds.

AI draft, not reviewed by a person.
