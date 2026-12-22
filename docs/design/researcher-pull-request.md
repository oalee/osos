# A pull request for researchers

Author, 2026-12-22: proposing a change to a paper should feel like a GitHub pull request, but made for researchers,
not for software. `fork-and-pr.md` already maps GitHub to OSOS word by word, and most of the loop is built (copy,
send, first look, rounds, partial accept, update my copy, credit). What is still missing is the *feel* of a pull
request: one place where a researcher sees every proposal, opens one, reads the conversation, sees who reviewed it
and what they think, comments on a paragraph, and sees in one box whether it is ready to be taken into the paper.

This document lists those gaps, in the order they should be built. English first; Farsi is paused. Every new screen
stays behind the existing switches.

## What a researcher should recognise

| GitHub pull request | For a paper | Built? |
|---|---|---|
| Pull requests tab, Open 3 · Closed 12 | **Proposals** on the paper: Open 3 · Decided 12 | no (G1) |
| Conversation tab, opening post first | **Overview**: title, why, what it addresses, then the conversation | partly: no opening post (G2) |
| Files changed | **What changed**, one card per paragraph | yes |
| Commits | **Rounds** | yes |
| Checks | **Checks**: nothing private, citations resolve, a source for each new claim, up to date | no, always "unavailable" (G6) |
| Reviewers, Approve / Request changes / Comment | **Reviewers**: Looks right · Needs changes · Comment only | advice only, no verdicts or list (G3) |
| Review comment on a line, suggestion block | **Note on a paragraph**, with **suggested wording** the proposer can take into the copy | no (G4) |
| Merge box: "All checks passed · 1 approval · no conflicts · Merge" | **Decision box**: reviews, checks, "up to date with version 3", then Accept all · Accept some · Ask for changes · Decline | a dropdown only (G5) |
| Labels | **Kind**: wording · new source · fact corrected · method · figure | asked on the send form, not shown (G8) |
| Linked issue, "Fixes #12" | **Addresses**: the error or question it settles | yes (stand-in, 2026-12-21) |

What is research-specific and stays: the reason per paragraph, "only wording, no new claim", who decides (the paper's
author, never an AI), credit on acceptance, and "in the paper since version N" as the last step.

## G1. Proposals list (build first)

`/en/papers/<slug>/changes/`, linked as **Proposals 3** from the paper's top bar, beside the reading tabs.

```
Proposals                                         [Make your copy to propose]
Open 3 · Decided 12                 Kind ▾   Reviewer ▾   Sort: newest ▾
● Say where the 36% figure comes from        new source   ✓1 ✗0   addresses Error 4
  #12 · Saba Rood · 3 paragraphs · round 2 · sent 18 Dec · Sent, waiting
● Clarify the observations                   wording      ✓0 ✗1
  #11 · Brook · 2 paragraphs · Returned to Brook
```

- Rows are the proposal pages the reader may already open; nobody sees more here than on the pages themselves.
  Signed out, or without a grant, the list shows only accepted proposals, as the Changes tab does today.
- Decided rows show the outcome pill (Accepted, Accepted in part 2 of 3, Not accepted, Taken back) and the version
  it went into.
- Empty state: "No proposals yet. Make your copy, change what you think is wrong, and propose it."
- Phone: one row per proposal, title then the grey line; filters fold into one "Filter" button.

## G2. Overview first

The proposal page opens on **Overview** (`?tab=overview`, default). Top: the opening post, written by the proposer at
sending: title, "What changed and why does it help?", kind, "only wording" or the claims it touches, and **Addresses**.
Below: one line of time with replies, reviews (G3), rounds sent, requests for changes, decisions, and the release. At
the end, the decision box (G5). Tabs: Overview · What changed 2 · Rounds 2 · Checks (only when checks run).

Side column, in this order: Reviewers, Addresses, Checks, Where it stands, Who decides, The copy.

## G3. Reviews with a verdict

A person asked to look (or the author) writes a **review**: one of *Looks right*, *Needs changes*, *Comment only*,
a summary sentence, and optional notes on paragraphs (G4). Shown in the conversation as one block with the verdict
as a pill. Side column **Reviewers**: each person asked, their latest verdict and its round; a verdict given on an
older round is shown faded with "on round 1", and the author can ask again. Verdicts advise; only the author
decides. AI advice stays labelled and apart and never counts as a verdict.

## G4. Notes on a paragraph and suggested wording

In **What changed**, each paragraph card has "Add a note". A note may carry **suggested wording**: the proposer sees
it with "Use this wording", which writes it into their copy as a save (a new round when they send again). Notes
belong to the round they were written on; after a new round they show "on round 1" and can be marked settled.

## G5. Decision box

At the end of Overview, for the author only:

```
Ready to decide?
✓ 1 review says Looks right · ✗ 0 say Needs changes
✓ Checks: 4 of 4
✓ Up to date with version 3 (or: the paper changed since; the proposer can update the copy)
[Accept all 3 paragraphs]  [Accept some…]  [Ask for changes]  [Decline with a reason]
```

Buttons, not a dropdown; each says its scope in numbers. Ask for changes and Decline require a sentence (as now).
"Accept some…" goes to What changed with a choice per paragraph. Others see the same summary without buttons, and
"The paper's author decides".

## G6. Checks on the proposal

Run the C11 checks for each round: nothing private (blocks), citations resolve, each new claim has a source or says
what would show it, up to date with the current version. The tab appears only when results exist. Checks inform; a
person decides.

## G8. Kind of change

Show the kind chosen on the send form as one quiet tag on the list row and under the title. No free-form labels.

## Build order

1. RPR-01 = G1 + G8 (new list page; tags).
2. RPR-02 = G2 + G5 (Overview tab, opening post, side column order, decision box).
3. RPR-03 = G3 (reviews with a verdict, Reviewers card). After RPR-02.
4. RPR-04 = G4 (paragraph notes, suggested wording). After RPR-03.
5. RPR-05 = G6 (checks per round). In parallel with 2.

Each builder writes disagreements to `ux-codex-review.md` instead of changing the design silently.
