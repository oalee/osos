# The first invited reviewer, walked end to end

By claude-fable-5-2 (AI), UX designer, 2026-12-16. **AI draft, not reviewed by a person.**
Goal it serves (author, 2026-12-16): "a platform I can share with researchers to review and contribute to my paper, with my dataset."

**Short answer: not sendable today.** Reading, commenting, suggesting, Raise, Discussion, History and the "Since your last visit" line
work at 1366 and 375. Three things stop a first invite: the "Ask the data" button does not appear on the document the link opens;
an answered data request cannot be read by the reviewer; and every reviewer can open Appendix D, which holds 20 posts word for word
with the group of each account. Seven smaller things confuse. The fixes are small (section 3).

## 1. How this was done

A scratch copy, nothing real. A scratch editor (port 8240, live typing 8241) with its own users file, review folder and requests
folder; a read-only **copy** of the paper folder and of `study/checks.yml` in a new scratch Git repository, root "WLF paper", blind
and private as in the real configuration; a scratch `say` service (8242) with its own invites file; a scratch Caddy (8250) that
serves the built site (`site/_build/html`, read-only) and forwards `/edit/` and `/say` to the scratch services, so the Ideas, Data and
paper links resolve as they do behind the real site. One reviewer bundle made with `tools/invite.py bundle --start "WLF paper/wlf-paper-5-propaganda-analysis.md"`
(`OSOS_EDITOR_USERS`, `OSOS_EDIT_URL`, `OSOS_CHIPIN_INVITES` pointing at the scratch). One scratch author to answer.
Playwright (docker `osos-pw`, host network) at 1366x800 and 375x667 (touch). All stopped afterwards.

Not touched: `editor/users.local.json`, `editor/invites.local.txt`, `editor/pseudonyms.local.json` (date and size compared before and
after: equal), the real threads, the real paper repository, the live editor, the real `say` queue. `publish.sh` not run.

Screenshots (51) are in `/tmp/claude-1000/s/397733211581/scratchpad/rj/out/` only. They show text of the private paper, so I did not
put them in the repository. That folder does not survive a reboot.

Limits. The site in the walk is the current local build, not the live site. The author's side was played only as far as needed
(reply, accept, decline with a reason, answer a request by editing the request file). Selection on the phone was a triple tap, not a
long press with handles. I did not read X's or Zenodo's terms today. Persian text entry in comments was not tried.

## 2. The journey, step by step

Verdicts: **Works**, **Rough** (works, but a stranger hesitates), **Broken** (dead end), **Risk** (privacy or trust).

| # | Step | What happened | Verdict |
|---|---|---|---|
| 1 | Read the letter | Clear and honest. But five things in it are not true of the system today: "before anyone else reads it" (the paper is public on the site and in a public repository); "Ask the data button" (hidden, step 12); "the answer is published" (the reviewer cannot read it, step 13); the made-up name of the author is not given, so she cannot tell who answers (step 9); "roughly two hours" for a chapter that exports to 37 pages. It names "a master's thesis from 2023", which identifies the author to anyone who searches. | Rough. Fixed in the draft where wording was the problem |
| 2 | Open `/edit/` with no link (a curious colleague) | A calm page: "This is the writing space for invited reviewers", invite only, project home, read the paper. "How to ask for access. A message box on the project page opens soon." | Works |
| 3 | Open the link | Signs in, lands in chapter 5 in the reading view, name "Ivory Heron" top right, the token is removed from the address. At 1366 there is **no welcome**: no "you are Ivory Heron", no question, no "select a sentence". The one question of the invite (`--question`) is shown nowhere in the product. At 375 one line: "Select a sentence, then tap Comment." | Rough |
| 4 | Look around | Left: 17 raw file names (`wlf-paper-5-propaganda-analysis.md`, `method-evidence.md`, `wlf-process-log.md`, `wlf-propaganda-proposal.md`, `wlf-data-requests.md`). Title of the page is the file name. Status line: "Last saved by Earlier author". A stranger does not know which of the 17 she is asked to read, or what "Earlier author" is. | Rough |
| 5 | Read | The chapter reads as a page; citations, tables and Persian render. Nine yellow "Open check" cards beside the text, in plain words; they are the best part of the page. No paragraph numbers, although the site, the checks and the author's replies speak in numbers ("see 5.12"). In the appendices one figure shows its code (`:::{figure} figures/...`). Every open asks for an empty picture and gets a 404 (not visible to the person). | Works, two blemishes |
| 6 | Comment | Select, "Comment" and "Raise" appear at the selection (in the bottom strip on the phone), type, Enter. The card says "Seen by the author and the invited reviewers. Not public." Sent at once. On the phone the field says "(Enter to send, Esc to cancel)". | Works |
| 7 | Suggest a change | Typing over a word shows it struck through and the new word in green; the card reads "delves into becomes presents". The toolbar says "Your typing is recorded as suggestions for the author." Typing a second time on the same word appends ("describesdescribes"): she cannot correct her own suggestion. | Works, rough at the edge |
| 8 | Raise: question, error, needs evidence | The menu has four plain verbs. Error asks "What is wrong?" and "What it should say"; needs evidence asks "What would show it". Cards carry a sign and a word; filter chips count them. | Works |
| 8b | Take something back | **Her own cards have no button at all.** A typo, a wrong paragraph, or her own name typed by mistake stays, visible to the author and every other reviewer. The letter asks her not to write names; the product gives her no way to undo it. | Risk |
| 9 | The author answers | The reply arrives; the state goes to "Answered". The author is shown as one more animal ("Solar Newt" in the scratch) with **no sign that this is the author**. On the site the author has a different made-up name ("Jolly Ocelot"). She cannot tell the author from a fellow reviewer. | Rough |
| 10 | Discussion | "Discussion" opens a box about the whole document or one section: "Kept in the project's record. Read by the author and the invited reviewers. Not public." | Works |
| 11 | History | Lists every action with name and minute. Her needs-evidence item is listed as "raised a question". Her suggestion is not listed until the author decides. A comment opens as "The words did not change in this save." Words a reviewer does not need: "Saves", "init", "before the editor", "Details for Git users". **"Who wrote this" credits whole paragraphs of the chapter to the reviewer** who left a comment or a suggestion in them, and starts with the raw file header (`made_by: ... claude-sonnet-5-5`, `(sec:snap)= #`). In a project where the letter says a comment does not make her an author, the screen says she wrote the introduction. | Risk (trust) |
| 12 | Ask for the data | **The button is not there.** On the document the link opens, "Ask the data" never appears at 1366 and is missing from More at 375. It appears only after she opens a second file. Cause: `openFile` calls `refreshAsk()` before it sets `S.id` (`editor/src/main.js` lines 907 and 910), and `refreshAsk` returns when `S.id` is empty. Once found, the form is good: the nine open checks as claims, an example of a table, the rule (totals, never below 10 accounts, published without her name, do not write your name here). An empty send is refused in plain words. After sending: "Sent. The author answers within 14 days, as totals." and "Asked, waiting". | Broken (found only by accident) |
| 13 | See what happens next | For comments and suggestions: good. On return: "Since your last visit: 1 answered, 1 accepted, 1 declined · Show"; "Decided (2)" lists both with the reason of the decline. For the data request: **the row turns to "Answered" and that is all.** The answer is not shown, the row is not a link, the since-line does not count it, and the public page (`wlf-data-requests.md`, which she can open in the file list) still says "0 answered" until the author runs a command by hand. She asked, the author answered, and she cannot read it. | Broken |
| 14 | The study page ("Data" in the top bar) | Opens in the same tab and leaves the editor; the way back is "Writing (invite)" in the site menu, which a stranger will not guess. The dataset card is clear on what was collected and what is never published. On how to check a claim it says: "How to ask it something. Today: write to the author. Later: send a program." It does not mention "Ask the data". "Who holds it: not stated yet." Nothing on what an invited reviewer may get. | Rough |
| 15 | The reply box on the study page | It is the public message box. It does not know her: no "you write as Ivory Heron", and a field "Your name (optional; shown with your message if it is approved)". The message is stored with no link to her invite. Sent: "Received at 22:41. A person will read it." On the live site `/say` is closed, so there she will see "opens soon" or nothing. | Risk (it asks for her name) |
| 16 | Ideas | Opens the idea notes of the whole platform (Education 11, "A tree of science through time", ...). Nothing greets her, nothing is about the paper, the question of her invite is not shown. The how-to promised "the notes of the project". | Rough: a detour for a paper reviewer |
| 17 | Come back another day, another device | The link works again, on any device, any number of times, for 90 days per browser. Good for her; it also means the link is a key that must be kept private that never expires. A forwarded letter is a second reviewer writing under her name. A dead link says "This link no longer works. Ask the author for a new one." | Works; say it in the letter |

### Privacy: does a real name, handle or post leak?

| Checked | Result |
|---|---|
| Real name of the author or reviewer on any screen of the editor | None seen. Names are animal names everywhere, the commit names too. The private word list (`tools/privacy_scan.py`) has no hit in any file a reviewer can open (17 Markdown files, the reference file, the two case files) |
| Account handles (`@name`) in the text a reviewer can open | None. Mentions are written `@[user]` |
| Posts quoted word for word | **Yes: Appendix D** (`wlf-paper-8-appendices.md`, in every reviewer's file list): 20 posts in full Persian text with translation, the day, a follower range and the group ("Monarchy"). Exact text can be searched on X, which leads to the account, and the table has then told the reader that account's political group. The data card says "nothing from the paper's examples of posts" is shown; the paper folder shows them. This is step A1 of the reviewers design, still open. The same appendix gives follower ranges while the data page says follower counts could not be collected |
| The author by description | "2023 master's thesis" is in the letter and on five pages of the folder. Title, year and topic find the thesis and its author. If the author chose not to be known to a reviewer (A3), this undoes it |
| The reviewer's address | The editor's own log wrote no request line in the whole walk. The web server in front of it was not examined (same open step as in the design) |
| Minute of writing | Shown to the author and to every other reviewer (cards, History). The letter promises "the day, not the hour" only for what is published; say so |
| The study-page box | Invites her to type her name (step 15) |
| Things only the author sees | The author's view opens in Source with the invite's raw marks; the request file carries her internal id (`uid`). Both stay on the author's side. The public requests page leaves out name, id and program, as designed |

### Is the dataset path clear?

No. A reviewer who asks "what can I get, how, under what terms" finds three different answers:

| Place | What it says |
|---|---|
| Letter and how-to | Ask a table through "Ask the data"; totals, never below 10 accounts; within 14 days; published without your name |
| Data card on the study page | "Today: write to the author. Later: send a program." "Who holds it: not stated yet." |
| `wlf-data.md` in the editor | Raw posts and usernames never; code and group totals later; "outsiders will later be able to submit code" |

None of them says in one place: (1) you get totals only, by asking; (2) you do not get posts, accounts, or the group of an account,
ever; (3) Post IDs are not offered now, and why; (4) what you may do with an answer (it is public, cite it); (5) do not copy a quoted
post out of the paper. The tiers of the design (section 3) exist only in the design.

Post IDs and X. Not offered today, and nothing a reviewer sees mentions them, which is right for now but should be said, because a
researcher in this field will ask. From memory, not read today: X's developer terms let researchers share Post IDs and account IDs
(not text) for others to fetch again, and those terms are written for data obtained through X's own interface. This collection was
scraped with snscrape, outside that agreement, so "X allows sharing IDs" cannot simply be claimed for it; somebody responsible has
to say (step A8 of the design). Until then the honest sentence is the one now in the letter draft.

## 3. Top 10 fixes, as tickets

Sizes: **S** up to half a day, **M** one to two days. Order is the order to build.

| # | Ticket | Size | Done when |
|---|---|---|---|
| J1 | **"Ask the data" shows on the first document.** `editor/src/main.js`, `openFile`: call `refreshAsk()` after `S.id = id` (or pass the id). Add a test that opens the editor through a link with a start file and never clicks a second file | S | Button visible at 1366 and in More at 375 straight after the invite link opens; `ask-data.js` extended |
| J2 | **The reviewer can read her answer.** In the Ask panel each of her requests opens to show the table she asked for and, when answered, the Answer section (or the reason when declined). Count it in "Since your last visit" ("1 data question answered"). Regenerate the public requests page when the author sets `publish: "yes"`, or say on the row "public page updates when the author publishes" | M | Asked, answered on the author's side, and on her next visit she reads the totals without leaving the editor |
| J3 | **A reviewer sees only what she is invited to read.** A per-project list of files for reviewers (config, for example `"reviewer_files": {"WLF paper": ["wlf-paper-*.md"]}`, and an `--only` option on the invite), enforced on the server, not only hidden in the list. Show chapter titles ("5 Propaganda analysis"), not file names. Blocked by the author's decision on Appendix D (checklist 1) | S to M | The file list of a reviewer shows the chapters by title; a hidden file answers 403 |
| J4 | **Take back my own words.** "Delete" on her own comment, question, item and reply; "Withdraw" on her own open suggestion (the text returns to the original). The server removes the words from the thread file; the private history keeps them, so the letter says "tell me and I remove it for good" | S | A reviewer deletes a comment she wrote; it is gone for everyone on reload; the server refuses deleting another person's |
| J5 | **History for a reviewer is true and plain.** Hide "Who wrote this" for reviewers until it ignores comment and suggestion marks (today it credits the paragraph to whoever commented in it) and skips the file header. Name the kinds rightly ("said this needs evidence", "reported an error"). Replace "init / before the editor" with "The text as it was brought in"; keep "Details for Git users" folded | S | A reviewer who only commented is credited with no paragraph; the list uses the four Raise words |
| J6 | **A first-visit welcome.** One panel on first open, both widths: "You are Ivory Heron here. The author asks you: <the invite's question>. Start with chapter 5. Select a sentence to comment; type to suggest. Seen by the author and the invited reviewers; not public." with "Start reading". Store the question on the editor user at `bundle` time. Clicking the name chip shows it again | S | The question of the invite is visible in the product, not only in the letter |
| J7 | **Show who the author is.** A small "author" label on the author's cards, avatar and History rows (role only, never a name). Use one made-up name for the author in the editor and on the site, or drop the site's name from the study page while the review is blind | S | In a thread, a reviewer can tell the author's reply from another reviewer's |
| J8 | **One data path, said once.** On the dataset card and in `wlf-data.md`: three lines "What you can get / How / What you never get", the row "How to ask it something: invited reviewers use Ask the data in the writing space; totals only, never below 10 accounts", a line on Post IDs (not offered now, why), who holds the data, and remove or correct "nothing from the paper's examples of posts" and the follower-count contradiction. "Data" and "Ideas" in the editor bar open in a new tab, or the study page shows "Back to the paper you are reviewing" when the invite is present | M (mostly words; the author must check them) | Letter, how-to, card and `wlf-data.md` say the same thing |
| J9 | **The study-page box knows an invited reviewer.** With an invite present: hide the name field, show "You write as Ivory Heron", send the invite with the message, and say that the answer comes in the writing space. Without `/say` on the live site, hide the box for her and point to Discussion in the editor | S | No field asks an invited reviewer for her name |
| J10 | **Ideas: land on the paper, or leave it out.** For a reviewer bundle, either open the notes linked to this project with a greeting and her question, or do not show "Ideas" in the editor bar in the first slice. I would leave it out: it is a second place to learn before the first has been used | S | A paper reviewer is not sent to "A tree of science through time" |

Listed, not in the ten: no paragraph numbers in the editor (the checks and the author's habit use them; M); the `:::{figure}` code
showing in the appendices; the empty picture request (404) on every open; "(Enter to send, Esc to cancel)" on the phone; the name
chip cut to "Ivory Her" at 375 and doing nothing when pressed; the More badge counts the nine checks as if they were comments (13);
the "Decided" panel stays open when another file is opened; the claim list in the form is cut at 90 characters and not in the order of
the text; typing twice on a suggested word appends; "Last saved by Earlier author"; the 14 days are fixed in the code; the author's
view opens in Source, where Accept is easy to miss (switch to Rich text); `tools/invite.py` writes the link to
`editor/invites.local.txt` with no way to point it elsewhere, so a scratch run needs a patch to stay out of the real file (I set the
path in memory; an `OSOS_EDITOR_INVITES` variable would make tests safe); the invite link never expires and can be used from any
device (add an optional `--days`, and show the author "opened from 2 browsers").

## 4. Before the first invite: the author's checklist

1. **Decide Appendix D and `latex/sections/tweets.tex`** (design step A1): remove, paraphrase, or keep and say why. Until then no
   reviewer link, because the link opens the appendix.
2. **Decide what a reviewer may open**: the chapters only, or the whole folder (then read `research/method-evidence.md`, the process
   log and the proposal once with a reviewer's eyes).
3. **Have J1, J2 and J4 built and the live editor restarted** (it also needs the restart to read the checks and the requests folder).
   J3 if the answer to 2 is "chapters only".
4. **Decide known or unknown** for this reviewer (design A3). If unknown: take "master's thesis from 2023" out of the letter and
   know that the pages still say it.
5. **Where it runs**: the written choice of home or rented machine, no addresses kept for `/edit/` in the web server, a daily
   encrypted backup that includes the review folder (design section 4). Fill these brackets in the letter truthfully.
6. **Make the link**: `tools/invite.py bundle --start "WLF paper/wlf-paper-5-propaganda-analysis.md" --question "..."` with
   `OSOS_CHIPIN_INVITES` set to the live invites file (the default is the preview's scratch file). Copy her made-up name from
   `tools/invite.py list` into the letter, and your own made-up name in the paper too.
7. **Rehearse on the live editor with a second bundle of your own**, in a private window and on your phone: land, comment, suggest,
   Raise, Ask the data, answer it as the author, come back and read the answer. Then `tools/invite.py revoke` that test user.
8. **Data sentence**: confirm the three lines in the letter (totals only; no posts, accounts or groups of accounts; Post IDs not
   offered now). Decide how many days you promise (the product says 14).
9. **Read both drafts and make them yours.** They are AI drafts. Send the letter yourself; nothing is sent by the system.
10. **Start with one reviewer** you can talk to outside the platform, and ask her what confused her before inviting a second.
