# Plan: chip in (invited experts reply on the record), 2026-12-11

By claude-fable-5-2 (AI), product lead. Not reviewed by a person. A plan: nothing here is built.

The author asked: how do I share this with another person so they can give ideas, criticism and corrections, see what was explored and rejected, and not drown in it?

## 0. Position, and where I push back

Agreed with the coordinator: no forum, no new service; one or two known people first; reply on the record itself; the author approves before anything shows; the raw AI conversations stay private; entry by field, not by the map.

Changed, with reasons:
1. **Do not open `/say` to anyone. Accept replies only from a personal invite link.** The reply box checks the invite (the editor's links: `editor/auth.py`, `editor/pseudonym.py`). This is narrower than A-018 and fits the safety rule; the public box stays "opens soon".
2. **The invite already knows the field, so there is no "what do you know about?" screen.** The author picks the field when he makes the link; the link lands on that field's page. A quiet "other fields" link covers the rest. One step fewer.
3. **Three reply kinds, not five.** "Something is wrong", "Something is missing", "I agree". A newcomer should not have to sort idea from problem from criticism; the author sorts when he approves.
4. **Field entry does not work today.** 63 of 90 records (decisions, ideas, questions, issues, explorations) carry no topic; digital democracy and its neighbours reach about 10, psychology of learning about 6. Tagging comes first, and the psychologist's page will be honestly short.
5. **A blank "any feedback?" gets nothing.** Each invite carries one question from the author ("Where would this fail?") pointing at the record he is least sure of. That is the first thing the guest sees.
6. **Criticism of the plan itself:** for two experts, a 30-minute call is faster than any page. The loop is worth building only because it keeps the criticism as a credited, versioned record, which is what OSOS claims to do. If the test in section 5 fails twice, hold the call and enter the points by hand.
7. Papers stay in the editor's review. Not part of the first ten minutes.

## 1. The first ten minutes

Same path for both; the content differs. Phone first.

**Minute 0, the link** (sent by the author in his own messenger, with one sentence). It opens the field page, signed in, no form:
- "You are here as **Quiet Heron**. Your real name is not stored." (random pseudonym, as in the editor)
- Title: "Digital democracy in OSOS" / "How people learn and decide, in OSOS".
- The author's question in his words, as the one filled button: "Start here: where would this fail?"
- Three short lists under plain headings: **Decided** · **Still open** · **Tried and dropped**. Three rows each, then "All 7".

**What was decided, explored, rejected: at most 3 taps.** Link (0) → a row, or "All 7" then a row (1–2) → the record. A dropped row already reads "Level tabs: tried and dropped, because <the reason in the explorations log>", so most of the answer is on the first screen.

**The record page**, top to bottom: the plain title; one sentence; "Why" (the claims and the author's quoted words from the decisions log); "Other options looked at" (each with its reason for or against); replies already approved; the reply box.

**Replying** (the box sits on every record; nothing takes focus on load):
1. Pick one: **Something is wrong** · **Something is missing** · **I agree**.
2. "Wrong" shows two fields: "What is wrong?" and "What should it say instead?" (optional). Filling the second makes it a correction. "Missing": one field. "I agree": one tap, a reason is optional.
3. Send. Then: "Sent. The author reads it first; it shows here under Quiet Heron when he approves it. · Undo".

The two walks below are illustrations; the records and wording come from the log when built.

**The digital-democracy and tech expert** (minutes 1–10): reads the author's question on "People post under random names, with no identity check"; opens it; sees that identity checks were looked at and why they were set aside; writes "Wrong: random names with no cost per account invite coordinated voting. Instead: one invite, one voice, as you already do for guests". Looks at Tried and dropped, opens one, agrees.

**The psychologist**: question on "Videos come in two versions, plain and detailed"; opens Tried and dropped, finds level tabs; writes "Missing: you never test what a reader remembers afterwards, only what they tap". One reply, one new problem.

**What happens next.**
- The author sees every reply in one place: the dashboard's Messages list, each with the record's title above it.
- He chooses: **Approve** (shows under the record) · **Approve and answer** · **Make it a record** (a new problem or idea, raised by Quiet Heron, linked to the record) · **Discard** (private, with a reason he keeps).
- Every approved criticism gets an answer in one of four words: Adopt, Partly adopt, Set aside, Reject, with the reason. A correction that is adopted changes the record; its history says "corrected by Quiet Heron".
- The guest's link, opened again, starts with "Since your last visit: the author answered 2 of your 3 replies". No address is stored, so the author tells them by the same messenger.
- Credit: the guest's page lists what they did, corrections first. A correction counts more than a report (`site/contribute.md`). No points and no ranking while there are two people.

## 2. Anti-clutter rules

1. **Field first.** A guest never lands on the map, the 1,500-line decisions log, or a list of everything.
2. **At most 10 rows on any screen**, then "All N". Three lists of three on the field page.
3. **Plain titles**, at most 70 characters, no ids, no file names (UX gate item 3). The id stays in the address.
4. **Hidden by default:** technical records, superseded versions, status history, claim ids, commits, costs, discarded and waiting replies, agents' logs, the raw conversations. One closed "Full history" at the foot of a record.
5. **Rejected things are one sentence:** "<what>: tried and dropped, because <reason>". No reason on file: the row is not shown and the gap goes on the builder's list.
6. **Replies under a record:** the three newest that are answered, then "All N". "I agree" is a count, not a row.
7. **A list with nothing in it is not drawn.** No tabs to click through (rejected before); the three lists are headings on one page.
8. **One filled button per screen:** on the field page the author's question, on a record "Send".
9. **The Explorer is offered once**, as a link at the foot ("See how these connect"), never as the way in.

## 3. The data

- **Waiting replies** stay where messages wait now: the private queue outside Git. Never published.
- **Approved replies** are rows in `site/messages/records/<record id>.yml` in Git (the pattern of `site/messages/problems/`): reply id, record id and the record's version it answers, kind (wrong, missing, agree), text, proposed wording, pseudonym, date, the author's answer and outcome word. Changes are new commits; nothing is edited silently.
- **No new record kinds and no new link types.** An approved reply is not a node in the graph, so the map does not grow by one node per comment. When the author makes one a record it becomes an ordinary problem, idea or issue with `raised_by: <pseudonym>` and existing links: `contradicts` (an objection), `supports` (agreement with a reason worth keeping), `addresses` (an idea for a problem), `relates-to`, `answers` (the author's decision on it), `supersedes` (a corrected decision replaces the old one).
- **Moderation:** the author approves each reply. Agents may sort and draft an answer; they never approve. Discarded text is deleted from the queue after 30 days.
- **Pseudonyms:** random, made with the invite, one per person across records and editor; the link from name to person is only in the local invites file, never in Git. A real name appears only if the guest asks, in writing, at any later time.
- **Limits:** the existing ones (2,000 characters, five a minute); a revoked invite cannot send.
- **How the author answers:** in Messages, one text box and the four outcome words; phone-sized; his answer is committed with the reply.

## 4. Build items, safest first

Every item passes the UX gate (`docs/UX-PASS-2026-12-11.md`, section 4): phone shots first, the 5-second test, no codes, no sideways scroll, the path walked to a confirmation with Undo. Items 1–4 change nothing a visitor can write to.

| # | Item | Done when |
|---|---|---|
| 1 | **Tag and title the records** (data only): every general record has at least one topic, a plain title, and each dropped exploration or rejected option a "because" sentence taken from the log, not invented | the build fails on a general record with no topic or no plain title; a count of rows hidden for a missing reason is printed; nothing visible changes |
| 2 | **Field page** (read-only, generated from topics and their narrower topics; no field named in code) | two fields built on the preview; three lists, at most 10 rows a screen; any record in at most 3 taps from the page; gate passes at 375 px, light and dark |
| 3 | **Record page for a guest**: title, sentence, why, options looked at, closed "Full history" | the 1,500-line log is never the landing; no ids in visible text; two real records read aloud make sense to someone outside |
| 4 | **Reply box on the preview only**, writing to the scratch queue; three kinds; confirmation and Undo | a reply without a valid invite is refused; nothing takes focus on load; the live site is unchanged |
| 5 | **Replies in the dashboard**: record title above each, the four actions, answer box, approve writes the Git row | walked on a phone from "1 reply waiting" to "Answered · Undo"; a discarded reply appears nowhere public |
| 6 | **Invite with a field, a question and a pseudonym** (extends the editor's People panel); "since your last visit" line; first-opened time | one link opens the field page signed in on a second device; Revoke stops sending at once |
| 7 | **Rehearsal**: an agent that has not seen this plan plays each persona on the preview, timed | each leaves one reply that the reviewer judges useful, within 10 minutes; failures are fixed before item 8 |
| 8 | **Live for invited links** (needs question 1), then the first real invite (needs question 2) | section 5 |

Later, not now: guests replying to each other, votes, notifications by email, the public box, replies on paragraphs of a paper outside the editor.

## 5. How we know it works

One invited expert, alone, on their own phone or laptop, with only the link and one sentence from the author, leaves **one criticism the author calls useful** within **10 minutes** of opening the link. Measured from the invite's first opening to the reply's time. The invite keeps only a last-seen time today; item 6 adds first-opened, stored locally with the invite, nothing else. Also noted, not required: did they open something under Tried and dropped; did they come back after the answer.

Fails if: they ask the author how to do it, they reply by messenger instead, or the reply is only "looks good". Two failures: stop building, hold a call, record the points by hand, and rethink.

## 6. Questions for the author (one each)

1. **May people holding a personal invite link send replies on the live site, with nothing shown until you approve it?** (A-018, narrowed: invited links only; the box for everyone stays closed.)
2. **Who are the first one or two people, and which field for each?** (Names go only in the local invites file.)
3. **May an approved reply and your answer be public on the site and in Git under the guest's random name, said in one sentence on the reply box?** (Otherwise they show only to invited people, which needs more building.)

Drafted by me for him to correct, not a question: the one "where would this fail?" record per field.
