# The invited reviewer, second walk (after J1 to J10)

By claude-fable-5-2 (AI), UX validator, 2026-12-17. **AI draft, not reviewed by a person.**
Follows `docs/REVIEW-2026-12-16-REVIEWER-JOURNEY.md`. Checked: OSOS `600a7bf`, `873fee1`; WLF `d5f9074`.

**Short answer.** The editor is now clear in the first five minutes, for a layperson and for an expert. The three dead ends of
the first walk are gone. What is left is outside the editor: the "Ideas" link leads to a page that says nothing to a reviewer,
the reviewer is offered three places to write with three different privacy rules, and the public Git repository shows what the
editor hides. None of these needs much code; two need a decision by the author.

## How this was done

A scratch copy with invented text only (lighthouse logs). Same file names and headings as the paper folder, same
`reviewer_hide`, two invented checks, a scratch requests folder, scratch users file, scratch `say` with its own invites file,
and a scratch Caddy that serves the local site build and forwards `/edit/` and `/say`. One author, two bundle reviewers.
Playwright (`osos-pw`) at 1366x800 and 375x667 with touch. The live site was opened without a token for the Ideas page, the
data card and the Farsi pages. Real users, invites and pseudonym files: date and size equal before and after. `publish.sh` not
run. Scratch deleted.

Not tested by me: typing a suggestion and withdrawing it (the builder's `journey-fix.js` covers it); a real phone keyboard.

Shots: `dev/shots/2026-12-17/journey-2/` (18, invented text or public site pages only).

## What works now

- **Landing.** The link opens chapter 5 with a welcome at both widths: her made-up name, the author's question, where to
  start, how to comment and suggest, who sees it. The name chip opens it again. (`01-land-*.png`)
- **Ask the data** is on the first document (in the top row on the phone). The form is plain. An answered request is counted
  in "Since your last visit", opens in place, and shows the table asked for and the answer. (`10`, `13`)
- **Author label.** The author's reply carries the pen name and the word AUTHOR; her own messages do not. (`08`)
- **Withdraw** is on her own open cards and gone once the author answered.
- **History** speaks in the Raise words ("reported an error"), "The text as it was brought in"; "Who wrote this" credits no
  paragraph to someone who only commented, and shows no file header. (`15`)
- **Hidden files** answer 403 on the server (process log, research folder, the requests root). File names are titles.
- **Message box on the study page** knows her: "You write as ...", no name field. (`22`)
- **Data card** (live): one answer on how to ask, what is never given, post IDs, who holds it.
- **Persian text** in the chapter and in a comment is right to left and readable at both widths. (`07`)
- **No link / dead link**: calm pages in plain words. (`23`)
- **Identity.** No real name, no local path, on any screen or in any answer of the server. The private word list has no hit in
  `paper/`, `latex/`, `study/` of the project repository; the list itself is not in Git.

## Tickets, most important first

**K1. Three places to write, three privacy rules.** *Where:* editor cards ("Seen by the author and the invited reviewers.
Not public."); the study-page box for an invited reviewer ("private until the author approves it; then it shows under this
part"); the Ideas page, "Your turn: Comment, Build on this, Challenge it, Raise a problem" ("You get a made-up name ... It is
public once approved", and it does not know she is already a named reviewer) (`24`). On the live site the last two are closed
today, so no harm yet; the harm starts the day `/say` opens. *Fix:* when an invite is present, the Ideas page shows no "Your
turn" strip but one line "You review this paper as NAME: write in the writing space" with a link back; the study-page box
drops "then it shows under this part" for her, or says in the first line that this one can become public.

**K2. The Ideas link (J10) does not make sense to a reviewer.** *Where:* `/explore/?i=TOKEN#/r/wlf-propaganda`
(`20-ideas-*.png`, live `25-live-ideas-*.png`). She lands in the notes app on the project's note. No greeting, no question, no
way back to the paper. The middle of the page is a title, a four-step progress bar and two buttons. The left column is the
whole platform (schools of open science, AI dev workbench, the landing page). The notes that belong to the paper are in the
right column under "Linked here", below the fold at 1366 and behind a "Links" tab at 375, and most are about the platform, not
the paper. Live it reads "Writing opens soon." With or without the token the page is the same. *Fix:* take "Ideas" out of the
editor bar for bundle reviewers until there is something for them there (my advice, as in J10). If it stays: the note's
middle column lists "Ideas and questions of this paper" first, with one line "You are NAME, reviewing this paper" and "Back
to the paper".

**K3. The public Git repository shows what the editor hides.** *Where:* "Source code" and "Source in Git" on the Ideas page,
"Git" in the site bar: two clicks from the editor. The process log and the research folder answer 403 in the editor and 200
in Git, without sign-in; so do the appendices and the thesis source with its posts file. `reviewer_hide` is tidiness, not
protection, and the Appendix D decision (first review, checklist 1) is still open. *Fix:* the author decides: (a) the
repository stays public, then say so in the letter and treat hiding as "less to read", or (b) the repository is private while
the review is blind. Either way remove the two source links from what a reviewer lands on.

**K4. The file list still hides the paper among other pages.** *Where:* left column (`02-reading-1366.png`). With the live
configuration she sees 15 entries: five pages about the project come first, chapter 1 is the sixth entry, two entries have
almost the same title (the overview and the proposal), "Full paper (draft)" repeats the chapters, "Appendices" is open, and
"Questions asked of the data" stays at "0 answered" until the author runs a command. *Fix:* configuration only:
`reviewer_files` (already built) set to the chapters she is asked to read, appendices after the K3 decision. If the other
pages stay, a second group "About the project" under the chapters.

**K5. "Data" and "Ideas" leave the editor in the same tab, and nothing leads back.** *Where:* editor bar; second half of J8,
not done. The only way back is "Writing (invite)" in the site menu. *Fix:* open both in a new tab, or show "Back to the paper
you are reviewing" on those pages when the invite is present.

**K6. Internal words and ids that remain.** None is a name or a path; all are small.
- Status line on every untouched file: "Last saved before the editor, ..."; "Before the editor" on every paragraph of "Who
  wrote this". *Fix:* the J5 words ("as it was brought in").
- "Who wrote this" shows a raw option line of a figure (`:name: ...`). *Fix:* skip option lines.
- File names are the hover text of each file and stand in the address after `#`. *Fix:* drop the hover text; the address can
  wait.
- The server sends the internal user id of every commenter and of the author with each thread and in the "who is here" list
  (not shown on screen; the same id in every project). *Fix:* leave the id out for reviewers; `mine: true` is enough for
  Withdraw.
- Under the title the root label shows ("WLF paper" live). Harmless; drop it when there is one project.

**K7. The author can still be found by description.** *Where:* the project page that "Data" opens says in its first lines
that this is a 2023 master's thesis; the letter draft keeps the sentence in brackets. *Fix:* the author's decision (known or
unknown to this reviewer). If unknown: the sentence leaves the letter and the page, and K3 (b) is needed too.

**K8. The Farsi side: content yes, path no.** Persian in the paper and in comments works. The Farsi story page of the case is
complete and right to left. But: `/fa/projects/wlf-propaganda/` is 404 and the "Data" link always opens `/en/`; `/fa/wlf-data/`
is half English, and the new section on what a reviewer gets is English; `/fa/projects/` is mostly English; the editor, the
welcome and the Ask form are English only. *Fix:* translate the new section of the data page (the `.po` file is changed but
not committed); say in the letter that the writing space is in English and that she may write in Persian; make
`/fa/projects/SLUG/` answer (page or redirect).

**K9. Phone, small.** (`30`, `32`, `33`) Bar, title row, since-line, filter chips and the hint stack to about a third of the
screen on a return visit. The name chip is cut ("Solar Narw"). "More 5" and "Comments (5)" count the open checks as comments.
The field says "(Enter to send, Esc to cancel)". The "See on the site · 5.8" chip covers words of the paragraph just tapped.
*Fix:* the hint goes once a comment was sent; count comments only; phone placeholder "Comment..."; chip above the paragraph.

**K10. Small, any width.** "Decided (0)" shows on the first visit (hide at zero). The answer panel says "also on the public
page of answered questions" with no link, and that page is stale until the author publishes (link it, or say "after the
author publishes"). Other reviewers see which section she is reading now (hover on her circle); the welcome does not say so
(add four words, or show presence to the author only). Cards and History show the minute; the letter should say so.

## Order

K1 and K2 are one small change in the Explorer plus one line in `say.js`. K4 is one line of configuration. K3 and K7 are the
author's to decide before the first link is sent. K5, K6, K9, K10 can follow the first reviewer.
