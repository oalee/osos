# Writing together online: UX design (A-016)

Written by claude-fable-5-2 (AI), 2026-12-10. Not reviewed by a person. Based on the author's decision A-016 ("like Overleaf: see who is editing, comments I can answer and resolve, suggestions I accept or not, several ways in that connect"), the local editor at `127.0.0.1:8130` and the live site. Screenshots: `/tmp/claude-1000/s/999184848974/scratchpad/fable-collab/` (`S/` below; temporary, copy what you need).

## 0. What exists and what is wrong with it

- **The editor is good and local only.** Rich text and Source on one Markdown file, comments and suggestions as CriticMarkup, margin cards with Reply / Resolve / Accept / Reject, every save a named commit, History with word diff. `S/editor-rich-desk.png`, `S/editor-source-desk.png`
- **The supervisor cannot reach it.** On the site she gets a form that sends nothing: type a paragraph number by hand, then leave for an e-mail program with an empty "To" line, a printed sheet, or a Git account. `S/site-comment-form-desk.png`
- **Gaps in the editor itself:** a comment needs toolbar button, pop-up, Add, Save (4 clicks). "Resolve" deletes the thread (only Git remembers). Suggestions carry no name or date and cannot be discussed. No "accept all". No presence. Two people saving get a merge dialog. History is one raw patch per commit (`@@ -738,3`), with no "since my last visit". The file list shows 60 site files to someone who came for one chapter.
- **At 390 px it is broken:** the header overlaps itself, the file list takes 250 px and the text column is one letter wide. `S/editor-rich-phone.png`

## 1. Use cases

People: **the author**, **the supervisor** (reviewer; not technical; often on a phone), **a public reader**. "Today" counts clicks or taps before typing; "not possible" means there is no online path at all.

| # | Story | Today | Target |
|---|---|---|---|
| U1 | **Both edit chapter 5 at once.** The author rewrites 5.2 while the supervisor reads 5.4 and fixes a sentence. Each sees the other's name, colour and place. Nobody presses Save; nobody loses text. | Not possible online. Locally the second person to save gets "The file changed since you opened it". | 0 clicks: open the link and type. |
| U2 | **Comment, reply, resolve.** The supervisor selects a sentence and asks "is this backed by chapter 4?". The author sees it beside the text, answers, fixes the text, resolves. The thread stays findable under "Resolved". | Supervisor: 6 steps through her own e-mail; no reply or resolve. In the local editor: 4 clicks, and Resolve deletes the thread. | Comment: select, 1 click, type, Enter. Reply: type in the card, Enter. Resolve: 1 click. Reopen: 2. |
| U3 | **Suggest, accept or reject.** The supervisor rewrites a paragraph; the old text stays struck through and the new is marked with her name. The author accepts or rejects each, or all at once, and can answer a suggestion ("why?"). | Not possible online. Locally: switch to Suggesting, Save; no name, no discussion, no accept all. | Reviewer: 0 clicks (she is always suggesting). Author: 1 click each; "Accept all (5)" 1 click, with Undo. |
| U4 | **"What changed since she last looked?"** The author opens the chapter on Thursday. One line says what the supervisor did since Tuesday; one click marks those places in the text. | History, then one click per commit, reading patches; comments are not shown. 1 + N clicks. | 0 clicks to see the summary, 1 to see it in the text. |
| U5 | **Supervisor on a phone.** On a train she opens the link from a message, reads chapter 5 and leaves three comments. She never sees Markdown or a file list. | Editor unusable; site form is 6 steps and leaves the site. | Tap a paragraph, tap Comment (2 taps), type, Send. |
| U6 | **A public reader comments on the paper.** No account. The comment goes to the author's queue; the page says so. The author approves (it becomes a normal thread), answers or discards. | 6 steps, own e-mail program, must know the author's address. | 2 clicks: Comment on the paragraph, Send. Author: 1 click to approve. |
| U7 | **Someone wants to suggest a change or build on an idea.** A reader corrects a number in a paragraph, or wants to start work that builds on the idea. | Nothing is sent ("not open yet"). | Suggest: 2 clicks (Suggest a change on the paragraph, Send), queued like U6. Build on this: 1 click to a filled-in project proposal that links back to the idea. |
| U8 | **Back to an earlier version.** The author regrets Tuesday's rewrite of 5.2 and wants Monday's text, for the chapter or for one paragraph. | 4 clicks (History, commit, Bring back, Save); whole file only. | 3 clicks (History, version, Restore); also "Restore this paragraph". Restoring is a new commit: nothing is lost. |

Rule from these: **commenting never needs Save, a pop-up, a paragraph number or another program.**

## 2. One document, several ways in

**One address per document.** `/edit/<project>/<file>#p=<paragraph>` opens the chapter at that paragraph, for everyone, in every view. Three views of the same live document, as a switch that is remembered per person:

- **Read** (the public site): what everyone sees. Signed-in people also see the comment margin there.
- **Rich text** (like Google Docs): default for the supervisor.
- **Source** (like Overleaf: Markdown left, preview right): default for the author.

**From the site into the document.**
- Every paragraph of a project document shows a small **Comment** control in the margin on hover (on a phone: after a tap). Selecting text shows the same control at the selection.
- Signed-in (author, reviewer): the comment box opens right there in the Read view, beside the paragraph. No page change. **Edit** in the column header opens the editor at the paragraph that is on screen.
- Public: the same control opens the same box with one more line, "Your name (optional)", and the sentence "The author reads this before it appears." (U6).
- The shell and the editor are on the same host, so the shell asks `/edit/api/me` once and knows the role. No second login.

**Finding the paragraph.** The site shows built HTML, the editor shows Markdown. The link carries the file, the paragraph number the build already makes (5.12) and the first 80 characters (or the selected text). The server looks for the quoted text in the Markdown first, then the number, then the section heading. It never fails silently: if nothing matches, the comment attaches to the section and says "the text has changed".

**Getting in: a personal invite link.** The author presses **Invite**, types a name, picks a role and gets one link to send by any messenger. Opening it signs that browser in for 90 days and lands on the document. No sign-up, no Git account, nothing to remember. The same link works again on her phone. A reviewer sees only the project she was invited to, not the site's files.

**Data model: everything is in Git, in two files per chapter.**
- **In the Markdown file (CriticMarkup, as today):** suggestions `{++ ++}`, `{-- --}`, `{~~ ~> ~~}` and the highlighted text of a comment, each followed by a short id: `{==the sentence==}{>>c12<<}`, `{~~old~>new~~}{>>s7<<}`. The mark is ordinary text inside the paragraph, so it **moves with the text** under any edit, in both views and under live sync. `tools/strip_critic.py` already removes all of it from the public build.
- **In a sidecar file `.review/<file>.threads.jsonl` in the same repository:** one line per thread: id, kind (comment, suggestion, public), status (open, resolved, queued, discarded), the quoted text with 40 characters before and after, and the messages (who, when, text). Sorted by id, one line each, so Git diffs and merges stay clean. Chat no longer pollutes the prose diff, and replies never collide with someone typing in the paragraph.
- **Survival rules.** Resolve: the mark leaves the Markdown, the thread stays in the sidecar as resolved with its quote and the commit. Reopen: the mark is put back by searching for the quote; if the text is gone the thread shows as "the text was changed" at its section. If someone deletes a paragraph that carries open threads, the server notices the missing ids on the next commit and lists them at the top of the margin as "text deleted", with Restore. A thread is never dropped.
- **Old comments** written as `{>>Name: text<<}` are converted to id + sidecar the first time a file is opened online; one commit, named "Move comments to threads".
- Per person and file the server keeps `last seen` (commit and time) for U4. This is private state, outside Git.

## 3. Live collaboration

**Presence (stage 1, no live typing needed).** Top right: one coloured circle with initials per person here; hover or tap gives "Supervisor · chapter 5, Topic Analysis · 2 min". The chapter list shows the same dot on the chapter someone is in. In the text, a thin bar in that person's colour marks the paragraph their cursor is in, with a name flag. Colour is fixed per person at invite and never appears without the name. Mechanism: each browser reports file and paragraph every 10 s; gone after 30 s of silence.

**Live typing: two options, genuinely uncertain, build both on one chapter and compare.**

| | L1: Yjs on the Markdown text | L2: no CRDT, autosave and merge |
|---|---|---|
| How | One shared text (`Y.Text`) per file is the truth. Source binds to it with `y-codemirror.next` (live characters, coloured cursors and selections). Rich text cannot use `y-prosemirror` directly, because that shares a different structure than Markdown: it writes its changes into the shared text paragraph by paragraph and re-reads paragraphs others changed. A small Node websocket service beside `server.py`. | Each browser sends its text 2 s after typing stops; the server merges three ways and sends the result to the others (server-sent events from the existing Python server). |
| Good | The Overleaf feeling the author asked for. No conflicts, works after a dropped connection. | A few hours. No new service. Both views work as they are. |
| Bad | The Rich-text bridge is the risk: cursor jumps and round-trip noise when a paragraph is re-read. One more process to run and restart. | Not live by the letter. A paragraph is one line in these files, so two people in one paragraph collide; needs a word-level merge to be bearable. |

**Recommendation: L1.** The author named Overleaf, and two people in one paragraph is exactly the supervision case. Reduce the risk in order: Source live first (standard, low risk), Rich text second with paragraph-level sync. Keep L2's autosave as stage 1's behaviour and as the fallback when the websocket is down. If the Rich bridge is still jumpy after a day, ship "Rich text shows others' changes when they pause" and say so in the status line.

**Saves become commits, without a Save button.** The status line always says one of: "Saving…", "All changes saved 14:02", "Offline: your changes are kept and will be sent". A commit is made per person when that person has paused for 2 minutes, when they leave, and every 10 minutes of steady typing. Author of the commit is the person; if two people's changes cannot be separated, the second is added as `Co-authored-by`. The message is written for them: "Supervisor: 3 comments, 2 suggestions in chapter 5". Thread actions (comment, reply, resolve) commit at once. **Save version** (was Save) names a moment: "Draft sent to committee"; named versions are bold in History. The server still never pushes.

**Conflicts.** Stage 1: a clean three-way merge is applied silently with a note "merged with Supervisor's changes"; a real collision shows both versions of that sentence, side by side, with "Keep mine / Keep hers / Keep both". Stage 2: none while live. **Changes from outside the editor** (an agent, a pull, a text editor on the author's machine) are detected by the file's hash, merged into the live text and shown to everyone as "Changed outside the editor by <commit author>". This will happen daily here; test it first.

## 4. Comments

- **Start:** select text and a **Comment** chip appears at the selection (also `Ctrl+Alt+M`); no selection: the control in the margin comments on the paragraph. A card opens beside the text with the cursor in it. Enter sends, Shift+Enter makes a new line, Esc cancels. No pop-up, no Save.
- **The card:** coloured initials, name, time ("Tue 14:10"), text; replies underneath; a reply line that is always visible; **Resolve**; a menu with Edit and Delete for your own messages. Suggestion cards are the same card with "old becomes new" on top and **Accept / Reject**, so a suggestion can be discussed before it is decided.
- **Where the cards are: two options to build and compare** (same card, two containers). **M1 margin:** cards sit beside their text; clicking a card or its highlight lines that card up exactly and moves the others (as in Google Docs); long threads fold to first and last message. **M2 panel:** one list in a right-hand panel, in document order, with filters Open / Resolved / For me; clicking scrolls the text. Recommendation: M1 from 1100 px wide, with M2 as the "All comments" tab of the same margin; under 1100 px and on phones only M2, as a sheet from the bottom, and a count chip at the end of each paragraph that has threads.
- **Resolve and reopen:** Resolve folds the card away with an "Undo" for 5 s. "Resolved (12)" at the top of the margin lists them; each has **Reopen**. Author and reviewer can both resolve. Accepting or rejecting a suggestion closes its thread with "accepted by …".
- **Mention:** `@` lists the people on this document. A mention puts the thread in that person's "For me". With two people this is small; build it in stage 2.
- **On return:** a line above the document, "Since Tuesday 14:10: Supervisor left 3 comments and 2 suggestions, and answered 1 · Show". Show marks changed paragraphs with a bar and steps through them with Next. The browser tab shows "(3)". The dashboard's "Since you were here" gets the same line. E-mail ("a daily summary, only when there is something") comes later and needs an address and a mail service: a question for the author, not for now.
- **Phone (U5):** the Read view is the review tool. Tap a paragraph: a bar "Comment · Suggest a change". Suggest opens the paragraph's text in a box to edit; the difference becomes a suggestion. No Source view and no file list under 700 px; the chapter list is a menu.

## 5. Access and safety

- **Roles.** **Author:** edits, accepts and rejects, resolves, restores, invites, approves the queue. **Reviewer** (supervisor): comments, replies, resolves, suggests; her typing is always a suggestion. **Commenter** (public, no link): one comment or one suggested change at a time, into the queue.
- **The server enforces the role, not the page.** A reviewer's change is accepted only if rejecting all suggestions in it gives back the text that was there. Public input never touches the Markdown file or the sidecar before approval; it waits in a queue outside the repositories.
- **Invite links.** One per person, 128 random bits, stored only as a hash in the editor's local users file. Opening it sets a session cookie (HttpOnly, Secure, SameSite=Lax, path `/edit/`) and redirects to an address without the token. The author's **People** panel lists who has access, role, last seen, with **Revoke** (ends that person's sessions at once) and **New link**.
- **Transport.** `server.py` stays on 127.0.0.1. One route in `deploy/site.Caddyfile` sends `/edit/*` (and the websocket in stage 2) to it; HTTPS comes from the public server already in front. The Host check learns the public name; writes keep the required header and get an origin check. `/edit/` is `noindex`.
- **Limits.** Signed-in: 60 writes a minute. Public: 5 comments per 10 minutes per address, 2,000 characters, a hidden trap field, queue capped at 200. Comment text is always shown as text, never as HTML. File size cap stays 5 MB.
- **Privacy.** The editor only commits locally. Publishing still goes through `publish.sh` and the privacy check, and the build strips all review marks. **Open question for the author:** the paper's repository is public on the Git site, so the supervisor's suggestions and the `.review/` threads become public with her name when it is pushed. Either the invite page says so in one sentence and she agrees, or `.review/` lives in a private repository beside the project. Default until answered: private repository.

## 6. What to remove

- The shell's "Comment on this chapter/section" form with e-mail, Git issue, Copy the text and the hand-typed paragraph number: **removed.** The paragraph Comment control replaces it.
- "Show paragraph numbers" button: removed from the reading view (numbers stay on the print page).
- "Print the paper with numbered paragraphs": kept as one small link, "Print version", at the top of the paper. Some supervisors read on paper; it is not a comment path any more.
- The read-only "Source" tab: becomes **Edit** for signed-in people (opens the editor at this place). For the public, "View source" is a link inside History.
- In the editor: the Save button and "What did you change?" box (become "Save version"), "Enter your name" (the invite knows it), the comment pop-up, the Editing/Suggesting switch for reviewers, the file list for reviewers (they get the chapter list of their project).

## 7. Build plan

**Stage 1: online, comments and suggestions that work (a few hours).**
Invite links, sessions and roles; the `/edit/` route; threads in the sidecar with ids; the selection chip and in-card writing; names and times on cards and suggestions; Resolve / Reopen / "Resolved" list; Accept all / Reject all with Undo; autosave with silent clean merge; presence circles and the paragraph bar by 10-second reports; the "since your last visit" line; reviewers see only their project; a phone layout that hides the file list and puts cards in a bottom sheet; "Comment" and "Edit" links from the site's Read view into the editor at the same paragraph.
*Done when* (a Playwright run with two browsers, plus one at 390 px): the supervisor's link opens chapter 5 with no other screen; she selects a sentence and comments in 1 click, and the author's open page shows the card within 15 s without reloading; the author replies and resolves, she reopens; she rewrites a sentence and the author sees a named suggestion and accepts it, then "Accept all" clears the rest; each sees the other's circle and paragraph bar; `git log` shows commits under both names and none says "Edit <file>"; a reviewer's attempt to change text directly is refused by the server; a revoked link gets a plain "this link no longer works"; at 390 px there is no sideways scroll and a comment takes 2 taps; from the public page, "Comment" on paragraph 5.12 lands on that paragraph.

**Stage 2: typing together (1 to 2 days).**
L1 on Source, then Rich text; L2 kept as fallback; real cursors and selections; commit batching per person; outside changes merged in; commenting in place in the site's Read view for signed-in people; `@` mentions; M1 and M2 both built and switchable for the comparison (`dev/options.yml`).
*Done when:* two browsers typing in the same paragraph for 60 s end with identical text and no dialog; a cursor appears in the other window within 1 s; cutting the connection for 30 s and returning loses nothing; a file changed by an agent on disk appears in both windows with its banner; a Rich-text edit of one sentence still makes a commit that touches only that line; the author has tried L1 and L2 and M1 and M2 on chapter 5 and picked.

**Stage 3: the public (1 day).**
The paragraph Comment and "Suggest a change" for visitors; the queue in the editor and the dashboard with Approve / Answer / Discard; approved items become normal threads marked "public reader"; "Build on this idea"; removal of the old form (section 6); optional e-mail summary if the author wants it.
*Done when:* a visitor with no account sends a comment in 2 clicks and reads "the author reads this before it appears"; it is in the queue within a minute and nowhere in Git or on the site; Approve makes it a thread at the right paragraph; the sixth message in 10 minutes from one address is refused; a script finds no "Write an e-mail" or "Open a Git issue" on the site; nothing a visitor typed is public without Approve.

**Order if time is short:** stage 1 alone already replaces the rejected form for the one person who matters now, the supervisor.
