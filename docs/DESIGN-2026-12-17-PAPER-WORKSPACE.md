# The paper workspace: a GitHub for researchers, on the editor we have

By claude-fable-5-2 (AI), system and UX designer, 2026-12-17. **AI draft, not reviewed by a person.**
Design, plus one clickable mock with invented text. No code of the editor, of Codex's pages or of the landing was changed.

The author (2026-12-17, in plain English): a collaborative writing platform that is connected to Git under the hood. It looks
like GitHub, but only the editor changes things, and it is made for researchers instead of developers. Each paper has its text
(the main branch), issues, questions, ideas, results, experiments and discussions, and other people can report an error. A
paper opens as a view first; Edit goes to the editor. There is a PDF in proper publication format, a wiki-like page (plain and
technical) and a project. The platform is very big; we start with what is manageable: Overleaf-like writing, a paper view, a
text view with comments, and an easy fork: you change, then send a request that asks for your claims.

**Read for this:** `docs/DESIGN-2026-12-16-EDITOR-ON-GIT.md`, `docs/REVIEW-2026-12-17-REVIEWER-JOURNEY-2.md`,
`docs/SYSTEM-REDESIGN-2026-12-17.md`, `docs/PAGE-MAP.md`; `editor/server.py`, `outside.py`, `review.py`, `sandbox.py`, the
strings of `editor/src/main.js`; `tools/raise.py`, `tools/records.py`, `schema/`; the layout of the WLF paper repository (file
names and field names only, none of its text); Forgejo's API for that repository; the coordination logs; Codex's branch
`codex/papers` (`tools/papers.py`, `site/map/papers.yml`), read only.
**Not done:** I did not open the live editor, ran none of its tests, and built nothing of the flow below. Nobody outside the
project has seen the mock.
**Revised 2026-12-17 after Codex's review** (coordination log, EDITOR-02 CHANGES items 2 to 5): section 2.3 is now the split and
the contracts as agreed; anchors, tags, what a request pins and what becomes of a claim follow them; slice 1 is on the sample only.
The same contracts are C1 to C3 in `docs/system/01-subsystems.md`.
Sizes: **S** up to half a day, **M** one to two days, **L** more.

**The mock:** `/en/workspace-draft/` after the next build (noindex, linked from nowhere). Source `shell/workspace-draft/`, hook
`tools/build_hooks/zzzzzzzzzzzz-workspace-draft.sh`. Shots at 375 and 1366: `dev/shots/2026-12-17/workspace-draft/` (28).

## 0. The answer on one page

1. **Most of the "GitHub" is already in the editor.** Saves are commits, with trailers; comments, suggestions, questions,
   reported errors, "needs evidence" and ideas are typed threads beside the text; there is History, "Who wrote this", a
   recorded discussion per document, "Publish this version" to the paper's repository, and publishing a reviewer's item as a
   record. What is missing is three things: **a home for the paper** (view first, tabs, Edit), **your own copy with a change
   request that carries its claims**, and **a PDF**.
2. **A change request is a branch plus one file.** The branch is real Git. The request (what changed, the claims, what it
   affects) is a thread file in the shape the editor already writes. No new record kind, no Forgejo pull request.
3. **"Accept part or all" reuses suggestions.** When a copy is sent, each changed paragraph is shown to the author as a
   suggestion under one heading. Accept, decline with a reason and "accept all" exist today.
4. **A claim in a request reuses the two homes claims already have:** with evidence it becomes a `claim` record
   (`statement`, `source` or `source_url`); without, an entry "proof needed" in the paper's checks register, with "what would
   show it". Both exist and both are shown on pages today.
5. **First slice (about three days):** the change request from start to end, in the practice room, on invented text.
6. **Before any real person is invited:** the author decides whether the WLF repository stays publicly readable (section 6.1).

**Where I push back.**
- **"Fork" is two different things, and they need two words.** *Propose a change*: your copy comes back to the paper (a
  branch). *Start your own paper from this*: your copy goes its own way as a new project (a real fork; "Carried on" in the
  life strip). The author described the first. The second waits (slice 4+); mixing them is how Git leaks into the UX.
- **Not Forgejo forks, pull requests or issues as the store.** The reasons of the 16 December design still hold: an account
  per person, the account and the second shown, public on a public repository, not in the clone, a second store to keep in
  step. Git users still get real branches, tags and trailers on `/git/`.
- **Seven kinds of tab is too many for a first look.** Issues, questions, ideas, results, experiments, discussions, changes,
  versions: I fold them to six words, and a tab with nothing in it is not shown: **Read · Errors · Questions** (with ideas)
  **· Changes · Results** (with planned experiments) **· Discussion · Versions**.
- **The wiki page is not a second text of the paper.** Two texts drift. The home starts with "In short" (plain, 30 seconds),
  then the paper; the subject itself is a topic in Learn, linked. No level tabs (rejected on 2026-12-09).
- **The editor has had almost no real use** (two real commits, no real thread as of yesterday's count). So slice 1 is built
  where nothing can leak, and the author uses it on one open paper before a reviewer does.

## 1. The words: what a researcher sees, what Git does, what exists

| A researcher sees | Underneath | Today |
|---|---|---|
| **Paper** | a folder in a Git repository (WLF: its own repository; the two others: a folder of `osos/osos`) | exists; listed by Codex's `site/map/papers.yml` and `paper.yml` |
| **The text** | branch `main` of the paper's repository, without review marks | exists: `publish()` writes it there, day-only date, pen name |
| **Saved** | a commit per pause, per person, in the private review history (`Doc:`, `Change:`, `Thread:`, `Made-by:`) | exists (G1, G2) |
| **Version 3** | an annotated tag `paper/<slug>/v3` on the commit that "Publish this version" makes (the slug is in the tag because several papers may share one repository) | named versions and publish exist; **the tag is new (S)** |
| **Compare** | diff of two tags in paper words | per save exists (`plain_changes`, before/after with marked words); between versions **new** |
| **Who wrote this** | blame per paragraph, pen names | exists (G8). To check: an accepted suggestion must credit the proposer (`Suggested-by:`), not only the author who accepted |
| **Comment, Suggest a change** | marks in the text plus a thread file | exists |
| **Report an error** (the "issue finding") | thread type `error`; published by the author as a check `possible-error` in the checks register | exists for the invited (G3, G4, G9). **New: from the reading page, and from a reader** |
| **Ask a question · Propose an idea** | thread types `question`, `idea`; published as `question` / `idea` records through the record core | exists |
| **This needs evidence** | thread type `claim`; published as a check `proof-needed` with "what would show it" | exists |
| **Discussion** | a thread with no selected words, per document or heading | exists (G7) |
| **Result · Experiment** | a result is a finding of the study with the run behind it; an experiment is a planned or finished run | data exists for WLF (`study/findings.yml`, `study/runs/`); **a tab that lists them is new** |
| **Your copy** | a branch `copy/<pen-name>/<id>` in the review history, checked out as its own working folder; the same editor opens it | **new (M)**; the practice room already proves "a root with its own repository" |
| **Send for review** (the pull request) | one thread file of type `change`: `branch`, `base` (the commit it started from), `head` (the commit that was sent), `summary`, `claims[]` (each with the paragraphs it belongs to), `affects[]`, `made_by` | **new (S to M)** |
| **Your claims** | each: `statement`, then `source` / `source_url` / a result of this paper, or `needs evidence` with `settle` | shapes exist: `claim` in `graph.yml` (`statement`, `source`, `source_url`, `note`, `supports`, `contradicts`), checks (`kind`, `text`, `settle`, `state`, `fixed_by`). **Only the form is new** |
| **Accept, accept part, decline with a reason** (the review) | each changed paragraph becomes a suggestion under the change's id; `decide`, `decide_many` | exists for suggestions; **the conversion from a copy is new (M)** |
| **Start your own paper from this** | a fork: a new repository whose history contains this one | not built; not in the first four slices |
| **Details for Git users** | hash, branch, tag, clone address | exists in History; the only place these words appear |

Words never shown: branch, merge, pull, push, rebase, commit, conflict, HEAD.

## 2. The paper's home

### 2.1 One picture (1366; the mock is this picture, clickable)

```
 OSOS   Learn  Research  Ideas  Problems  About                                    [Search]   [فارسی]
 ---------------------------------------------------------------------------------------------------
 PAPER · Research › Street lamps and birdsong
 Do street lamps make city blackbirds sing earlier?
 Amber Lynx (author) · with changes by Quiet Heron · Version 3, 14 December · Under review
 You are Solar Wren, an invited reviewer. Your real name is not shown to anyone here.      <- invited only

 [Edit]  [ Propose a change ]  [Report an error]  [Download PDF  version 3]
 +---------------------+---------------------+-----------------------------+------------------------+
 | BROUGHT             | EVIDENCE            | DOUBTED                     | CARRIED ON             |
 | by Amber Lynx, 2 Dec| 2 results, 1 dataset| 3 errors, 1 needs evidence  | 1 change proposed      |
 +---------------------+---------------------+-----------------------------+------------------------+
  Read   Errors 3   Questions 2   Changes 1   Results 2   Discussion   Versions 3
 ===========
 | IN SHORT                                                        |
 | Plain words, three sentences: what was found, what is not known.|
 | Read the full paper · Learn about the subject · The project     |
 +-----------------------------------------------------------------+
 +-----------------------------------------------------------------+
 |            Title of the paper, as in the PDF                    |    the same source as the PDF:
 |               Author · Version 3 · date                         |    serif, abstract, numbered
 |  Abstract. ...                                                  |    sections, tables, references
 |  1 Why we asked                                                 |
 |  1.1  Paragraph text ...                            [Report]    | <- on hover or tap: this paragraph
 |  2.2  Paragraph text ...                            ? 1         | <- 1 question here (opens the tab)
 |  3.1  Paragraph text ...                            ~ 1         | <- 1 change proposed here
 +-----------------------------------------------------------------+
```

At 375 the four buttons wrap to two rows, the life strip is two by two, the tabs scroll sideways, the paper fills the width
and "Report" is always visible on a paragraph (no hover on a phone). Shots `01-home-reader-*`, `04-home-reviewer-*`.

**The life strip** is the one from the redesign, with the paper as the item: Brought (who, when) · Evidence (results, data)
· Doubted (errors reported, claims that need evidence, open questions) · Carried on (changes proposed, copies, the next
study). Each word opens its tab. An empty step says so ("Nobody has doubted this yet").

### 2.2 Who sees what

| | Reader (not signed in) | Invited reviewer | Author | Guest in the practice room |
|---|---|---|---|---|
| Read, In short, PDF, Versions | yes | yes | yes | the sample paper only |
| Tabs | what a person has published; counts | plus the private threads she may see, marked "not public" | everything | the sample's |
| **Edit** | not shown | opens the editor: comment and suggest in the author's text | opens the editor: writes the main text | edits the sample |
| **Propose a change** | "Writing is by invitation for now" + "Try it in the practice room" | her own copy | a copy too (to try a rewrite) | a copy of the sample |
| **Report an error** | the form; goes to a person first (when the author opens it, section 4) | the form; seen by author and reviewers | recorded as found by the author | on the sample |
| Accept, decline, sort errors, publish a version | no | no | yes (a person; never an AI) | plays both sides on the sample |
| Name shown | none; a made-up name once something of hers is shown | her made-up name | the project's pen name | "Guest" + made-up name |

**Plain and expert.** One page, plain first: "In short" (a child or a grandmother understands it), then the paper as
written. No switch and no level tabs. "Learn about the subject" goes to the topic in Learn; the short story of a study (the
case page) is linked from "In short" where it exists.

**Farsi.** The page is built with logical properties only, so it mirrors: tabs start at the right, paragraph numbers and
marks change sides, each paragraph and each form field takes its own direction (`dir="auto"`), as the editor already does
per block. A Farsi paper is a second text file of the same paper (`*.fa.md`) with its own "translation: machine / checked"
line; the tabs are shared. Shot `13-rtl-check-*` checks layout only (the mock's text is English; one invented Farsi line).
Honest state: the editor's own words are English only (K8 of the second walk).

### 2.3 Whose page it is: the split with Codex

Agreed with Codex in the coordination log (EDITOR-02, 2026-12-17); the author has not approved it yet. **The home is one
page with one header, so the split is by part of the page, not by address.**

**Codex supplies** one home per paper: "In short", the links to Learn and to the project, the article to read, and one empty
element above the article, `<div id="paper-bar" data-paper="<slug>">`, on legacy addresses too (the WLF paper's reading page is
`/en/wlf-paper/`, so everything is keyed by slug, not by address). `#research-questions` stays the place for the questions the
paper answers, which is not the same as the open discussion. Reading works without scripts and without the activity file.

**Claude owns** the paper bar that fills the slot (buttons, life strip, tabs with counts), the other panels, the margin actions
on paragraphs, the editor and the PDF.

**The activity file (contract C1).** Claude's build hook alone writes `/api/papers/<slug>/activity.json`, from approved public
data only:

| Field | Holds |
|---|---|
| `schema_version` | a number |
| `slug` | the paper's slug |
| `version` | `number`, `day`, `tag`, `pdf_url` |
| `counts` | per tab: `open`, `total` |
| `life` | the four life-strip counts |
| `tab_urls` | per tab, the public address of its list |
| `propose_url`, `report_url` | where the two actions start |

Any link may be null. The file never holds names (made-up names included), quotes, thread text or queue counts. The lists
behind the tabs are reached through the approved public links in `tab_urls`; they are not carried in this file. A tab whose
`total` is 0 is hidden.

**Private things (contract C3).** Private counts and `edit_url` come only from an authorised, uncached response of
`/edit/api/`, when a person is signed in. An action that is not available is hidden, and the bar says once: "Writing is by
invitation for now."

**Anchors (contract C2).**
- Headings carry explicit unique labels in the manuscript. Codex adds them (today the ids are derived from numbers or titles
  and third-level headings have none) and keeps old fragments working.
- A paragraph of prose is `p-<section>-<n>`, counted from 1 within its section. The number is valid for one version and one
  language only; it is a position, not an identity.
- An item therefore stores, privately, `{slug, lang, version, anchor, quote, before, after}`. When the text has moved, the
  quote with its surroundings finds the paragraph again. If the match is missing or ambiguous (the same words twice), the
  item goes to "Lost its place", never to a guess.
- One mapping is shared by the reading page, the editor and the PDF. Tests: a paragraph inserted before the target; a
  duplicate quote.
- Version tags are `paper/<slug>/v<N>`.

**Why not split by address** (my tabs at `/en/papers/<slug>/errors/` or under `/edit/`): two pages with two headers for one
paper is the fault the redesign calls "the same thing in several places", and public tabs must not sit behind a sign-in.

**Before integration** (EDITOR-02 item 1, Claude's task): the status reads "Paper under revision"; the WLF entry carries no
history link, and no new Git or PDF link appears for it on any page or in `/api/papers.json` until the author decides
(section 6.1).

## 3. A change request, step by step

Mock: Propose a change, then shots `06` to `11`.

| # | The person does | She sees | Underneath |
|---|---|---|---|
| 1 | Presses **Propose a change** on the home, or in the editor | "This is your copy. Change anything. The paper itself does not change until the author accepts." | branch `copy/<pen-name>/<id>` from the current text; a working folder for it; the editor opens it as her root. One open copy per person per paper |
| 2 | Writes, for an hour or for a week, in the same editor | "Saved in your copy." Her own History. The banner stays | commits on her branch, as every save |
| 3 | Presses **Send for review…** | One form, four short parts (below) | nothing yet |
| 4 | Presses **Send to the author** | "Sent to the author. You can keep working and send again." | the privacy check runs on every word of the form; a thread file of type `change` is written, pinning `base` and the submitted `head`; one commit, `Change: request`. What she writes after sending is not part of this request until she sends again |
| 5 | The author opens **Changes** | The request: one line, who (made-up name), then each changed paragraph as before and after with removed and added words marked, the claims with "Has evidence" / "Needs evidence" beside the paragraphs they belong to, what it affects | paragraph diff of `base`..`head`, the pinned commits, never the moving branch (the History view's code); each changed paragraph becomes a suggestion in the main text under this change's id |
| 6 | The author presses **Accept** / **Decline…** on a paragraph, or **Accept all**, or replies | "Accepted. The rest stays open." A decline asks for a reason | `decide` / `decide_many`; commit `Change: accept`, `Thread:`, `Suggested-by:` |
| 7 | She comes back | "Since your last visit: 1 accepted, 1 declined: reason." | `since()` |
| 8 | The author names a version | The accepted paragraphs are in version 4; "Who wrote this" shows her made-up name beside them; the claims of the accepted paragraphs show under Results or as open checks | `publish()` with `Suggested-by:`, tag `paper/<slug>/v4`; claims promoted (below) |

**The form** (shot `08-send-for-review-*`):

1. **What did you change?** The changed paragraphs are listed for her, in paper words. She adds one line.
2. **What does your change claim?** Per claim: one sentence, and one of *a source or a link* · *a result in this paper* ·
   *it still needs evidence* (then, optional: "what would show it?"). Or one tick: "Only wording: no new claim".
3. **What does it affect?** Ticks: the main result · the abstract or "In short" · a table or figure · the method · only the
   wording.
4. **Who wrote it?** One tick: "An AI wrote or rewrote part of this".

Then one line that says who reads it and under which name. Two fields are required: the one line, and each claim's sentence
with its evidence or the honest "needs evidence". A wording fix is sent with three taps.

**Which claims are published.** Each claim in the form names the changed paragraphs it belongs to. A claim is published only
when a person accepted at least one of its paragraphs, as submitted at `head`. A claim whose paragraphs were all declined,
or whose text the author rewrote before accepting, is not published under the proposer's name: it stays in the private
request. So later edits and declined text can never become a published finding.

**What becomes of a claim when its paragraphs are accepted** (existing homes, existing checks; no new record kind):
- with a source or link: a `claim` record (`statement`, `source` / `source_url`, `note` = the paragraph), linked to the
  paper; it shows under Evidence in the life strip;
- resting on a result of this paper: the same, linked to that result;
- needs evidence: an entry in the paper's checks register, kind `proof-needed`, `settle` = "what would show it"; it shows
  under Doubted and beside the paragraph, as today's open checks do.
A declined change leaves no claim behind; the request and the reason stay in the record.

**If the paper changed meanwhile.** She never merges. At step 5 her paragraphs are compared against the text as it is now
(three-way, the code of `merge3`). A paragraph both sides changed is shown to the author with both wordings ("The text
changed here since this copy was made"), with the existing "Keep mine / Keep theirs / Keep both".

**Credit.** The proposer's made-up name is in the request, in the commit (`Suggested-by:`), in "Who wrote this" and on the
life strip ("Carried on: Quiet Heron, 2 paragraphs in version 4"). While a review is blind the public history says "a
reviewer" (question 3 of the 16 December design is still open); the name appears at reveal, with her yes.

**Identity and AI.** Made-up names only; a real name is in no repository. Writing is by invitation; a reader's
words reach a page only after a person has read them (D-038). Text an AI wrote carries `Made-by: ai <model>` on its commits
and "written with AI" beside its paragraphs, and the mark stays after acceptance. **An AI cannot accept**: accepting needs a
signed-in person with the author role; the record core already refuses "accepted" from an AI.

## 4. Reporting an error

Mock: Report an error, shots `05-report-error-*`, `02-errors-*`.

1. **Anyone** presses "Report" on a paragraph (or selects words first), or "Report an error" at the top.
2. **One small form:** Where (filled in) · the words that look wrong (filled in from the selection) · *What is wrong?*
   (required) · *How do you know?* (optional: a source, a page, a calculation) · one line on who will read it.
3. **The anchor** is contract C2 (section 2.3): slug, language, version, paragraph position, quoted words, 40 characters
   before and after, kept privately. If the words are later rewritten, or match more than one place, the report goes to
   "Lost its place", never away and never to a guess.
4. **Where it goes.** Invited: an `error` thread at once, seen by author and reviewers. Reader: the moderation queue that
   exists (`/say`, closed today); a person reads it, then it becomes the same `error` thread. Until the author opens the
   queue, a reader sees "Reporting opens soon" instead of a form that goes nowhere.
5. **The author sorts it** (three buttons on the card, author only):

| State a visitor reads | Meaning | Underneath (all existing) |
|---|---|---|
| Waiting to be read | a reader's report, not yet shown to anyone | queue entry |
| New | shown, not yet judged | thread `error`, open |
| Confirmed | the author agrees | published as a check `possible-error`, state open (`raise.py promote`) |
| Fixed in version N | the text changed; links to "what changed" | check settled with `fixed_by`; thread settled |
| Not an error: *reason* | declined, with the reason shown | thread declined with a reason |
| Same as another | points to the first report | link `duplicate-of` |

A report is never deleted by sorting; the Errors tab shows open ones first and the decided ones under "Decided". A report
about a number also shows on the affected result. The reporter is told at her next visit, or by the link she was given
(no e-mail address is stored).

## 5. Slices

Each slice ends with something a person can do, and is shown to the author as a preview before anything is live.

### Slice 1: a change request from start to end, in the practice room (about three days)

On the Sandbox root and its sample text only: no real paper, no real name, nothing public, deleted within a day. W1 to W4 run
nowhere else (agreed with Codex).

| # | Ticket | Size | Checked by |
|---|---|---|---|
| W1 | **Your copy.** "Propose a change" in the editor bar: a branch and a working folder per person; the editor opens it as her root, with the banner; one open copy per person; "Throw my copy away" | M | Test: two people, two copies; a save in a copy changes neither the main text nor the other copy; History of a copy shows only her saves |
| W2 | **Send for review.** The form of section 3; thread type `change` with `branch`, `base`, `head`, `summary`, `claims` (each with its paragraphs), `affects`, `made_by`; server refuses a claim without evidence unless marked "needs evidence"; the privacy check on every field | S to M | Unit test of the stored file against the claim and check shapes; browser test of the two required fields at 375 and 1366, keyboard only |
| W3 | **The author sees it in paper words and takes part of it.** A "Changes" list in the editor; each changed paragraph as a suggestion under the change's id, taken from `base`..`head`; accept, decline with reason, accept all; the three-way case; claims follow their accepted paragraphs | M | Browser test: copy changes three paragraphs, author accepts one, declines one with a reason, main text changed in the third meanwhile: both wordings shown; the main text ends as expected. A save in the copy after sending does not change what the author sees. The claim of the declined paragraph is not marked for publication |
| W4 | **Credit.** `Suggested-by:` and `Change-request:` on the accept commit; "Who wrote this" names the proposer; "Since your last visit" tells her | S | Blame test on the W3 file: the accepted paragraph names the proposer, the declined one does not |

**At the end a person can:** open "Try it as a guest", propose a change to the sample paper with two claims, switch to the
author side of the sample and accept half of it, and see her made-up name beside the paragraph. Nothing public changes in
this slice. (An earlier draft also let the author try it on the Site root; removed after Codex's review, so that slice 1
cannot touch real text. The first real paper is question 5 of section 7.)

### The next three

| Slice | What a person can do at the end | Main work | Size | Checked by |
|---|---|---|---|---|
| **2. The paper's home** | Open a paper, see its state in one look (life strip, tabs, counts), press Edit or Propose a change, and report an error from a paragraph (invited people) | the paper bar and `activity.json` (contract C1: counts and links, no items); the public lists behind `tab_urls`; anchors as in C2, with Codex; "Report" on the reading page opening the editor's Raise box at that paragraph; the sorting states of section 4 | M | A grep test that no private thread text is in the build output; browser test at 375 and 1366 on Codex's page and on `/en/wlf-paper/`; the bar absent when the JSON is missing (the reading page still works) |
| **3. Versions and the PDF** | Download the PDF of any named version, and compare two versions in paper words | tag `paper/<slug>/v<N>` on "Publish this version"; a PDF per tag, made by Claude from the same HTML as the reading page with Codex's print styles, in the headless browser we already run (no LaTeX or pandoc is installed on the host); Versions tab; compare | M | The PDF's text equals the published text of the tag (a text extract compared in a test); the privacy scan runs on that text before the file is served; one page looked at by a person |
| **4. Claims and results join the record; readers may report** | See under Results what the paper found and which claims of accepted changes rest on what; as a reader, report an error that a person reads first | accepted claims become `claim` records and checks (the existing promotion path); Results tab from the study's findings and runs; the reader's report through the queue, with rate limits | M to L | `records check` reports no new disagreement; the life strip of the paper counts the same items as the tabs; queue test: nothing a reader wrote is in any public file before a person approved it |

**After that, on the author's word:** "Start your own paper from this" (the real fork), a publication PDF in a journal's
LaTeX or Typst template, drafts of a whole chapter, a one-way copy of public items to Forgejo for people who live in Git.

## 6. Risks

1. **Privacy: the WLF paper repository is publicly readable today**, without sign-in: the thesis source in `latex/`, the
   appendices with quoted posts, the process log and the research folder, all of which the editor hides from a reviewer
   (K3). A paper home with "Details for Git users", a PDF and a clone address makes that repository one click closer. This
   design adds no link to it until the author decides. Note that making files disappear from `main` does not remove them
   from the history; only a private repository (while the review is blind) or a rewritten history does. Until the decision:
   slices 1 to 3 run on the practice room and on the open papers; the WLF home shows no Git details and no PDF.
2. **Moderation.** Every word a reader sends can be an attack, an account name or a quoted post. Kept: a person reads
   before anything is shown (D-038); the word list and handle check run on every field of both forms and stop publication;
   the forms say "do not write names of people or accounts". The cost is the author's time: one more queue to read.
3. **Spam.** Invite-only writing removes most of it. For the reader's report (slice 4): the existing per-minute limits, one
   open report per paragraph per visitor, no links in a reader's text, the queue closed by one switch. Not solved: a patient
   person sending plausible false reports; sorting them is human work.
4. **Blind review.** A copy is a branch named after a made-up name: fine. But a writing style, the hour of a save, or "who
   was online" can still identify a person. Kept from earlier designs: day-only dates in anything public, no presence shown
   to other reviewers (K10 is still open), "a reviewer" in public history until reveal. New here: a change request is
   visible to the other invited reviewers; if reviews must be independent, requests are shown to the author only until she
   decides (one setting per paper; default: author only while blind).
5. **Git leaking into the UX.** The moments it leaks: two people changed the same paragraph (answer: both wordings, never
   the word "conflict"); a copy that is three weeks behind (answer: compared against today's text when sent, section 3);
   "where is my text" (answer: the banner "This is your copy" on every screen of a copy, and one open copy per person);
   something the editor cannot place (answer: "Lost its place", never dropped). If any screen needs the word "branch" to be
   understood, that screen is wrong.
6. **Two sources for one paper.** WLF has the Markdown chapters and a LaTeX thesis. A PDF built from one while people edit
   the other would show a different text. Slice 3 builds the PDF only from the text the editor publishes.
7. **Two owners on one page** (section 2.3). If the bar and the reading page drift apart in look, the home reads as two
   products. The bar uses the shared look's tokens once the "One look" slice has landed; until then it is scoped.

## 7. Open questions for the author

1. **The WLF repository:** private while the review is blind, or public and said so in the invitation letter? (This also
   settles Appendix D and the thesis source. It blocks the WLF home's PDF and Git details, not slices 1 to 3.)
2. **May a reader who is not invited report an error** (a person reads it first), or is that by invitation too for now?
   I designed the first and left it switched off until slice 4.
3. **Who sees a change request before you decide:** only you, or the other invited reviewers too? Default here: only you
   while the review is blind; everyone invited on an open paper.
4. **The PDF:** is a clean, paper-like PDF made from the reading page enough to start, or do you need a journal or thesis
   LaTeX format from the first day? The second needs a LaTeX or Typst build we do not have yet.
5. **Which real paper goes first after the practice room?** My advice: an open one (the OSOS design paper or the civic
   technology paper), not WLF, so the first real use cannot leak anything.

Still open from 16 December and needed here: how a reviewer is credited in public before reveal ("a reviewer" or her
made-up name), and who besides the author may close a claim about the author's own analysis.
