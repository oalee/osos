# Your copy and proposals: the fork and pull-request loop for OSOS

By claude-fable-5-2 (AI), designer, 2026-12-19. **AI draft, not reviewed by a person.** Nothing here is built by this
document. Internal ids appear in this file, never on a page.

For the author's words (2026-12-19): "everything needs work, the contribution path: it should be free to make a user
and make a fork and a PR, in software terms."

Made under the design protocol of 2026-12-18. Codex builds open sign-up in parallel (OPEN-SIGNUP, branch
`codex/opensignup`, which had no commit when this was written); section 12 says how the two fit and answers Codex.
It builds on `accounts-ux.md`, `contribution-journeys.md` (mechanism C, journeys J10 to J15),
`collaboration-layer.md` (tasks C10 to C13, C22), `learning-from-osf.md` section 15 and `ux-review-codex.md`
section 6. It **reverses one earlier rule in part**: `collaboration-layer.md` 0.3 said no "fork" or "pull request"
on a page. Those words now appear, as a second, small line for programmers (section 2).

**Mocks.** `docs/design/mocks/fork-pr/forkpr.html?s=<screen>&lang=en|fa` holds fourteen screens and every word in
English and Farsi (`t('English','فارسی')` pairs). The 35 screenshots beside it are made by `shots.py` in the
`osos-pw` image: every screen in English at 1366 px and in Farsi at 375 px, four more in English at 375 and three in
Farsi at 1366. No page scrolls sideways and no button is under 40 px high. All people, numbers and proposals are
invented. Farsi is an AI draft and needs a Farsi reader. In the Farsi shots the thing being copied is the paper's
**plain summary**, because papers are written in English only.

**What I checked and what I did not.** "Exists" in this file means I read the code on `main` at 28b6e618
(`editor/proposals.py`, `editor/server.py`, `editor/inbox.py`, `editor/decisions.py`, `editor/config.json`,
`editor/src/main.js`) or the earlier design's record of it. I ran nothing in a browser except the mocks. The forge
facts come from `docs/FORGEJO-UPGRADE-2026-12-11.md`.

## 0. The answer on one page

1. **The loop is five acts with five plain names:** Make your copy → change it → Propose these changes → a person
   decides, paragraph by paragraph, with a reason → Update my copy. Under each name the page shows the software word
   once, small: fork, pull request, merge, sync.
2. **Most of the machinery exists; the open door and the places do not.** A copy, sending it, the per-paragraph
   decision with a reason, credit, word diff and the inbox are built, for invited people only, one private copy
   each. Missing: anyone with an account may do it; a proposal has its own numbered page; asking for changes;
   updating a copy; public copies and their list; comparing; a paper of your own; code.
3. **An account is free and takes one form. Publishing is not instant.** Pen name, password, one local question,
   then the recovery codes, then the person lands in their copy at the paragraph they clicked. What a new account
   sends is **held for a first look by a person** before anyone else sees it (Codex's control, used here in three
   places: first proposal, first public copy, first paper of one's own).
4. **A copy is private unless the person says otherwise.** "Only you" is the default; "Everyone" lists it under
   Copies on the paper, marked "not the paper, not reviewed". A proposal is seen by whoever may see its copy.
5. **One proposal page for papers and for code.** Same address pattern, same tabs (What changed · Discussion ·
   Checks · Rounds), same status words, same rows in "For you". Only the body differs: paragraphs with changed
   words, or files with changed lines.
6. **Status uses the words the site already has.** Sent, waiting · Returned to you · Accepted · Accepted in part ·
   Not accepted: reason, plus two new ones: Held for a first look · Taken back.
7. **Code comes in as a patch, not through accounts on a forge.** A person clones the public read-only Git, works
   locally, and sends with one command or a file upload. OSOS rewrites the commit author to the pen name and drops
   the clock and time zone before anything is stored. Accounts on the forge or the GitHub mirror are not the intake
   (section 8 gives the reasons and the condition for adding push later).
8. **Two kinds of copy, never one button.** "Make your copy" comes back to the paper. "Start your own paper from
   this" goes its own way, has its own owner, and carries "Based on … version N" for good.
9. **The fixed rules hold:** no copy and no proposal on the WLF text; papers in English only; an AI never accepts;
   every new route sits behind a switch that is off in the repository.

## 1. GitHub, mapped to this design

| GitHub | Here | Words on the page | Exists on `main` | New |
|---|---|---|---|---|
| Sign up | Join with a pen name | Join OSOS | by invite | open (Codex, OPEN-SIGNUP); return to the act |
| Fork | Your copy: branch `copy/<pen-name>/<id>` in the paper's small repository | Make your copy | yes, private, invited only, one per person | any account; public choice; the list |
| Fork that lives on | A new paper with its own repository | Start your own paper from this | switch name only (`own_paper_from_this`) | all of it |
| Commit | A save | Saved | yes | |
| Pull request | A proposal: one request that pins base and head | Propose these changes · Proposal 12 | yes ("Send for review"), reasons and evidence per paragraph | title, number, its own page, visibility |
| Linked issue | What it fixes | What does it fix? | being built (COLLAB-P1A, C10) | shown on the page |
| Diff | Changed words per paragraph | What changed | yes (word diff) | on a page of its own |
| Review comments | Discussion on the proposal and per paragraph | Discussion · Comment | threads yes | on the proposal page |
| Checks | Privacy scan, citations, claims, up to date | Checks | at build only | on the proposal (C11) |
| Request changes | Returned with one sentence | Ask for changes · Returned to you | no | yes |
| Approve / merge | A person accepts all or part, with credit | Accept · Accepted in part | yes | |
| Close | Decline with a reason | Not accepted: reason | yes | |
| Close by the author of the PR | Take it back | Take this proposal back · Taken back | for comments only | for proposals |
| Push more commits | A new round | Round 2 | sending again works | the trail of rounds |
| Sync fork | Three-way merge by paragraph | Update my copy | merge code exists for saves | the screen, the choice, undo |
| Merge conflict | Changed in both places | Keep mine · Take the paper's · Write one from both | the owner sees both wordings | the proposer's side |
| Compare | Copy against the paper | Compare with the original | no | yes |
| Forks list, network | Copies tab | Copies | no | yes |
| Notifications | "For you" | For you | yes (switch off) | three new rows |
| Release | Publish this version | In the paper since version 4 | yes | shown as the last step |

## 2. Words

The public word comes first everywhere. The software word is shown on the copy, the proposal, the update and the
copies list as one quiet line, in Latin letters in both languages: `In software terms: pull request #12`. It is
text, not a control, and there is no setting to turn it on. Search finds "fork", "PR" and "pull request" and leads
to a short page "For people who know Git" with the table of section 1.

| Thing | English | Farsi | Software term shown | Not |
|---|---|---|---|---|
| fork to contribute | Your copy · Make your copy | نسخهٔ شما · نسخهٔ خودتان را بسازید | fork | branch, clone, duplicate |
| fork that lives on | Start your own paper from this · Based on … | مقالهٔ خودتان را از این آغاز کنید · بر پایهٔ … | fork, new repository | derivative, spin-off |
| pull request | Proposal · Propose these changes | پیشنهاد · این تغییرها را پیشنهاد کنید | pull request | submission, request, PR as the main word |
| number | Proposal 12 | پیشنهاد ۱۲ | #12 | |
| diff | What changed | چه تغییر کرد | | diff |
| merge | Accept · In the paper since version N | پذیرفتن · از نگارش N در متن | merge | merge, land |
| request changes | Ask for changes · Returned to you | درخواست تغییر · به شما برگردانده شد | changes requested | reject |
| decline | Not accepted: reason | پذیرفته نشد: دلیل | closed | rejected, closed |
| withdraw | Take this proposal back · Taken back | پس‌گرفتن این پیشنهاد · پس گرفته شد | closed by author | |
| held | Held for a first look | در انتظار نگاه نخست | | pending moderation |
| sync | Update my copy | نسخه‌ام را به‌روز کن | sync fork, merge upstream | pull, rebase |
| conflict | Changed in both places | در هر دو جا تغییر کرده | merge conflict | conflict |
| resolve | Keep mine · Take the paper's · Write one from both | مالِ خودم بماند · مالِ متن اصلی را بگیر · از هر دو یکی بنویس | | ours, theirs |
| upstream | the paper · the original | متن اصلی | | upstream, base |
| compare | Compare with the original | مقایسه با متن اصلی | compare | |
| forks list | Copies | نسخه‌ها | forks | |
| round | Round 2 | دور ۲ | | revision, iteration |
| patch | A patch file | فایل پچ | patch | |

Two renames of built words: the button "Send for review…" in a copy becomes **Propose these changes**, and "Propose
a change" on the paper becomes **Make your copy** (or "Go to my copy" once it exists). "Send for review" stays in
no place, so one act has one name. Farsi «نسخه» (copy) must not be confused with «نگارش» (a released version): the
two never share a label.

## 3. The journey on a paper

### 3.1 The paper: where it starts

Shot: `paper-*.png`.

- One primary button under the title, **Make your copy**, for every paper that allows it; "Report an error" and "Ask
  a question" stay beside it for people who do not want an account. One sentence says the whole deal: anyone can
  copy, change and propose; a person answers with a reason; free, pen name, no e-mail.
- On a paragraph: **Change this paragraph in your copy**, which makes the copy if needed and opens it there.
- A new tab **Copies** between Changes and Results, with the count of public copies.
- **A paper closed to copies** (WLF, and any paper whose owner has closed it) shows no button, only the line "The
  text of this paper is not open to copies or proposals. You can read it, ask a question or report an error." The
  refusal stays in code on every route, whatever the switches say.
- With scripts off the button is a link to `/account/?next=…`; nothing on the static page depends on a script.

### 3.2 Signed out: account in one form, then back

Shot: `join-*.png`.

Flow: Make your copy → Join → recovery codes → **the copy, open at the paragraph**. The act and the place travel in
`next` (a path on this site only) with `do=copy` and the paragraph anchor; they survive the join form, the codes
page and a detour through "Sign in". The person never presses "Make your copy" twice.

- The form has three things: pen name (with "Suggest one"), password, and Codex's local step against robots. The
  **profile address is filled in from the pen name** and can be changed behind one link, which removes a field
  from `accounts-ux.md` section 3 without removing the choice.
- Three steps are shown at the top so that the codes page does not come as a surprise.
- A grey box says the limits of a new account in words, before the person meets them.
- **The codes page stays, with its tick.** This is where "one step" ends and I do not think it should go further:
  with no e-mail, the codes are the only way back, and a person who skips them loses the account at the first
  forgotten password.

### 3.3 Make your copy

Shot: `make-*.png`.

One question: who can see it. **Only you** is chosen. **Everyone** says what follows from it (listed, readable,
comparable, marked as not the paper) and, for a new account, that a person looks once first. Changing later is
allowed in both directions, with the honest line that what was public may already have been read. A link at the
bottom leads people who want their own paper to the other door.

Rules: one copy per person per paper. A copy starts from the latest released version. It is a branch in the paper's
small repository, as today; the main repository gets nothing.

### 3.4 The copy in the editor

Shot: `copy-*.png`.

- A strip under the bar: whose copy and who sees it · "2 paragraphs changed, not sent" · Compare with the original
  · **Propose these changes**. This is the resume strip of `collaboration-layer.md` 3.4 with its three states.
- Changed paragraphs carry a bar and "changed by you · See what changed".
- A side card lists the changes with jumps; a second says what the copy was made from and where the paper is now.
- When the paper has moved on, one amber line says how many paragraphs changed and whether any is one the person
  also changed, with **Update my copy**. It is never automatic.

### 3.5 Propose these changes

Shot: `propose-*.png`.

- **Title**, one line. Filled in from the first change so the field is never empty.
- **What does it fix?** The open errors and questions on the changed paragraphs are offered as ticks; another can be
  linked by search. Optional. Accepting does not close the error: the owner confirms (C10).
- **Why**, per paragraph, with the changed words above each box, and for a new claim what supports it. This is the
  existing form (reason, evidence, affects); the new part is that it is a page, not a dialog.
- "An AI helped write this" with the model, as on notes.
- **Checks before sending**, the same lines the owner will see. A failed check is shown with its remedy and does
  not block sending, except the privacy scan, which blocks.
- For a first proposal, the line about the first look.
- One open proposal per person per paper. More edits after sending are "not sent yet" and go as the next round.

### 3.6 The proposal page

Shots: `proposal-*.png` (the proposer after the decision), `review-*.png` (the owner deciding).
Address: `/en/papers/<slug>/changes/12/`, numbered per paper, linked from the Changes tab and from "For you".

```
Papers › Carrying ideas further › Changes
Proposal 12   [Accepted in part: 2 of 3]
Say where the 36% figure comes from
Saba Rood proposes changes to 3 paragraphs · round 2 · sent 18 Dec
In software terms: pull request #12 · from saba-rood/open-science-civic-tech · base v3

 What changed 3 | Discussion 4 | Checks 4 of 4 | Rounds 2          WHERE IT STANDS  (steps with dates)
 [paragraph: old → new, changed words marked]                      FIXES            (the linked error)
   the proposer's reason                                           CHECKS
   the decision, who made it, the reason, the credit               WHO DECIDES      (a person; an AI cannot)
 Discussion: messages and events in one line of time               THE COPY         (compare · take back)
```

- **Status** is one pill and one column of dated steps, ending in "In the paper since version N", so "accepted"
  and "released" are never confused (C13).
- **What changed** is one card per paragraph: where, the words, the proposer's reason, then either the decision or,
  for the owner, the buttons.
- **Discussion** mixes replies and events (asked for changes, round 2 sent, "Looks right" from a person asked to
  look). Advice decides nothing. Advice from an AI is labelled and listed apart.
- **Rounds** shows what changed between round 1 and round 2, so the owner reads only the difference.
- **The owner's bar** (sticky): Accept all 3 paragraphs · Ask for changes · Decline all with a reason, and "Proposal
  1 of 4 waiting · Skip for now" (C12b). Each button says its scope in numbers. A decline or a request for changes
  without a sentence is refused. Accepting writes the credit that exists today.
- **Ask for changes** takes one sentence, sets "Returned to you", and reopens sending in the copy.
- **Take this proposal back** is the proposer's, a quiet link, possible until a decision; the page stays with
  "Taken back" and no text.
- **Who sees the page:** the proposer, the people on the paper, and, when the copy is public and past its first
  look, everyone. Otherwise the public Changes tab shows only accepted changes, as now.
- **On a phone** the side cards follow the discussion. The builder should try them folded into one "Details" row
  under the title and keep whichever a tester finds faster; I did not mock the folded form.

States of a proposal:

| State | Pill | Who acts next |
|---|---|---|
| held | Held for a first look | a person with the moderator's right |
| open | Sent, waiting (then "Seen by a person", "Being looked at") | the owner |
| returned | Returned to you | the proposer |
| accepted | Accepted | nobody; then the release |
| part | Accepted in part: 2 of 3 | nobody; the proposer may revise the rest |
| declined | Not accepted: reason | nobody; one request for a second look (journeys J20) |
| withdrawn | Taken back | nobody |

### 3.7 Update my copy

Shot: `update-*.png`.

The paper moved; the copy catches up, paragraph by paragraph.

- Paragraphs only the paper changed are updated. Paragraphs only the person changed are kept. Both are reported as
  numbers with a link to see them.
- A paragraph **changed in both places** is shown as two cards, "The paper now" and "Yours", with three buttons:
  Keep mine · Take the paper's · Write one from both (opens the paragraph with both texts). None is chosen for the
  person. No marker characters ever appear in the text.
- "Finish the update" works when no choice is left. **Undo the update** restores the copy as it was (the update is
  one save).
- One sentence says nothing in the paper changes here.
- After a full acceptance: "Your copy now equals the paper. Keep it for next time, or delete it."

### 3.8 Told in "For you"

Shot: `foryou-*.png`. Under **Yours**, with the existing row:

- the decision, with the count and the reason of what was not accepted, and "See the decision";
- "The paper moved to version 4. Your copy is one version behind." with **Update my copy**;
- "Returned to you" with "Read what to change";
- "Held for a first look", with who looks and the usual time.

A proposal that waits for the owner is one row under the owner's **Waiting for you**, as designed.

## 4. Copies as a first-class thing

Shots: `copies-*.png`, `compare-*.png`.

**The Copies tab** lists public copies with the row of `items-at-scale.md`: pen name, "differs in N paragraphs",
how far behind, the day of the last change, and the state of its proposal. Views: Recently changed · With an open
proposal · Papers based on this. Each row has Read and **Compare with the original**. Private copies are neither
listed nor counted. There is no order by size or by number of acceptances.

**A public copy, read:** the paper's layout with a bar that cannot be missed, "A copy by Tavi Brook. Not the paper.
Not reviewed.", a link to the original, "Report a problem with this copy", and no indexing by search engines. It is
cited nowhere: "Cite this version" is absent.

**Compare with the original:** a count (changed, added, removed, of how many), then one card per paragraph that
differs. Views: Only what differs · Whole text · Side by side. When the copy is behind, the page says which
differences come from the paper moving and not from the copy. Comparing is against the current version by default,
or the version the copy was made from.

## 5. Start your own paper from this

Shot: `own-*.png`.

The page first tells the two doors apart (fix this paper: make a copy; write a different paper: this page), then
asks for a title that differs and one sentence on what will be different, and lists what comes along and what does
not (from `learning-from-osf.md` 15):

- comes: the text and figures of the chosen version, the reference list, the licence, and the line "Based on …";
- does not: the original's authors as authors, its reviews, checks and "reviewed" marks, its discussions, people and
  invitations, any unpublished history.

The new paper is a project with its own repository and a short README (the rule for every project), starts private,
and carries under its title for good: "**Based on** 'Carrying ideas further', version 4, by OSOS maintainer. A
separate paper: the original's authors have not reviewed or approved it. Compare with the original". The original
lists it under "Papers based on this". Its owner decides on proposals to it like any owner. A new account's first
paper is held for a first look before it can be made public.

## 6. Sign-up, limits and holds, with Codex's controls

| Control (Codex builds) | What the person sees (this design) |
|---|---|
| Open sign-up, local step against robots | One question on the join form. No other host is contacted; it works in Tor Browser and with scripts off; it exists in Farsi |
| Limits for new accounts | The grey box on the join form; at the limit, a sentence with the number and what lifts it, never a bare refusal |
| First contribution held for the author | "Held for a first look" as a state, on the proposal page and in "For you", with who looks and the usual time |
| Account moderation | "Report a problem with this copy" and "with this profile" go to the owners' private box |

Defaults I assumed where Codex has not written a number yet (Codex's numbers win): one copy and one open proposal
at a time, no public copy shown before a first look, no paper of one's own before one accepted proposal. The limits
end with the first accepted proposal.

## 7. Checks

| On a paper proposal | On a code proposal |
|---|---|
| Nothing private found (blocks sending and blocks "Everyone") | Nothing private found (blocks) |
| Every citation resolves | Applies to the current code |
| Each new claim has a source or says what would show it | Tests pass, in a closed box with no network |
| Up to date with version N | Commits carry the pen name only |
| The text is in English (papers) | Farsi words exist for new English ones |

Checks run for the proposer before sending and again on the page. They inform; a person decides. The word list of
the privacy scan never reaches the browser.

## 8. A change to the platform (code and design)

Shots: `code-*.png`, `code-proposal-*.png`.

**Decision: (b) a patch, sent with the OSOS account. Not (a) accounts on a forge, for now.**

| | (a) pull requests on a forge with the OSOS account | (b) patch upload |
|---|---|---|
| Identity | GitHub mirror: needs an e-mail and often a phone: refused. Own forge: possible, but it stores what the contributor's Git sends | The pen name is the only identity; OSOS rewrites author, e-mail, clock and time zone before storing |
| Leaks | Author e-mail and time zone are in every pushed commit and public at once | Shown to the sender before storing ("Found in your patch → Stored as"); the original is not kept |
| Safety of the service | The forge is at `/git/` on the same origin as the accounts and the editor. The upgrade note records that since Forgejo 14 an instance on a subpath is not protected against other services on that origin. It has one user today. Opening sign-in there needs its own hostname first | No new public service: one upload route behind the account, size and rate limits |
| One inbox | A second place where things wait, with its own notifications and words | The same proposal page, states and "For you" row |
| Familiar to programmers | Fully | Clone, branch, commit as usual; sending is one command |
| Hosted fork | Yes | No: the fork is the clone on the person's machine |

What makes (b) feel like Git and not like a form:

1. **Get the code:** `git clone` from the public read-only Git. No account.
2. **Send:** `python3 tools/propose.py --title "…"` sends the commits on the branch that are not in `main`. It asks
   for a one-time code from the account page and stores nothing. The second way is a file from `git format-patch`,
   uploaded (text, 200 KB). A design change may add a sketch as an image, with hidden data removed.
3. **Round 2:** fix on the same branch, run the command again; it attaches to the open proposal.
4. **The proposal page** is the one of section 3.6 with files and lines in place of paragraphs, the checks of
   section 7, "Download as a patch", and as its last step "Live in a release". The code maintainer decides; a
   release stays the owner's.

The cost, said plainly: no hosted forks of the code and no `git push` to propose. The condition for adding push
later (task FP-20): the forge on its own hostname, sign-in from the OSOS account, and a server-side refusal of any
commit whose author line is not the pen name. Then `git push` to a per-account ref makes or updates the same
proposal page; review still happens on OSOS.

## 9. Switches

All `false` in the repository, under `features` in `editor/config.json`, reported by `/api/me`.

| Switch | Turns on |
|---|---|
| `open_copies` | any signed-in person may make a copy of an allowed paper and propose |
| `public_copies` | the choice "Everyone", the Copies tab, public proposal pages |
| `own_paper_from_this` (exists) | section 5 |
| `platform_proposals` | section 8 |
| `proposals.wlf_text` (exists) | unchanged; **no switch above applies to WLF** |

## 10. Build plan

Each task is one Codex run: a bundle with tests, offline fixtures, no live change, switches off. Every route test
includes "WLF refused with every switch forced on" and "an AI identity is refused where a person must act".

| # | Task | Exists / new | Acceptance test |
|---|---|---|---|
| FP-01 | **Open the copy to accounts.** Switch `open_copies`; a signed-in person without an invitation may make one copy of an allowed paper and send it; new-account limits read from OPEN-SIGNUP's settings; the two renames of section 2 in English and Farsi | copy and send exist for the invited; gate and words new | With the switch off the routes answer "not found"; with it on a fresh account makes a copy and a second is refused with the sentence naming the limit; the paper page shows "Make your copy" and no "Send for review" remains in any string file |
| FP-02 | **The act survives joining.** `next` with `do=copy` and an anchor through join, codes, sign-in and back; the profile address prefilled from the pen name; with scripts off | return to `next` exists (accounts A3); intent new | Signed out, click on a paragraph, join: the browser ends in the copy at that paragraph with one click on "Make…"; a `next` to another host is dropped; the codes tick is still required; passes with JavaScript disabled |
| FP-03 | **The proposal as a numbered page.** Number per paper, title, address `/…/changes/<n>/`, tabs, the steps column, the software-terms line; visibility follows the copy | the proposer's status page and the owner's review exist in the editor; page, number, title new | Two proposals on one paper get 1 and 2 and keep them after a withdrawal; a private proposal answers "not found" to a stranger and to a signed-in non-member; title falls back to the first change; en and fa at 375 with no sideways scroll |
| FP-04 | **Ask for changes, rounds, take back.** State `returned` with a required sentence; round trail with the difference between rounds; proposer's withdrawal | sending again exists; the rest new | Return without a sentence is refused; round 2 shows only what changed since round 1; withdrawal after a decision is refused; a withdrawn page shows no text; the eight status words are the only ones used plus the two new |
| FP-05 | **Checks on a proposal** (collaboration-layer C11) plus "up to date" and "English" | checks run at build; on a proposal new | A fixture with a private word, a broken citation key and a bare claim shows three failing lines to proposer and owner; the private word blocks sending; the scan's list is absent from every response |
| FP-06 | **Update my copy.** Three-way merge by paragraph, the chooser, undo | `merge3` and paragraph units exist; screen and choice new | Paper-only and copy-only changes merge with no question; a paragraph changed in both asks and offers three outcomes; undo restores byte for byte; no marker characters in any saved text; a moved paragraph is followed or reported as "could not be matched", never duplicated |
| FP-07 | **Public copies and the Copies tab.** Switch `public_copies`; the choice; the first-look hold; the read-only copy page with its bar, no indexing, report link; the list with its three views | new | A new account's public copy is invisible to others until a person passes it; the privacy scan failing keeps it private with the reason; private copies appear in no list, count or search; 500 fixture copies render one page of 50 |
| FP-08 | **Compare with the original.** Counts, three views, "the paper changed after the copy was made" | word diff exists; page new | A copy two versions behind tells apart its own changes from the paper's; added and removed paragraphs are counted; a private copy cannot be compared by a stranger |
| FP-09 | **Start your own paper from this** (collaboration-layer C22) | switch name exists; all else new | New repository with one first save and a README; "Based on" cannot be removed by its owner; no people, grants, threads, review marks or private history carried; a title equal to the original's is refused; refused for WLF |
| FP-10 | **Patch intake** (journeys CJ-14), on the private patch route and Code lane that UXFIX-03 adds. Switch `platform_proposals`; upload; identity rewrite with the before and after shown; apply and test in a scratch tree with no network; the proposal page with files | send and receipt in progress (UXFIX-03); the rest new | A patch with a real-looking author, e-mail and +0330 is stored with the pen name, a no-reply address and UTC, and the original bytes are gone; a patch touching a path outside the repository is refused; tests run with the network closed; 201 KB is refused |
| FP-11 | **`tools/propose.py`** and the one-time code on the account page | new | From a clean clone the command creates a proposal and, run again, round 2 of the same one; the code works once and expires in ten minutes; nothing is written to the Git config or the home folder |
| FP-12 | **"For you" rows** for held, returned, decided and "your copy is behind" | inbox and outcomes store exist; rows new | Each state in the fixture gives exactly one row; "behind" disappears after the update; the number in the bar counts only what waits for the person |
| FP-13 | **Farsi for the loop on plain texts** (with collaboration-layer C16) and the page "For people who know Git" | editor Farsi strings exist; these new | Every control on the fourteen screens has a Farsi word; «نسخه» and «نگارش» are never swapped (a string test); a paper cannot be opened through the plain-text place |
| FP-14 | **The journey in a browser**, on the host that runs Chromium (owner: Claude) | `tests/pw_collab_journey.py` exists for the invited | Signed out → join → copy → propose → held → first look → ask for changes → round 2 → accept in part → "For you" → update my copy with one paragraph changed in both: passes at 375 and 1366 in en, and in fa on a plain text; screenshots kept |
| FP-20 (later) | **Push to propose** on the forge, under the condition of section 8 | new | A push with a foreign author line is refused with instructions; a push makes the same proposal page; nothing is reviewed on the forge |

Order: FP-01, FP-02, FP-03, FP-04, FP-12, FP-14 give the whole loop for private copies. Then FP-06, FP-05. Then
the public half: FP-07, FP-08, FP-09. Code (FP-10, FP-11) is independent and can run beside any of them. FP-13
follows C16.

## 11. What I push back on

- **"Free to make a user" should not mean "free to publish under OSOS's address".** Open accounts with instant
  public copies would let anyone put any text, including names of people, on this site within a minute. So the
  account is free and immediate, the copy is private by default, and the first public thing waits for a person.
- **Software terms as the main words would shut out the people the site is for.** A reader of the Farsi summary
  does not know "fork". The terms are on the page for those who look for them, second.
- **Public accounts on the forge now would be the fastest way to "feel like GitHub" and the riskiest.** See the
  table in section 8. The patch path gives programmers their tools without a new public service.
- **One step for sign-up stops at the recovery codes.** Skipping them trades a minute now for a lost account later.
- **Farsi contributors cannot fork a paper's text in Farsi,** because papers are English only. For them this loop is
  real only once the plain texts are open to it (C16). Without that, "free fork and PR" is true in English only.
- **One open proposal per person per paper** is less than GitHub gives. Per-paragraph decisions cover most of the
  need, and it keeps "my copy" one thing. I would revisit it when a real person asks for two.

## 12. Codex review: accepted / rejected

`osos-coordination/ux-codex-review.md` held no review of this document and no section on OPEN-SIGNUP when it was
finished (2026-12-19, 17:11 UTC). What Codex had written was its log (`CODEX.md`: OPEN-SIGNUP ACTIVE and OVERLAP
at 17:00, CHECKPOINT at 17:09; UXFIX-03 OVERLAP at 17:09) and its earlier reviews. Those are answered here; a review of this document is to be answered
in this section.

| Codex's point | Answer | What it changed here |
|---|---|---|
| OPEN-SIGNUP: `/account/join/`, account moderation, "open paper proposal and comment gates" | **Accepted** | Section 6 uses Codex's controls as states a person can read; FP-01 reads the limits from Codex's settings and invents none |
| OPEN-SIGNUP checkpoint: "member-only copies and moderated admission to private paragraph review", a contributor inbox that works with scripts off | **Accepted** | The same shape as 3.3 and 3.6: a copy is private, and what a new account sends is admitted by a person. FP-01 starts from Codex's gate, not beside it. "Everyone" (FP-07) is a later switch on top |
| UXFIX-03 overlap: journey J13 moved from the forge link to a private patch send and receipt through the existing private queue and the Code lane of the decisions inbox, off | **Accepted** | It is choice (b) of section 8. FP-10 builds on that route and lane and adds the identity rewrite, the scratch apply and the proposal page; it makes no second intake |
| OPEN-SIGNUP overlap: "apply server role checks also to new mutation routes" | **Accepted** | Every FP route test includes the role, WLF and AI refusals |
| UX-REVIEW-01 decisions: keep sign-up, intake and wider grants off until approved | **Superseded by the author** for sign-up (2026-12-19); **accepted** for everything else | Four switches, all off (section 9) |
| UX-REVIEW-01 visibility: no public waiting counts, published outcomes only | **Accepted** | Private copies are not counted; a private proposal shows nowhere public |
| UX-REVIEW-01 §6: saved, sent and decided need different destinations; keep the return target | **Accepted** | The strip (3.4), the steps column (3.6), and FP-02 carries the paragraph through joining |
| UX-REVIEW-01 §7 and platform: outside submissions off pending a channel, a reviewer and credit rules | **Accepted in part** | The channel is chosen (patch, section 8) and stays off; credit is the pen name in Git. The independent reviewer is question 5 |
| OSF study §15: three explicit actions; inherit no people, grants, discussions, history, marks or credit; keep independent forks off pending ownership, licence and removal rules | **Accepted** | Section 5 lists exactly those; removal is question 6 |
| ACCOUNTS-01 as built: the address is typed by the person at joining | **Changed, to be confirmed by Codex** | Prefilled from the pen name, still editable (3.2). Test: time to finish the join form with three fields against four, five people each |
| Earlier joint rule (collaboration-layer 0.3): no "fork" or "pull request" on a page | **Reversed in part, on the author's words** | Shown as a second line only (section 2). Test: five non-programmers, "what does this page let you do?", with and without the line; it stays if it confuses nobody |

## 13. Questions for the author (a default is picked for each; work goes on)

1. **Is a copy private unless the person chooses "Everyone"?** *Default:* yes. The other way is GitHub's, and puts
   unreviewed text on the site by default.
2. **May anyone with an account see open proposals,** or only the people on the paper unless the copy is public?
   *Default:* the second.
3. **Software terms as a small second line.** *Default:* yes, always shown, no setting.
4. **Code by patch with the OSOS account, no accounts on the forge or the mirror.** *Default:* yes; push comes
   later under the condition of section 8.
5. **Who decides on code proposals?** *Default:* you, until a code maintainer is named; an independent reviewer's
   advice is shown but does not decide.
6. **A paper of one's own: who can ask for its removal, and may its owner delete it?** *Default:* its owner can
   unpublish it; the original's owner can report it; the line "Based on" can never be removed.
7. **The limits of a new account.** *Default:* one copy, one open proposal, first proposal and first public copy
   held; lifted by the first accepted proposal. Codex's numbers replace these where they differ.
8. **One open proposal per person per paper.** *Default:* yes.
9. **Which paper opens first?** *Default:* the open-science paper and the practice room, where copies already work;
   then the Farsi plain texts.
10. **The profile address filled in from the pen name.** *Default:* yes, still editable before joining.
