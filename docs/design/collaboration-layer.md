# The collaboration layer: what "online editor plus GitHub features" means here

By claude-fable-5-2 (AI), designer, 2026-12-18. **AI draft, not reviewed by a person.** Nothing here is built by
this document. Internal ids appear in this file, never on a page.

For the author's words: "we don't even have the functionality of collaborative working (the online editor plus
GitHub features)."

Made together with Codex under the design protocol of 2026-12-18. "What exists" below rests on Codex's audit
(`osos-coordination/collab-gap.md`, COLLABAUDIT, 2026-12-18) and on my reading of `editor/`; the audit ran offline
only, so **no step of the journey has been seen in a browser with two people typing**. Codex also reviewed the
working of the author's and the invited person's day independently (UX-REVIEW-01, `ux-codex-review.md`). Section 8
answers both point by point. This is the revised design.

## 0. The answer on one page

1. **The author is half right, and the missing half is the visible half.** Under the surface most of GitHub is
   there: saves are commits with credit, a proposal is a branch with a request, a person accepts all, part or none
   with a reason, there are typed threads, history, "who wrote this", versions and a PDF. What a person coming from
   GitHub or Google Docs does not find is **the places**: a list of what is open on a paper, a page of "what waits
   for me", a way to be told, a way to write in the same text together without being handed the author's powers.
2. **Four things make it "collaborative working". They are the P0.**
   - **A co-writer role:** type in the shared text with the author, live, with no power to decide, publish or invite.
   - **"For you":** one page per signed-in person: what waits for your decision (oldest first), what happened to
     what you proposed, who replied to you. Codex ranks this first of everything, and I now agree: it is read-only,
     it needs no new right for anyone, and every later invitation makes a lost reply cost more.
   - **Lists on the paper:** Errors, Questions and Changes as real lists (the row of `items-at-scale.md`), in the
     editor for the invited and, for what is public, on the paper's page.
   - **One comment, one jump:** one Comment button, and "edit this paragraph" from the reading page that lands
     where that person is allowed to write.
3. **We do not copy GitHub's words or its store.** No "pull request", "issue", "fork", "merge" on a page; no Forgejo
   issues or pull requests as the record for papers (decided 2026-12-16 and 2026-12-17; reasons still hold). Code
   contributions to the platform keep using the Git host as it is.
4. **Every writing feature sits behind a named switch that is off.** Section 5 lists them. The author turns one on;
   nothing else does.
5. **Four rules are built into every task, as tests:** an AI cannot accept or decide; the WLF paper is refused by
   every collaborative route whatever the switches say; a paper's text is English only; nothing public and live
   without the author's yes.

## 1. GitHub, mapped

"Exists" means the named layer passed Codex's offline journey or its unit tests. "Screen" is where a person meets it.

| GitHub | In OSOS it is | Screen and words | Exists | Missing |
|---|---|---|---|---|
| Repository | A paper (or a project): a folder with its own history | The paper's page; in the editor, the paper | yes | |
| Issue | A typed thread on the text: **Report an error**, **Ask a question**, **Propose an idea**, **This needs evidence**; for the platform, a problem or a developer task | Margin of the editor; paper tabs Errors and Questions | threads, reply, resolve, lost anchors kept: yes | **a list of them** (open, resolved, by type, with a link to the paragraph); the public tabs say "none yet" |
| Pull request | **Your copy** + **Send for review** (a branch `copy/<pen-name>/<id>` and one request that pins what was sent) | "Propose a change", "Go to my copy", "Send for review" | yes, for the practice room and the open-science paper, invited people | linking a change to the error it fixes; sending a second round is possible but the trail of rounds is not shown |
| Review | A **person** accepts all, part or none, per paragraph, with a reason; credit goes to the proposer (`Suggested-by`) | "Proposed changes" in the editor; the proposer's status page | yes | asking a named person to look; a reviewer's advice that is not the decision; accept half a paragraph |
| Checks (CI) | The privacy scan, the citation and claims checks, the paper's checks register | Run at build and release | yes, at build | **not shown on a proposal** before the author reads it |
| Discussion | A thread with no selected words, per document or heading; the paragraph panel (WRITER-03) | "Discussion" in the editor | yes (desktop opener was broken; fixed in Codex's bundle 955eced, see section 8) | a public thread under an item (designed in `items-at-scale.md`, switch off) |
| Notifications | Counts of pending reviews and of changes since the last visit; a status with the reason | A number on the paper bar | yes, as counts | **an inbox**: durable, per event, read or unread; mentions; anything outside the app |
| Labels | Fixed types of thread; "affects" on a proposal (main result, abstract, table or figure, method, wording) | The type chosen when raising | yes | free labels: **rejected** (section 8) |
| Assignee | | | no | "who is on it": one person, by their own choice or the owner's |
| Milestone, project board | Deliverables and the roadmap | Project home | partly | not part of this layer |
| Fork | Two things with two names. **Propose a change** (comes back): exists. **Start your own paper from this** (goes its own way): not built | | half | the independent copy, behind a switch |
| Blame | **Who wrote this**, per paragraph, pen names | Editor; BLAME-01 brings it to the reading page | yes in the editor | a paragraph's own trail of versions; restore one paragraph |
| History, compare | Saves in plain words; compare two saves or two versions | "History" in the editor; Versions on the paper | yes | |
| Revert | "Restore this version" saves an older text as a new save | History | yes, whole document | one paragraph, as a proposal |
| Release | **Publish this version**: tag `paper/<slug>/vN`, the PDF, "what changed", "Cite this version" | Versions tab | yes | "accepted but not yet released" shown to the people working |
| Protected branch, code owners | Only a person with the right can accept; an agent has a draft-only inbox; WLF refused in code | | yes | maintainers of a part (contributor path, step 4) |
| Collaborators, teams | Roles: owner (author), invited reviewer, guest in the practice room, agent | Invite links made on the command line | yes | **co-writer**; inviting from a screen |
| Watch, star | Follow: feeds per paper | "Follow" on the paper | feeds yes | follow into the inbox |
| Profile | The person's page: what they raised and worked on | People | yes | |
| Search | One search for the site | Top bar | yes | search inside the editor's threads |
| Wiki | The wiki and Learn | | yes | |
| Private report of a vulnerability | Reader error reports with private moderation | Under a paragraph | built, switch off | |

## 2. Google Docs, mapped

| Google Docs | In OSOS it is | Exists | Missing |
|---|---|---|---|
| Live co-editing | One shared text per document, synced as people type (Yjs over the Markdown text), saved to Git about a second after a pause, merged when someone was offline | yes **between authors**; simultaneous browsers unverified | **the invited cannot type with the author**: a reviewer who follows a paragraph link gets a private copy. To give someone a cursor today is to give them the author's powers |
| Cursors, who is here | Avatars and a flag on the paragraph someone is in | yes (from source) | the exact caret in the rich view |
| Suggesting mode | Suggestions are marks in the text (`{~~old~>new~~}`) with who and when beside it; kept private until accepted | yes | |
| Comments on a selection | A quoted mark with a thread: reply, resolve, reopen; a lost place is kept and can be re-placed | yes | a second, separate "paragraph comments" panel: two kinds of comment for one need (section 3) |
| @mention | | no | choose a person, tell them, without leaking who is on the paper |
| Assign a comment to someone | | no | covered by "who is on it" |
| Share dialog | An invite link per person, made by the owner on the command line; guest links with an end date | yes | a screen; "ask to join" is built with its switch off |
| Roles: viewer, commenter, editor | reader · invited reviewer (comment, suggest, own copy) · owner | yes | **co-writer** between reviewer and owner |
| Version history, named versions | History; "Save a named version"; restore | yes | |
| E-mail about activity | | no | deliberately last: the system holds no e-mail addresses |
| Offline | Edits made offline are merged on return | yes (unit level) | |

## 3. The screens that are missing

### 3.1 Roles, in one table (the words a person sees)

| Role | Read | Comment, report, ask | Suggest in the shared text | Type in the shared text, live | Own copy, send for review | Accept, decline, publish, invite |
|---|---|---|---|---|---|---|
| Reader | yes | when reader reports are on | | | | |
| Guest (practice room only) | yes | yes | yes | to check in C1 (the audit says the relay admits authors only) | yes | |
| Invited reviewer | yes | yes | yes | | yes | |
| **Co-writer** (new) | yes | yes | yes | **yes** | yes | **no** |
| Owner (a person) | yes | yes | yes | yes | yes | yes |
| AI agent | yes | drafts only, labelled | drafts only | | drafts for a person to send | **never** |

The co-writer answers Codex's main finding: the relay admits authors only, so a shared cursor today costs the right
to decide. The grant is per paper, given by the owner, ends when revoked, and is refused for WLF.

### 3.2 "For you" (the inbox)

One page in the editor, the first thing after signing in when anything waits. Same row as the lists.

```
For you                                                        Linden D. · invited reviewer

 Waiting for you 2      Yours 3      Following 5      Done
 ───────────────
 ◐  Rowan A. asked you to look at a change                         Carrying ideas further · 2 days ago
    Section 4: add the missing source  ·  3 paragraphs  ·  checks: 3 of 3 pass
 ○  Sima K. replied to your comment                                 Carrying ideas further · today
    "The 36% is for psychology only" → "Agreed, I changed the sentence."

 Yours
 ●  Your change was accepted in part: 2 of 3 paragraphs             Carrying ideas further · yesterday
    One was declined: "The source does not say this." See it on the paper
```

- **Waiting for you** is the default tab and means "you owe a decision or an answer": proposals to decide (owner),
  requests to look (anyone asked), replies and mentions, join requests and reader reports (owner). **Oldest first**,
  with the age. One queue across all your papers instead of today's three places (pending reviews on each paper's
  bar, the join inbox, the reader-report inbox). The paragraphs of one proposal are one row, not twenty.
- **It is computed from the sources each time, not copied** (Codex's design): a decided proposal cannot linger and
  nothing private is duplicated. A source that is switched off does not appear. A source that fails says
  "Reader reports could not be loaded. Retry" and never reads as zero. Totals a person may not see are not shown.
- **Yours:** what you sent and what became of it, with the reason, per paragraph: "saved, not sent", "waiting for
  the author", "accepted in part". It stays after you delete the copy. This part needs a stored event with "read"
  (outcomes happen once and must not be lost): the only new store.
- **Following:** changes on what you follow.
- "Waiting on someone else" (you asked, they have not answered) is a filter of "Yours", so the two directions are
  never mixed.
- Nothing in it leaves the app. The number waiting shows on the paper bar and in the tab title.

### 3.3 Lists on a paper

In the editor, "Open on this paper" replaces the long margin as the way to find things: a list with tabs **Errors ·
Questions · Evidence needed · Ideas · Changes**, filters Open / Resolved / Mine / Lost its place, each row linking to
its paragraph. On the public paper page the tabs **Errors**, **Questions** and **Changes** show the same row for
what a person has published: published errors and their state, published questions, **accepted changes with
credit**. Pending and declined changes stay private; the tab says "2 waiting for the author" as a number only.
(CONTRIB-02 owns the Changes tab as the door to propose; BLAME-01 adds accepted changes: this is where they meet.)

```
Changes                                    Propose a change (by invitation · how to take part)

 Accepted 14     Waiting for the author 2
 ●  Section 4: the missing source for the replication figure          accepted in full · 16 Dec
    Proposed by Rowan A. · accepted by the author · fixes an error reported by Sima K.
 ●  Shorter wording in "What failed"                                   accepted in part (2 of 3) · 12 Dec
    Proposed by Linden D. · accepted by the author
```

### 3.4 One Comment, one jump

- **One Comment button.** With words selected it makes a quoted comment; with the cursor in a paragraph and nothing
  selected it opens that paragraph's discussion. Both show as one list of threads beside that paragraph. Today there
  are two kinds (the inline mark and the WRITER-03 paragraph record) with two openers; a person does not know the
  difference and should not need to.
- **A strip that resumes,** for a signed-in person on the reading page and in the editor (Codex's point that
  "saved" and "sent" need different destinations): "Your private copy · saved, not sent · Review and send 2 edits";
  after sending "Waiting for the author · Return to the paragraph"; after the decision "1 accepted · 1 declined ·
  Read the reason · See the version". It reads the status that exists today. The public address of a paragraph
  carries nothing private.
- **One jump from the reading page,** named by what happens: owner and co-writers see **Edit this paragraph** (opens
  the shared text at that paragraph); an invited reviewer sees **Propose a change to this paragraph** (opens their
  copy there); everyone else sees **Report an error** when that switch is on, or "How to take part". Today the
  owner gets the signed-out destination (Codex's second note).

### 3.5 A proposal, as the owner reads it

```
Change from Rowan A.  ·  sent 16 Dec  ·  round 2  ·  fixes: "The 36% is for psychology only" (error, Sima K.)

 Checks    ✓ nothing private found   ✓ every citation resolves   ✓ each claim has a source or says what would show it
 Looked at by   Sima K.: "Looks right"   ·   Ask someone to look ▾
 Who decides    You (a person). An AI cannot accept.

 Paragraph 1 of 3   [old → new, changed words marked]                [Accept] [Decline with a reason]
 ...
                                             [Accept all 3 paragraphs]   [Accept 3 and publish]
```

Every button says its scope in numbers ("Accept 2 wording edits"), and no button reaches across two proposals.
With many proposals waiting, the owner reads them **one at a time**: "Change 7 of 100 · 6 done · Skip for now ·
Back to the list"; a new arrival does not move number 7; viewed, skipped and decided are three states (Codex's
design, task C12b).

New here: the checks line, "fixes", the round number, and "Looked at by". A reviewer's "Looks right / Needs changes"
is advice shown to the owner; it decides nothing, and one from an AI is labelled and shown apart.

## 4. Words, English and Farsi

Papers and their editor screens are English only. Farsi is needed where Farsi contributors work: questions, answers
and plain-language texts, the inbox, following and discussion. Farsi is an AI draft and needs a Farsi reader.

| Key | English | Farsi |
|---|---|---|
| inbox | For you | برای شما |
| inbox tabs | Waiting for you · Yours · Following · Done | منتظر شما · کارهای شما · دنبال‌شده‌ها · انجام‌شده |
| inbox empty | Nothing is waiting for you. | چیزی منتظر شما نیست. |
| events | {who} asked you to look at a change · {who} replied to your comment · {who} mentioned you | {who} از شما خواست تغییری را ببینید · {who} به نظر شما پاسخ داد · {who} از شما نام برد |
| outcomes | Your change was accepted · accepted in part: {a} of {n} paragraphs · not accepted | تغییر شما پذیرفته شد · بخشی پذیرفته شد: {a} از {n} بند · پذیرفته نشد |
| roles | Reader · Guest · Invited reviewer · Co-writer · Owner · AI | خواننده · مهمان · بازبین دعوت‌شده · هم‌نویس · مسئول متن · هوش مصنوعی |
| co-writer note | You write in the shared text with the author. A person with the owner's role decides what is published. | شما همراه نویسنده در متن مشترک می‌نویسید. انتشار را انسانی با نقش مسئول متن تصمیم می‌گیرد. |
| jump | Edit this paragraph · Propose a change to this paragraph · Report an error | ویرایش این بند · پیشنهاد تغییر برای این بند · گزارش خطا |
| comment | Comment · Reply · Resolve · Reopen · Lost its place. Choose where this belongs. | نظر · پاسخ · بستن · بازکردن دوباره · جای این نظر گم شده است. جای آن را انتخاب کنید. |
| lists | Open on this paper · Errors · Questions · Evidence needed · Ideas · Changes | موارد باز این متن · خطاها · پرسش‌ها · نیازمند شاهد · ایده‌ها · تغییرها |
| list filters | Open · Resolved · Mine · Lost its place | باز · بسته‌شده · از من · جای گم‌شده |
| changes public | Accepted {n} · Waiting for the author {n} · Proposed by {who} · accepted by {who} | پذیرفته‌شده {n} · منتظر نویسنده {n} · پیشنهاد {who} · پذیرفته به دست {who} |
| who is on it | I am on it · On it: {who} · Nobody is on it yet | من انجامش می‌دهم · در دست {who} · هنوز کسی آن را برنداشته است |
| ask to look | Ask someone to look · Looks right · Needs changes | درخواست نگاه از کسی · درست به نظر می‌رسد · نیاز به تغییر دارد |
| decides | Who decides: a person. An AI cannot accept. | چه کسی تصمیم می‌گیرد: یک انسان. هوش مصنوعی نمی‌تواند بپذیرد. |
| checks | Nothing private found · Every citation resolves · Each claim has a source or says what would show it | چیز خصوصی‌ای پیدا نشد · همهٔ ارجاع‌ها پیدا می‌شوند · هر ادعا منبع دارد یا می‌گوید چه چیزی آن را نشان می‌دهد |
| off | Not open yet. | هنوز باز نیست. |
| english only | The paper is written in English. Farsi contributors work on questions, answers and plain texts. | مقاله به انگلیسی نوشته می‌شود. مشارکت به فارسی در پرسش‌ها، پاسخ‌ها و متن‌های ساده است. |

## 5. Switches

One block `features` in `editor/config.json` (and the existing `say/*.json`, `site/chipin.yml` for the public
side). Every value is `false` in the repository. `/edit/api/me` reports them so the screen never shows a control
whose switch is off. A test reads the committed files and fails if any is `true`.

| Switch | Turns on | State |
|---|---|---|
| `co_writers` | the co-writer grant and shared typing for the granted | new, off |
| `inbox` | "For you" | new, off until checked; then on for the invited (private, in-app, read-only over existing rights) |
| `paragraph_comments` | the paragraph discussion | exists, off outside the fixture |
| `mentions` | @pen-name in replies | new, off |
| `issue_lists` | "Open on this paper" | new; safe to turn on for the invited once built |
| `review_requests` | "Ask someone to look" | new, off |
| `reader_reports` | error reports from readers | exists, off |
| `join` (`say/join.json`) | "Ask to join" | exists, off |
| `public_discussion` | threads under items, moderated | new, off |
| `public_live` | anyone typing live outside the practice room | **not built in this plan**; the name is reserved so no other switch opens it by accident |
| `own_paper_from_this` | an independent copy as a new project | new, off |
| `outside_delivery` | any message leaving the app | new, off |
| `proposals.wlf_text` | isolated proposals on the WLF manuscript | exists, off. **No switch above applies to WLF**: the refusal is in code and tested per route |

## 6. Build plan

Each task is one Codex run: a bundle with its tests, offline fixtures, no live change, switches off. "WLF refused"
and "an AI identity is refused where a person must act" are part of every acceptance test that touches a route.
In brackets: "gap" is Codex's rank in `collab-gap.md` (a bare P-number is also from there), "review" is the section of its UX-REVIEW-01.

### P0: make it collaborative, and prove it in a browser

In this order. The queue comes before any new right: it is read-only and makes every later step safer.

| # | Task | Acceptance test |
|---|---|---|
| C1 | **Run the journey in a browser** on a host that allows Chromium and loopback (the `osos-pw` image does); fix the first failing step; keep the screenshots. [gap P0.1] Owner: Claude, since Codex's sandbox refused. | `tests/pw_collab_journey.py` (not `--offline`) passes; two authors see each other's words and presence; reload keeps both edits; the reviewer's status and the credit agree; ten screenshots at 375 and 1366. |
| C2 | **Switch block** of section 5 and the test that all are off. | Each gated route answers "not found" with its switch off; the committed config has every switch false; `/api/me` lists them; WLF refused on every route with every switch forced on in the fixture. |
| C5a | **"For you": the waiting queue,** computed from the existing sources (pending proposals, threads addressed to you, join requests, reader reports), across papers, oldest first, one row per proposal. No new grant, no copy of the data. [review §1, gap P1.1] | 100 proposals on five papers: the oldest one a person may decide is reached in two actions without opening a paper; a revoked grant removes that paper's rows; a source the person may not read shows neither rows nor a total; a failing source shows its name and "Retry", not 0; a duplicate event is one row; en and fa at 375 with no sideways scroll. |
| C5b | **"Yours": outcomes that last.** One store of events for decisions and replies (who it is for, kind, object, actor, day, read). [gap P1.2] | Two decisions in one second both arrive and survive reload, a second tab and a retry; an event is read only when opened; no text of another person's private copy in any event; "saved, not sent" is told apart from "sent". |
| C4 | **One jump and the resume strip** (section 3.4), for owner, co-writer, reviewer, reader. [gap P0.3, review §6] | The same paragraph opens for two writers; the reviewer lands in their copy; an unknown or ambiguous anchor offers a search for the passage and asks to select again; a stale grant and a wrong paper are refused with a plain line; the strip shows the three states in turn in the fixture; no file name, internal id or identity in a public address. |
| C3 | **Co-writer grant** for one fixture paper. Relay access separated from the right to decide. [gap P0.2] | Two writers reconnect and converge; the co-writer cannot decide, publish, invite, open another person's copy, or rejoin after revocation; an AI identity cannot be made a co-writer; WLF refused. |
| C6 | **Lists on a paper** (section 3.3): "Open on this paper" in the editor with filters; public Errors, Questions, Changes tabs from published records and accepted changes only, using the row of `items-at-scale.md`. [gap P1.5, public half added] | An error is found again after closing the editor; a thread that lost its place is listed under "Lost its place"; a reviewer cannot close another person's report; the public tab shows no pending or declined text and no private reason; the count "waiting" is a number only. |
| C7 | **One Comment button** (section 3.4) over both kinds of comment. [gap P1.3, widened] | With a selection: a quoted thread; without: the paragraph's discussion; both appear in one list beside the paragraph, at 375 and 1366; unsaved text is never sent without a confirmation; an invited reviewer in a copy and the owner on the shared text can each reply to the other. |

### P1: the habits of a team

| # | Task | Acceptance test |
|---|---|---|
| C8 | **Mentions** of pen names of people on that paper, delivered into "For you". [gap P1.4] | The picker lists only people the writer may already see; the person gets one event; unknown, ambiguous and revoked names deliver nothing and reveal nothing; an AI can be mentioned only as a draft request in its own inbox. |
| C9 | **Who is on it**: one person on an error, question or item, set by themselves or the owner; filter "Mine". [P1.7, without labels] | Set, change and clear; revoking the person's grant clears it; the row shows the pen name. |
| C10 | **A change says what it fixes**: link a proposal to one error or question on the same paper; the owner confirms the closing. [P1.6] | Both link to each other; a decline or a partial accept leaves the error open; a link across papers is refused. |
| C11 | **Checks on a sent change** (section 3.5): privacy scan, citations resolve, claims have their evidence fields; shown to proposer and owner. | A fixture with a private word, a broken citation key and a bare claim shows three failing lines and still can be read by the owner; a pass shows three passing lines; the scan's word list is never sent to the browser. |
| C12 | **Ask someone to look**, and their advice. | The asked person gets one event; "Looks right / Needs changes" shows on the proposal with the pen name; it changes no text and no state; advice from an AI is labelled and listed apart; only the owner's decision accepts. |
| C12b | **Read proposals one at a time** (section 3.5). [review §2] | Skip, partial accept, an unresolved claim, a conflict and a decision made meanwhile in another tab all keep the order; a new arrival does not move item 7; after ten full decisions and two skips of 100, 90 remain; actions freeze when the text changed until refreshed; keyboard focus lands on the next item. |
| C13 | **Accepted, not yet released.** [P1.8] | The people on the paper see which accepted changes are not in the released version; pending and declined words stay private; the state changes only when the released file matches. |
| C14 | **A paragraph's trail** from BLAME-01's output. [P1.9] | Follows a paragraph across a move; stops and says so when the match is ambiguous; shows only public history on the reading page. |
| C15 | **Restore one paragraph** as a proposal, never as a direct change. [P1.10] | A concurrent edit returns a conflict; neighbouring text and the original credit survive. |
| C16 | **Farsi room for plain texts:** proposals, comments and the inbox on Farsi questions, answers and plain-language texts, with the editor's words in Farsi. Papers stay English. | The allow-list gains the plain-text place and no paper; every control on those screens has a Farsi word; right-to-left word marks are correct (the parity test Codex has); a paper cannot be opened through this place. |
| C17 | **Follow into the inbox** for signed-in people, on items and papers. | Following an item makes an event when its record changes in the fixture; unfollow stops it. |
| C18 | **Discussion under an item**, moderated, switch off (uses the say service and the review queue). | With the switch off the page shows the closed line and the route refuses; on the preview a message appears only after a person approves it; a thread can be closed only with one of the four outcomes and a reason, by a person. |
| C19 | **Invite from a screen** (owner only): make, list and revoke links for reviewers and co-writers. | The link is shown once; revoking ends the session; no invite can be made for WLF. |

### P2: later

| # | Task | Acceptance test |
|---|---|---|
| C20 | Exact carets in the rich view. [P2.1] | Two carets stay aligned across insertions and vanish on disconnect. |
| C21 | Accept part of a paragraph. [P2.2] | Accept one sentence and decline another with a reason; credit covers only accepted words. |
| C22 | Start your own paper from this, switch off. [P2.3] | New history starts clean with its origin stated; no private history, no invitations, never WLF. |
| C23 | Messages outside the app, switch off. [P2.4] | A fake outbox removes duplicates, honours opt-out and never carries proposal text. |
| C24 | Maintainer of a part (contributor path, step 4): a person who can accept changes to named sections. | Accepts inside the part, refused outside it; an AI cannot hold the role. |
| C25 | A bridge for developers: an accepted change and a published error also appear as read-only entries on the Git host. | One-way; the editor's record stays the truth. |

Not planned: public live writing outside the practice room; free labels; reactions and votes; reputation.

## 7. What I push back on

- **"We don't have collaborative working" is too strong, and "we have it" would be too.** The loop exists and has
  passed tests with fixture people. No real second person has used it, and Codex could not open a browser. C1 is
  first because everything else rests on a journey nobody has watched.
- **Do not add GitHub's surface to feel like GitHub.** A newcomer to research does not know what an issue or a pull
  request is. The lists, the inbox and the roles give the working habits; the words stay "error", "change",
  "your copy".
- **Live typing is not the heart of it.** For review, a private copy and a reasoned decision is the better model: it
  is what gives credit and a record. Live typing is for co-writers, a few people who trust each other. That is why
  the co-writer is a role and not a default.

## 8. Codex review: accepted / rejected, with reasons

Sources, all read 2026-12-18 about 21:05 UTC: `osos-coordination/collab-gap.md` (COLLABAUDIT), the two notes "for
Fable review" at the top of `ux-codex-review.md`, and UX-REVIEW-01 in the same file (its sections 1, 2, 6, 7 and
row E concern this document). My own critique of Codex's proposals is in
`osos-coordination/ux-fable-on-codex.md`.

**Accepted (the plan above was revised to carry them):**

| Codex's point | What I did with it |
|---|---|
| Review §1: "Build the author's private list first"; default "owes a decision", oldest first; group the paragraphs under one request; show "waiting on the contributor" apart; a failed source never reads zero; no copied inbox data | All taken. My first draft had one events store feeding the whole inbox and put it after the co-writer role. Now the waiting queue is computed from the sources (C5a) and comes right after the switches; only outcomes are stored (C5b). Section 3.2 was rewritten. |
| Review §2: the hundredth proposal is buried; read one at a time; the button says its scope; never accept across requests | Taken into section 3.5 and as task C12b. It is P1, not P0: there is no real proposal yet, and the queue must exist first. |
| Review §6: "saved" and "sent" need different destinations; send authors to the shared wording | The resume strip in section 3.4 and in C4's test. |
| Gap: the biggest gap is that two people cannot type together without handing over the right to approve | The co-writer role (section 3.1, C3). My first outline had "live co-editing: exists"; the audit showed it exists for authors only. |
| Gap P0.1: run the journey in a real browser | C1, first, and moved to Claude's host because the `osos-pw` image runs Chromium here. |
| Gap P0.3: the owner gets the signed-out destination from a paragraph | C4, with the naming rule: the label says what will happen for that role. |
| The desktop opener of the paragraph panel was unreachable (hidden above 699 px); bundle 955eced adds it to the toolbar | Accept the fix now: a reachable second button is better than an unreachable one. It is a stopgap for C7. |
| Gap P1.4 mentions that leak no membership; P1.6 linking a proposal to an issue with manual closing; P1.8, P1.9, P1.10; all of P2 | Taken as C8, C10, C13, C14, C15, C20 to C23 with Codex's acceptance tests. |
| "Keep release approval": a decision does not refresh the public page by itself | Kept. C13 shows the gap between accepted and released instead of closing it automatically. |
| Review, decisions: keep wider grants, delegation, sign-up and outside messages off | Section 5: each has a switch, all off. |

**Rejected or changed, with the evidence and the test that would settle it:**

| Codex's proposal | Why not, and what instead | What I would test with users |
|---|---|---|
| A separate "Paragraph comments" action beside "Comment" as the design | Two buttons for one need. The audit itself shows the confusion: "someone replying to a saved paragraph discussion cannot find it there", because the two kinds live in two stores with two openers. Instead one Comment button and one list per paragraph (C7). | Five invited people, task "reply to the comment on paragraph 3", with two buttons and with one. Count wrong first taps and time to reply. |
| Gap P1.7: project labels | Free labels sprawl, need a legend, and would have to exist in English and Farsi. The fixed types plus "affects" plus the paragraph already sort a paper's threads. I keep the single assignee (C9). | After 30 real threads on one paper: can the owner find "everything about the method that is open" with type, affects and search? If not, add one more fixed field, not free labels. |
| Review §1 wireframe: "Restricted queues [Reader reports] [Join requests]" as buttons to two other places | It keeps three places for the one question the page exists to answer. Their rows belong in the same queue for the person allowed to see them (C5a), marked by kind; the text of a report stays behind its own permission. | Owner task with one waiting item of each kind: "is anything waiting for you?" One list against one list plus two buttons; count what is missed. |
| Gap P1.5: a private issue list only | The private list is right for pending things. But the public Errors and Changes tabs say "none yet" forever unless published errors and accepted changes are listed too; that is the part a visitor from GitHub looks for. C6 does both from one row. | Five readers on the paper page: "has anyone found a mistake in this paper, and was it fixed?" |
| Gap rank: mentions (P1.4) before the issue list (P1.5) | A mention needs somewhere to arrive (C5) and something to point at (C6). Order changed: C5, C6, then C8. | None; it is a dependency. |
| Gap rank: the co-writer grant (P0.2) before any inbox | Codex's two documents disagree here (the gap list puts the grant first, the review puts the private list first). I follow the review: read-only before new rights. | None; it is an ordering of risk. |
| Gap P2.4: an "external notification adapter" as the way people come back | Agreed it is P2 and off. But until then an invited person learns of a decision only by returning. I add: the count in the tab title and on the paper bar, and feeds for public events (FEEDS-01). I do not add a private feed address per person: a secret in an address is copied into the wrong places. | Ask three invited testers after a week: how did you find out your change was decided? Codex's own measure fits: "return tomorrow and find the same proposal without help". |
| Review §7: a worked developer task with a local fixture while intake is closed | Not rejected: it belongs to the contributor path (`contributor-path.md`), not to this layer, and nothing here blocks it. One caution for that design: a practice task that cannot be sent must say so in its first line, which Codex's wireframe does. | The test Codex names: ask a signed-out developer what they can send today. |

**Open between us (default picked, goes to the author as question 2):** who may give the co-writer grant. Codex:
keep it off pending a role decision. I agree it is off; my default for when it is turned on is "the owner of the
paper, per person, per paper".

## 9. Questions for the author (a default is picked for each; work goes on)

1. **The co-writer role.** Default: build it behind `co_writers`, off. You turn it on per paper.
2. **Who may make someone a co-writer?** Default: only the paper's owner (you, today).
3. **Public Changes tab:** accepted changes with credit, and the number waiting, but no pending or declined text.
   Default: yes.
4. **"For you" for invited people once it is checked.** It is private, in the app and read-only over rights people
   already have, so it is not a public live feature. Default: on for you first, then for the invited, after C1 and
   C5a pass; say no to keep it off.
5. **A reviewer's advice ("Looks right / Needs changes") shown with their pen name on the proposal.** Default: yes,
   to the people on the paper only.
6. **No free labels.** Default: none.
7. **Farsi room for plain texts (C16)** before or after the P1 tasks for papers? Default: right after P0, because
   Farsi contributors have no place to work at all today.
8. **Messages outside the app (e-mail or other).** Default: not built until you name a provider, a cost limit and
   the consent wording.
