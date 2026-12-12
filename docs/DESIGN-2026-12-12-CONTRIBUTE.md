# Contributing: how others work on an idea, raise problems, offer solutions, and see what happens next

By claude-fable-5-2 (AI), design lead for contributing, 2026-12-12. Not reviewed by a person. The author asked: how can others
work on my idea and propose ideas, find problems and submit solution ideas; think about the UX. Two additions came through the
coordinator the same day: every idea has a person and a proper proposal (I-015 as the example), and the idea goes to the OSOS
platform, decided by its steward for now and by the community later.

Companions: `docs/UX-DESIGN.md` (UX n), `docs/SYSTEM-DESIGN.md` (SD n), `docs/BUILD-SPEC-2026-12-12.md` (T1 to T12),
`docs/DESIGN-2026-12-12-CONNECTIONS.md` (record page, People, landing, tree), `docs/DESIGN-2026-12-12-PROJECTS.md` (Projects
view, project card, the WLF study). Where this file and UX 6 or T6 to T8 differ, this file is newer; section 12 says what it replaces.

Research topics added to the knowledge tree: `site/projects/osos/research/contribution-flows.yml` (21 claims) and
`steward-to-community-governance.yml` (5 claims). Records added: decisions D-035 to D-040 and idea I-051, all "proposed".

## 0. The answer on one page

1. **Six plain acts on any record**, through the one moderated door that exists: Comment, Challenge, Build on this, Suggest an
   edit, Raise a problem, Offer a solution. No account. (D-035)
2. **Two gates, kept apart.** *Review* checks the rules (safety, spam, abuse) and never whether the reviewer agrees. *The answer*
   comes from whoever keeps the record: merged, linked, answered or declined, always with a reason. The owner of an idea cannot
   remove a challenge to it; he can only answer it.
3. **The sender always sees where it stands:** Sent, Seen, Published, then the answer. A decline has a reason from a short list.
   Today a declined message is deleted without a word.
4. **What is not yet answered is drawn dashed** with the word "Proposed" and the pen name. The rule is by relation, not by
   person: the author's own addition to someone else's record is dashed too.
5. **A problem page gathers solutions; each solution gathers reasons for, against and "it depends", with sources.** No votes, no
   score, no ranking by count. "I have this problem too" shows as words and orders nothing. (D-036)
6. **Suggest an edit** is a text box that shows what was removed and added before sending; the owner answers; the suggester is
   named on the record and in Git. It shares its store with the later version history (F-053). (D-037)
7. **Every idea has a person and a path.** A proposal is a structured record (goal, method, deliverables with a check, cost in
   money and time, funding state, risks and safety, plain and expert, Git source). Anyone may draft one from anyone's idea; the
   idea's person keeps the credit for the idea. Six steps on every idea card. (D-039)
8. **Who decides is data.** Today: the OSOS steward, after a ten-day last call, with written reasons. The move to community
   control is itself a proposal on the platform (I-051). (D-040)
9. **Underneath:** the `say/` queue stays the only door. Forgejo issues are the steward's back office, one issue per contribution
   that needs an answer, created after review. Readers never need the Git host. (section 9)
10. **Live writing stays off** until a 14-line go or no-go list is true, then opens in four steps. Eleven lines are not true today and two are not checked. (D-038, section 10)

### Where I disagree with the request or with the current design

| # | What | Why, and what I did instead |
|---|---|---|
| P1 | "Others work on my idea" is treated as a screen problem. | There are zero contributors. The risk in the first year is silence, not spam. The design must work for the second person: one promise ("a person reads this within three days") and a visible answer matter more than any map of arguments. Before open writing, invite the two named experts through the invite path that exists (`tools/chipin.py`); it is ticket W15, and it needs none of the conditions of section 10 that open writing needs. |
| P2 | Showing support. | Any count here can be manufactured: no accounts, no stored address, by choice. Pol.is's own documentation says an anonymous participant can vote without limit from a private window. So no votes, no thresholds, and the one-tap "I agree" on a record (UX 6, `MOODS` in `Add.tsx`) goes: it is a vote with a friendlier name. Agreement is given as a reason. |
| P3 | Kialo-style maps and Polis-style statements on problem pages. | Both were read again today. A deep for-and-against tree needs someone to restructure every talk, and studies cited by Wikipedia say it leaves no room for a middle position. Opinion groups need tens of voters. I took one level of reasons with a third kind, "it depends". Pol.is stays idea I-012 for when a problem has about thirty voices. |
| P4 | "Forgejo issues underneath" read as the place where readers write. | An issue tracker needs an account and speaks its own language (issue, pull request, branch). The mother and the two experts will not use it. Forgejo is the back office: the steward answers there, a tool copies the answer to the record. One direction only; no two-way sync, which is where such designs break. |
| P5 | "Dashed until accepted." | If dashed meant "by a stranger", the platform would show two classes of people, against "arguments and data matter, not names". Dashed means "attached to a record whose keeper has not answered yet", whoever wrote it. And accepting a link is not agreeing with the idea: merit is judged on the path (section 7), not at the door. |
| P6 | UX 6: the road `Idea → Talk → Proposal → Last call → Decided → Built`, and a five-choice Add sheet. | "Talk" is not a stage: it happens at every stage, and an idea with no talk may still get a proposal. The road becomes the six steps of section 7. The Add sheet would grow to nine choices with the new acts; it now shows at most four, chosen by where the reader stands. |
| P7 | I-015 as the worked example. | Used, as asked. Three cautions. (a) Its proposal is an AI draft from one sentence, never read by a person, with three cost lines "not estimated"; the page must say so above the numbers. (b) The author's profile leaves I-015 out of "Put first" on purpose (`site/people/maintainer.yml`); nothing here changes that. (c) "Who funds it" can endanger a funder or a recipient for this subject; a funder may appear as a pen name or as "a private person". |
| P8 | Credit on a profile, and anonymity. | They pull against each other. One pen name on everything builds a body of text that can identify a person by style and timing (Q-017). The form offers "Use a new name for this one"; credit on a profile is then a choice, not a default trap. |
| P9 | "Following a record." | No e-mail and no notification service: an address is an identity, and a service is one more thing to break into. Following is a list kept in the browser; My page shows what changed since the last visit. A feed file per record can come later. |
| P10 | Turning writing on for the live site. | Not yet. The threat model is unsigned, the backup is on the same disk, the site is served from a home connection, and the web server's log has not been examined. Section 10 is the list. For a person inside Iran an open text box is not safe today and the form must say so in Farsi before she types. |
| P11 | "Later, community control." | Right direction; it cannot be reached by counting pen names, which one person can multiply. It needs accounts or another proof that two contributors are two people. Until then the honest state is one steward who binds himself: last call, written reasons, nothing decided in private. A steward deciding on his own ideas is a conflict of interest; the last call is the only check until others join, and the card says so. |
| P12 | "Cost: money and time, with the time valued." | The rate is a placeholder (I-045). A valued time beside AI-drafted hours looks like a budget and is not one. The figure carries the words "estimate, placeholder rate" until a person has checked the hours. |

## 1. What is wrong today (preview, 2026-12-12; code read in `say/server.py`, `tools/open_queue.py`, `explorer/src/Add.tsx`)

1. A reader can do three things: comment, add an idea, ask for a feature. She cannot challenge with a source as its own act,
   change a word, raise a problem on a record, or answer a problem. `/en/problems/` has its own older form with other kinds
   (`metoo`, `view`, `buildon`, `newproblem`) and no pen name.
2. After sending, the item shows as waiting. Then: approved, it appears; declined, `open_queue.py decline` deletes it and
   `GET /say?mine=` returns only what still waits. The sender cannot tell a decline from a lost message.
3. `#/me` does not exist (`Me.tsx` is not written; T7).
4. An approved idea from a reader looks like any other card. Nothing says it is not yet looked at by the record's keeper.
5. "Challenged: Nothing on record yet" on every idea (`t5-rec-i012-375-light.png`).
6. "Propose a change" (UX 5) is a comment box.
7. The idea card says "By Jolly Ocelot" with a link, which is right. In `site/decisions.md` and on the proposal pages the same
   person is "the author" in prose with no link; a proposal names no person at all; where the idea came from (the instructions
   log, the 2023 repository) is a sentence in "Status history".
8. A proposal is three Markdown pages. Its deliverables, cost and state are prose and are typed again in `graph.yml`
   (`cost:` as a string) and in `site/problems/*.yml`. The idea's track reads `Proposed · Under way · Decided · Built` and does
   not know the proposal exists.
9. Nothing says who decides. T8 says "the maintainer, until governance is written; the card says so"; no data holds it.
10. Writing is closed on the live site, and what must be true to open it is spread over SD 10, T11 and the threat model.

## 2. Research (every page fetched on 2026-12-12; read as quoted extracts from a fetch tool, not as raw pages)

Claims with what each page did not say are in the two topic files. Could not be read: the Stack Overflow and Stack Exchange
help centres refuse automated readers, so those claims rest on the company's 2011 blog post and the help pages of its Teams
product; the public Kialo help page returned 404, so the Kialo Edu help centre and Wikipedia were read.

| System | What it does (as read) | Source, checked 2026-12-12 | Taken or not |
|---|---|---|---|
| Decidim, amendments | A participant edits the proposal's text as an amendment; the proposal's author accepts or rejects; the proposal then shows it was amended; a rejected amendment can become its writer's own proposal; visible to all or only to its authors, by setting | https://docs.decidim.org/en/develop/admin/components/proposals/special_configurations/amendments.html | Taken: owner answers an edit; a declined edit can live on as the sender's idea |
| Decidim, proposals | An answered proposal can no longer be edited; a threshold of votes counts as accepted; author's editing limited in minutes | https://docs.decidim.org/en/develop/admin/components/proposals.html | Taken: a decided proposal is frozen. Not taken: the threshold |
| Pol.is | Statements under 140 characters; agree, disagree, pass; clusters; used with 40 to 40,000 people | https://compdemocracy.org/Polis/ | Not now: needs tens of voters |
| Pol.is, consensus | Multiplies the groups' agreement, so one opposed group lowers the score sharply | https://compdemocracy.org/group-informed-consensus/ | Kept for I-012; the idea "all groups, not the biggest" is why nothing is ranked by count |
| Pol.is, moderation | Default is strict: nothing is shown until a moderator accepts; reject spam, duplicates and statements with two ideas | https://compdemocracy.org/Moderation/ | Taken: review first; "one idea per message" in the reviewer's guide |
| Pol.is, identity | Without login a cookie; a private window lets one person vote without limit | https://compdemocracy.org/Identity/ | The reason for D-036 |
| Kialo | Pro and con claims under a thesis, each under 500 characters; impact votes 0 to 4, **off by default**; votes can be hidden | https://support.kialo-edu.com/en/hc/about-voting/ , https://en.wikipedia.org/wiki/Kialo | Taken: reasons for and against, short. Not taken: the tree, the votes |
| Kialo, suggested claims | A suggester's claim is seen only by its writer and the admins until accepted; the admin accepts or comments to fix it together; the suggester is notified | https://support.kialo-edu.com/hc/suggesting-claims | Taken: "Returned, please change X" as a state |
| Loomio | Four proposal templates; a response with a reason, changeable while open; a written outcome after closing; anonymous polls keep no link between voter and vote | https://www.loomio.com/docs/en/user_manual/polls/proposals , https://www.loomio.com/docs/en/user_manual/polls/anonymous_voting | Taken: reason with every position; outcome statement. Consent is the candidate for step 2 of I-051 |
| vTaiwan | Four stages (proposal, opinion, reflection, legislation); reports 80% of 28+ cases led to government action; no general binding rule stated | https://info.vtaiwan.tw/ | Taken: the stage is always visible; the answer is owed but not automatic |
| GitHub, suggested changes | A reviewer edits lines in a suggestion block; someone with write access applies one or a batch as one commit; each suggester is a co-author | https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/incorporating-feedback-in-your-pull-request | Taken: credit in the commit; batch several edits into one change |
| Wikipedia, talk pages | For improving the page; signed, dated, indented replies; new topics at the bottom; open to people not logged in | https://en.wikipedia.org/wiki/Help:Talk_pages | Taken: talk is about the record. Not taken: deep indentation (one level of reply) |
| Wikipedia, pending changes | Newcomers' edits are held; logged-out readers see the last accepted version; "at most a few hours"; not for pre-emptive use, never in content disputes | https://en.wikipedia.org/wiki/Wikipedia:Pending_changes | Taken: review is not a content judgment. Our use is pre-emptive on every page, which their policy advises against; with one reviewer and people at risk I keep it, and say so |
| Wikipedia, temporary accounts | A generated name instead of a public address; the address is kept 90 days for some staff | https://en.wikipedia.org/wiki/Wikipedia:Temporary_accounts | Taken: generated names. Not taken: keeping the address |
| Stack Exchange, suggested edits | 2011: anonymous users may suggest edits; reviewers with 2,000 reputation approve or reject; +2 reputation per approved edit, capped | https://stackoverflow.blog/2011/02/05/suggested-edits-and-edit-review/ | Taken: editing without an account, reviewed. Not taken: points |
| Stack Exchange, review | Approve, improve, reject and edit, reject, skip; a rejection needs a reason from a fixed list of six | https://stackoverflowteams.com/help/review-suggested-edits | Taken: the fixed list of reasons; "accept with changes" |
| Forgejo | An issue can be a YAML form with labels; several templates per repository | https://forgejo.org/docs/latest/user/issue-pull-request-templates/ | Used in section 9 |
| Python PEP 13, PEP 8016 | Council of five, elected by the core team; "use these powers as little as possible"; at most two per employer; the text changes by a two-thirds vote; goals: boring, simple, flexible | https://peps.python.org/pep-0013/ , https://peps.python.org/pep-8016/ | Section 8 |
| Rust RFC 3392 | Leadership Council replaces the core team; one delegate per team; consent ("do you object?"); must ask the project first; no private policy decisions; quarterly report | https://raw.githubusercontent.com/rust-lang/rfcs/master/text/3392-leadership-council.md | Section 8 |
| Apache Way | Community over code; earned authority; individuals, not organisations; open communications; consensus, a vote when it fails | https://www.apache.org/theapacheway/ | Section 8; merit by count not taken |

Limits of all this: makers' manuals and project rules say what a system does, not how well. None describes a site with one
reviewer and no contributors, and none is built for people who face a state adversary.

## 3. Working on someone else's idea

### 3.1 The model: an act, two gates, a trail

```
reader ──act──▶ QUEUE (private) ──review: rules only──▶ PUBLIC, dashed "Proposed" ──answer by the keeper──▶ solid, or kept with a reason
          Sent        Seen              Published                         Merged · Linked · Answered · Declined
                        └─ Returned ("please take out X") · Not published (reason) · Taken back (by the sender)
```

| Act | The reader is asked | After review it shows | The keeper's answer |
|---|---|---|---|
| **Comment** | Your comment (2,000) | A line in the record's talk, newest last, one level of reply | None needed |
| **Challenge** | What is wrong or missing? · What backs this? (a link, a number, where you saw it; may be left empty) | Under "Challenged" on the card, marked "with a source" or "no source given" | Changed the record (link to the change) · Not changed, because … |
| **Build on this** | Your idea in one sentence · its area · why (optional) | A dashed card under "What came of it", and on your page | Linked (it does build on this) · Not linked, because … (it stays on your page, standing alone) |
| **Suggest an edit** | The text itself, to change · one line of why | A dashed block "Suggested edit" with removed and added words | Merged · Merged with changes · Not merged, because … |
| **Raise a problem** | The problem in one sentence · who is affected (optional) · about which record (pre-filled, may be emptied) | A problem record; on the record under "Problems raised" | Linked · Not linked, because … |
| **Offer a solution** (on a problem) | Your solution in one sentence · how it would work (optional) | A dashed card under "Solutions" | Linked · Not linked, because … |
| **Give a reason** (on a solution, idea or proposal) | For · Against · It depends, with the reason, and a source if you have one | In the matching column | None; a reason is answered by another reason |

Rules that hold for all of them:

- **Review is not agreement.** The reviewer's list has six reasons not to publish (section 6.4); "I think this is wrong" is not
  on it. A challenge to the author's idea, reviewed by the author, is published.
- **The keeper** of a record is its person (`by`) when that person can answer (holds the key of that pen name, or is the
  author), else the steward. If the keeper has not answered in 14 days the steward may. Today the steward, the reviewer and the
  keeper of nearly every record are one person; the data keeps the three apart so the screens do not change when they are not.
- **A keeper cannot remove.** He answers. An answered challenge stays on the record with its answer, folded after the newest three.
- **"Linked" is about fit, not merit.** "Does this idea really build on that one? Does this solution address this problem?" A
  keeper who dislikes a fitting idea links it and writes a reason against it.
- **The same rules for the author.** When he builds on a reader's idea, his card is dashed on her record until she, or after 14
  days the steward role, answers. He does this through Git as now (SD 6); the state is the same field.

### 3.2 Where it starts: the "Your turn" bar and a short sheet

The bar is fixed at the foot at 375 (above the door bar) and is a panel on the right at 1366 (UX 5, T6). It shows **two acts
chosen by the kind of record, and "More"**. Which two is data (`turn:` per kind in `site/map/views.yml`), not code.

| On a … | Bar | More opens |
|---|---|---|
| Idea, feature, decision, principle | Comment · Build on this · More | Challenge · Suggest an edit · Raise a problem · Draft a proposal (ideas only) · Follow |
| Problem, question | I have this too · Offer a solution · More | Comment · Suggest an edit · Follow |
| Solution, proposal | Give a reason · Comment · More | Suggest an edit · Raise a problem · Follow |
| Topic (knowledge tree), finding or step of a study | Comment · This is wrong (= Challenge) · More | Suggest an edit · Propose a topic here (Connections 5.2) · Follow |
| Person, area, place | + Add an idea here · More | Raise a problem · Follow |

```
375, an idea                                   1366, an idea (right panel, 280 wide)
┌───────────────────────────────────┐          ┌─ Your turn ───────────────────┐
│ …record…                          │          │ [ Comment ]  [ Build on this ]│
│                                   │          │ Challenge it                  │
├───────────────────────────────────┤          │ Suggest an edit               │
│ [ Comment ] [ Build on this ] [⋯] │ 48 px    │ Raise a problem               │
├───────────────────────────────────┤          │ Draft a proposal              │
│ People Platform  +  Projects Know │ doors    │ ─────────────────────────────│
└───────────────────────────────────┘          │ ☆ Follow · a person reads     │
                                               │ everything before it shows    │
"⋯" opens a sheet from the foot:               └───────────────────────────────┘
┌───────────────────────────────────┐
│ What do you want to do?        ✕  │
│ ! Challenge it                    │   one line under each:
│   Say what is wrong, with a source│   plain words, no "issue", no "PR"
│ ✎ Suggest an edit                 │
│   Change the words; the owner     │
│   decides                         │
│ ? Raise a problem                 │
│ ▤ Draft a proposal                │
│ ☆ Follow this                     │
└───────────────────────────────────┘
```

The header's "+ Add" with nothing in view asks one question, "What do you want to add?", with four choices: An idea · A problem ·
A feature for OSOS · A comment on something (then a search). This replaces the five-choice table of UX 6.

### 3.3 Challenge: a reason, and what backs it

```
375
┌───────────────────────────────────┐
│ ‹ Back      Challenge             │
│ On: A discussion under every      │
│     problem, idea and question    │
│                                   │
│ What is wrong or missing?         │
│ ┌───────────────────────────────┐ │
│ │                               │ │   2,000 characters
│ └───────────────────────────────┘ │
│ What backs this?  (you may skip)  │
│ ┌───────────────────────────────┐ │   a link, a number, a paper,
│ │ https://…                     │ │   "I ran a forum for 5 years"
│ └───────────────────────────────┘ │
│ Already said on this record:      │   up to 3 earlier challenges,
│ · "Needs many people to work" ▸   │   so she adds, not repeats
│                                   │   (PLAN-DISCUSSIONS test: names one
│ You write as Quiet Heron 4821 ▾   │    objection made before her own)
│ A person reads this before it     │
│ shows. Usually within 3 days.     │
│ [ Send ]                          │
└───────────────────────────────────┘
```

On the record, a challenge sits under "Challenged" on the card: `! Quiet Heron 4821 · 14 Dec · with a source · Open`, then the
keeper's answer indented under it. The card line "Challenged: Nothing on record yet" becomes true or goes. A record with an open
challenge shows a small "Contested" word beside its stage, so the supervisor's "this is wrong" changes what every later reader sees.
A challenge with no source is published all the same, marked "no source given"; the reviewer does not judge evidence.

### 3.4 Suggest an edit (D-037; shares its store with version history, F-053)

```
375, step 1: change the words                 step 2: check before sending
┌───────────────────────────────────┐         ┌───────────────────────────────────┐
│ ‹ Back    Suggest an edit         │         │ ‹ Change it again                 │
│ Which part?  (Title)(Sentence)    │         │ You suggest:                      │
│              (The reason given)   │         │ ┌───────────────────────────────┐ │
│ ┌───────────────────────────────┐ │         │ │ Each one gets its own         │ │
│ │ Each one gets its own         │ │         │ │ discussion where people       │ │
│ │ discussion where people state │ │         │ │ ⟦Removed: state positions⟧    │ │
│ │ positions and find common     │ │         │ │ ⟦Added: give reasons⟧ and     │ │
│ │ ground.▌                      │ │         │ │ find common ground.           │ │
│ └───────────────────────────────┘ │         │ └───────────────────────────────┘ │
│ Why? (one line)                   │         │ Why: "positions" sounds like      │
│ ┌───────────────────────────────┐ │         │ taking sides                      │
│ └───────────────────────────────┘ │         │ Jolly Ocelot decides. If accepted │
│ [ See what changed ]              │         │ your name stays on the record and │
└───────────────────────────────────┘         │ in its history, for good.         │
                                              │ [ Send ]                          │
                                              └───────────────────────────────────┘
1366: the two steps side by side; the difference updates as she types.
```

- **The difference** is by word. Removed words are struck through and added words underlined, each run inside a labelled
  mark (`<del>`, `<ins>` with a visually hidden "Removed:", "Added:"), with a third signal besides colour, so it reads in dark
  mode, for colour-blind readers and by screen reader. In Farsi the runs follow the text's own direction; a Latin word inside
  Farsi text is one run and is never split.
- **Parts** come from data: which fields of a kind can be edited (`editable:` in `views.yml`; title, sentence and one paragraph
  field per kind at first). Long papers stay in the editor. The parts of a study page (Projects 4.10, "Propose a correction",
  ticket P11) use the same form with the block's id as the part: one form, two entry points.
- **What is stored:** `{part, field, base (the Git commit the text was read at), old, new, why}`. The old text is stored so the
  suggestion still reads when the record has moved on; then it is marked "written for an older version" and the keeper sees all three.
- **The keeper's answer:** Merged (the text changes; the card's "Changed" line gets "Edited after a suggestion by Quiet Heron
  4821"; the commit carries `Suggested-by: Quiet Heron 4821`) · Merged with changes · Not merged, because … A declined edit
  stays under the record, folded, with its reason; the sender is offered "Keep it as my own idea" (Decidim's promotion).
- **Version history (F-053), later:** every merged edit is already a pair of texts with a date, a name and a reason. The reader's
  history view is that list, newest first, with the same difference component; the author's own Git commits to the same field are
  added by a tool that reads `git log -p` for the file. So F-053 is "show the list", not a new system. Build this form first.

### 3.5 Build on this

Unchanged from T6 in the form (one sentence, area, why). Changed after sending: the card is dashed under "What came of it" on the
parent until the keeper answers "Linked"; on the contributor's own page it is solid from the start, because there it is simply
hers. The link word on the line is "Came from", as on the thread screen (UX 3).

## 4. Finding problems and offering solutions (D-036)

### 4.1 Raising a problem

Three ways in, one form: "Raise a problem" in More on any record or project page (the record is pre-filled as "About"); "+ Add,
A problem" with nothing pre-filled (freestanding); and the existing `/en/problems/` page, whose own form (`project: problems` in
`say/server.py`) retires into this one.

The form asks for the problem in one sentence (140) and, optionally, who is affected and what backs it. Before sending it shows
up to five problems with similar words: "Is it one of these? Say 'I have this too' there." A problem is a record of kind
`problem`, by its pen name, with an `about` link when it was raised on a record. A problem with the platform itself ("the page
does not load in Tor") uses the same form; the reviewer files it as a technical record (the P- records that stay off the public
map), and the sender's trail says "Passed on as a fault report".

### 4.2 The problem page

One record page, `#/r/<id>`, with the usual card and rows. What differs is the body: **Solutions**.

```
375                                          1366
┌───────────────────────────────────┐        ┌───────────────────────────────┬──────────────────┐
│ ! Problem · Participation         │        │ ! Problem                      │ Your turn        │
│ I cannot tell what is true about  │        │ I cannot tell what is true …   │ [I have this too]│
│ Iran online                       │        │ By … · About: the WLF study    │ [Offer a         │
│ By a reader of the first case     │        │ Several people say they have   │   solution]      │
│ About: the WLF study ▸            │        │ this too.                      │ Comment          │
│ Several people say they have this │        ├───────────────────────────────┤ Suggest an edit  │
│ too. ⓘ                            │        │ SOLUTIONS (3)                  │ ☆ Follow         │
│ ○ Raised ● Solutions ○ Proposal   │        │ ┌──────────┐┌──────────┐┌╌╌╌╌╌╌╌╌┐ │
│ ○ Decided ○ Solved                │        │ │Label the ││A revised ││┆Teach   ┆│
├───────────────────────────────────┤        │ │tweets by ││method    ││┆readers ┆│
│ SOLUTIONS (3)                     │        │ │hand      ││          ││┆to check┆│
│ ┌───────────────────────────────┐ │        │ │Proposal ▸││Proposal ▸││┆Proposed┆│
│ │ Label the tweets by hand      │ │        │ │For 2     ││For 1     ││┆For 0   ┆│
│ │ By Jolly Ocelot · Proposal ▸  │ │        │ │Against 1 ││Depends 1 ││┆Against0┆│
│ │ For: "Without labels no model │ │        │ └──────────┘└──────────┘└╌╌╌╌╌╌╌╌┘ │
│ │ can be tested" ▸ source       │ │        │ the open card shows the three      │
│ │ Against: "350 tweets took 3   │ │        │ columns For | Against | It depends │
│ │ weeks last time" ▸ source     │ │        │ with every reason and its source   │
│ │ 2 for · 1 against · 0 depends │ │        └────────────────────────────────────┘
│ │ [ Give a reason ]             │ │
│ └───────────────────────────────┘ │
│ ┌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┐ │   dashed: published, the keeper has
│ ┆ Teach readers to check a      ┆ │   not answered yet
│ ┆ source themselves             ┆ │
│ ┆ Proposed by Quiet Heron 4821  ┆ │
│ ┆ No reasons yet. Give the first┆ │
│ └╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┘ │
│ COMMENTS (2) …                    │
└───────────────────────────────────┘
```

- **A solution** is an idea with an `answers` link to the problem. It has its own page and its own path (section 7): a solution
  that someone turns into a proposal shows "Proposal ▸" on its card. The existing problem `truth-about-iran-online` and its two
  proposals fit this without change of content.
- **Reasons** are one level deep: For, Against, It depends. Each is at most 500 characters with an optional source, by a pen
  name. A reply to a reason is another reason on the other side, or a comment. No tree.
- **The line "2 for · 1 against · 0 depends" counts reasons, not people,** and is never used to order anything. The same person
  may give two reasons; a reason that repeats another is returned by the reviewer ("already said: …").
- **Order of solutions:** first those with a proposal, then those with at least one reason whose source a person has checked
  (`checked_by_person` on the reason; the keeper or steward sets it), then by date, oldest first. Never by count.
- **"I have this too"** carries no words. It is shown as a phrase from data (`voices:` in `views.yml`): none: nothing; 1 to 2:
  "Someone else says they have this too"; 3 to 9: "Several people …"; 10 or more: "Many people …". The ⓘ opens one sentence:
  "This is not a count of people. Nobody here has an account, so one person could say it twice." It orders nothing and decides
  nothing. One per pen name per problem, and the service's limits apply.
- **The raiser's voice.** The person who raised the problem may mark one solution "This would help me". It shows as a line on
  that solution, "The person who raised this says it would help". It is one voice with standing, not a vote; it does not reorder.
- **The problem's own path** is five marks: Raised · Solutions · Proposal · Decided · Solved, computed from what is linked
  (a solution exists; a proposal answers it; a decision; a checked deliverable that names the problem).

### 4.3 What I did not take, and when to look again

| Not taken | Why | Look again when |
|---|---|---|
| Up and down votes, sorted answers (Stack Exchange) | Counts can be made by one browser; ranking by likes rewards early and loud | Accounts exist and a problem has 30 or more distinct contributors |
| A threshold of supporters (Decidim, Join) | Same; and a threshold invites a campaign, the study's own subject | A place adopts a governance rule that defines who counts |
| Opinion groups (Pol.is) | Needs tens of voters; shows where a group stands, not what to do | A problem page passes about 30 voices: offer "open a Pol.is round" (I-012) |
| A pro and con tree (Kialo) | Costly to keep; overwhelming to read (Wikum's readers, PLAN-DISCUSSIONS); no middle position | A single solution passes about 20 reasons: group them by theme, still one level |
| Reputation points and badges | Makes taking part a race; identifies the most active pen name | Not planned (D-029 agrees) |

## 5. What happens next, made visible

### 5.1 The trail

Every sent item has one line of marks on My page and, once public, on the item itself.

```
Sent ●━━ Seen ●━━ Published ●━━ Answered ○            a challenge, published, waiting for the keeper
Sent ●━━ Seen ●━━ Returned ◐   "Please take out the name of the town. Change it and send again."   [ Change it ]
Sent ●━━ Seen ●━━ Not published ✕   Reason: it names a person.   What you can do: write it without the name.
Sent ●━━ Seen ●━━ Published ●━━ Merged ●   16 Dec, by Jolly Ocelot: "Clearer. Thank you."   ▸ see the change
```

| State | Set by | Who sees it | Stored |
|---|---|---|---|
| Sent | The service, at once | The sender | Queue (private) |
| Seen | The reviewer opening it (`open_queue.py list` or the dashboard marks it) | The sender | Queue |
| Returned | The reviewer, with one sentence | The sender; the draft comes back into the form | Outcomes file (private, 90 days) |
| Not published | The reviewer, with one of six reasons | The sender | Outcomes file (private, 90 days); the words are deleted |
| Taken back | The sender, while it waits (exists: `undo`) | The sender | Nothing kept |
| Published | The reviewer | Everyone; dashed where an answer is owed | `site/map/contributions.yml` (public, Git) |
| Merged · Linked · Answered · Not merged · Not linked | The keeper, with a reason | Everyone | `contributions.yml`: `answer: {state, by, date, reason}` |

The form promises a time: "A person reads this before it shows, usually within 3 days." The number is data (`review_days` in
`site/chipin.yml`). When the reviewer is away, the same file carries `paused_until`, and the form says "Writing is paused until
20 December" and keeps the draft. A promise that cannot be kept is worse than a closed door.

### 5.2 The distinct style

- **Dashed outline + the word "Proposed" + "by <pen name>"** on any card, block or link line that waits for its keeper's answer.
  The word carries the meaning; the dash is the second signal (Connections 2.4 uses the same convention). In dark mode the dash
  keeps a contrast of at least 3:1 against the page.
- **Solid** once answered Linked or Merged. **Solid and greyed, folded,** with "Not linked: <reason>" or "Not merged: <reason>"
  when declined. Nothing public is deleted by an answer.
- **On link lines** (thread screen, the small picture of Connections): a dashed line for a proposed link, the usual line once linked.
- The stage word "Proposed" of an idea (its place on the path) is a different thing and keeps its chip. To avoid one word with
  two meanings the waiting state reads **"Proposed link"**, **"Suggested edit"**, **"Open challenge"** on the element itself.

### 5.3 How an accepted contribution appears in the graph

| Contribution | Record | Links | Seen where |
|---|---|---|---|
| Comment | none (a row under `comments:`) | parent | The record's talk; step `comment` in the discussion trail (PLAN-DISCUSSIONS 6) |
| Challenge | none (a row with `challenge: true`, `source`) | parent | "Challenged" on the card; a turning point on the trail; "Contested" while open |
| Idea built on another | `idea`, by the pen name | `led-to` from the parent | Parent: What came of it. Area tile and thread on the profile of **both** people. The contributor's page |
| Merged edit | none; the record's text changes | `edited-by` person (new link word "Edited by" / "Edited") | "Changed" line; history; the contributor's page under "Edits merged" |
| Problem | `problem` | `about` the record | The record: "Problems raised"; Problems view; the contributor's page |
| Solution | `idea` | `answers` the problem | The problem's Solutions; the contributor's page |
| Reason | none (a row under `reasons:` with `side`) | parent | The solution's columns |
| Proposal | `proposal` (section 7) | `answers` idea and problem; `drafted-by` | The idea's path; Platform, Proposals rung; Projects |

### 5.4 Credit, and My page

`#/me` (T7, extended) is the contributor's home. A contributor's public profile `#/people/<pen slug>` is the same layout as any
profile (UX 3) with one more section, **Contributions**, in words and not ranked: "2 comments · 1 challenge, answered · 1 edit
merged · 1 idea · 1 solution". No points, no badges, no order among people (D-029).

```
375  #/me
┌───────────────────────────────────┐
│ You are Quiet Heron 4821 here     │
│ This name lives in this browser.  │
│ [ Copy my key ] [ I have a key ]  │
│ ▸ What is public about me         │   one sentence each: the name, the words,
├───────────────────────────────────┤   the day; not the address, not the hour
│ WAITING FOR A PERSON (1)          │
│ Challenge on "A discussion …"     │
│ Sent ● Seen ● Published ○         │
│ [ Take back ]                     │
├───────────────────────────────────┤
│ ANSWERED (2)                      │
│ ✎ Edit on "Living knowledge"      │
│ Merged 16 Dec · "Clearer." ▸      │
│ ! Returned: please take out …     │
│ [ Change it ]                     │
├───────────────────────────────────┤
│ ON YOUR RECORDS (1)               │   she is the keeper here
│ ┆ Bold Finch 0312 built on your   ┆
│ ┆ idea ▸  [ Link it ] [ Not this ]┆
├───────────────────────────────────┤
│ FOLLOWING (3)                     │
│ ● Moshkelat: 1 new solution       │   changed since your last visit
│ ○ Living knowledge                │
└───────────────────────────────────┘
```

- **Following** is a list in the browser. My page compares each followed record's `changed` date and its count of contributions
  in the graph file with what it saw last time. No account, no e-mail, nothing on the server. It is lost with the browser's
  storage, and the page says so; the key does not carry it.
- **The keeper's answer from a pen name** ("Link it", "Not this, because …") is sent through the same door as kind `answer`,
  signed by the pen that owns the record, and is reviewed like anything else.
- **"I have a key"** pastes a key from another device: same name, same page. (The key is the pen; the service stores only its hash.)

## 6. Identity and safety

### 6.1 Who you are here

| Level | What it is | Can | Is public |
|---|---|---|---|
| 0 Reader | Nothing | Read everything | Nothing |
| 1 Pen name | A random key made in the browser; the name is computed from it (`pen_name` in `say/server.py`) | All six acts; reasons; draft a proposal; answer on her own records | The name, the words, the day |
| 1b One-off name | A fresh key for one message, thrown away after | The same, once; no page, no credit, no trail after the tab closes unless she copies the key | The name, the words, the day |
| 2 Invited | A personal link (`tools/chipin.py`) | Replies on records; the editor | The pseudonym the invite carries |
| 3 Account | A Forgejo account (later) | Keep a project, review, decide | What the person chooses |

No account wall at any step of this design. The name selector in every form (`You write as Quiet Heron 4821 ▾`) opens two
choices: this name, or "A new name for this one (nothing links it to your other writing here)".

### 6.2 What is public when

| Thing | In the queue (private) | After review (public, for good in Git) | Never stored |
|---|---|---|---|
| The words | yes | yes | |
| The pen name | yes | yes | |
| The key | only its hash | no | the key itself |
| When | the **day** (`time` is a date for open writing) | the day of **approval**, not of writing | the hour and minute |
| The network address | no (memory only, for the rate limit) | no | on disk, in a log |
| Language of the browser, device | no | no | yes: never read |

Two changes follow. Approval is done in batches (the reviewer's guide: "approve at most twice a day") so that the public time of
a contribution says little about when it was written. And the form's "Taken back" and "Not published" delete the words; only the
state and the reason are kept, for 90 days, so the sender can see what happened.

### 6.3 For a contributor who is at risk (Iran): what the form says, in her language, before she types

The first time a form opens, and behind "Is this safe for me?" at any time:

> Nobody asks who you are, and this site does not store your address. A pen name hides your name. It does not hide **how you
> write** or **when**, and it does not hide from your internet provider that you visited this site. If being linked to this
> text could put you or your family in danger, do not write it here today. Do not write details that only you would know. What
> is published stays in the public history for good, even if it is later taken off the page.

This is the honest state (threat model 3.6, Q-017): no screen makes an open text box safe against a state. What the design does:
no address on disk; day-only dates; batch approval; one-off names; a reviewer who is asked to look for self-identifying details
and **return** the message instead of publishing it; no participant-facing e-mail anywhere. What it does not do yet, and section
10 lists: serve the site from somewhere that is not a home connection, offer an address reachable through Tor, and have the
threat model read by someone who knows Iranian security practice. Until those exist, the Farsi form carries the paragraph above
in full, not behind a link.

### 6.4 Review, moderation and abuse

The reviewer's guide is one screen (it becomes `docs/REVIEWING.md`, ticket W13). Publish unless one of six reasons applies:

| Reason (the sender sees these words) | What the sender can do |
|---|---|
| It names or could identify a person | Write it without the name |
| It could identify you | (Returned, not declined) Take out the marked part and send again |
| It is an advertisement or was sent by a program | Nothing |
| It threatens or insults a person or a group | Say what you disagree with, without the insult |
| It is not about this record | Send it where it belongs: "+ Add" |
| It was already said: <link> | Add what is new there |

"It is wrong" and "it has no source" are not reasons. A challenge to the reviewer's own record that he would decline must be
logged with its reason code in a public count ("Not published this month: 3 as advertisements, 1 naming a person"), so that
anyone can see whether the door is being used to keep criticism out. Counts only; never the words.

**Report.** Every published contribution has "Report this" (in its ⋯). It sends kind `report` to the front of the queue with one
of the same six reasons. **Removal** takes the row out of `contributions.yml`; the page then shows "Removed by the reviewer:
<reason>". Git keeps what was published, and the form said so; for the one case where that is not acceptable (a person named and
at risk) `docs/REVIEWING.md` gives the procedure to rewrite history and rotate the public mirror, and review-first exists so
that this is rare.

**Limits** (what exists, and what is added):

| Limit | Today | Added |
|---|---|---|
| Per address, per minute | 5, in memory | Kept. People behind Tor share addresses, so this alone must not be the guard |
| Waiting per pen name | 20 | Kept |
| Queue size | 500 | Kept; at 80% the form says "Many messages are waiting; yours may take longer" |
| Per pen name, per day | none | 30 |
| All writing, per hour | none | 120; above it **slow mode**: only pen names with something already published may write; others see "Writing is slowed for an hour" and keep their draft |
| Size | 2,000 characters; 8 KB body | Reason 500; edit 4,000 (old and new); proposal 6,000 per field through its own kind |
| Robots | A hidden field | Kept; no third-party test (it would send the reader's address to another company) |

Trusted pen names (SD 12) are the path past one reviewer: later, a pen name with five published items and none removed may have
comments published at once. Not in this pass; the field `published_count` is kept from now on so the rule can be tried.

## 7. From idea to checked deliverables: people, proposals, one path (D-039)

### 7.1 Every idea has a person, a date and an origin

On every idea, problem, solution, proposal and decision, one line under the title, from data:

```
By Jolly Ocelot ▸ · first said 23 March 2023 ▸ in the 2023 repository · said again 9 Dec 2026 ▸ in the instructions log
By Quiet Heron 4821 ▸ · 14 Dec 2026 · sent through this site
```

- The name links to the profile. "The author" in `site/decisions.md` text becomes the same link wherever the page is drawn
  (the tool replaces the phrase by the person the record's `by` names; the Markdown keeps its words).
- `origin` is a small list on the record: `{date, where: log | discussion | repository | site | conversation-not-public, link}`.
  The data exists in "Status history" and in `site/map/discussions.yml` (`said` steps); the tool lifts it, it is not typed again.
  An origin that is not public says so and has no link.
- Written down by an AI is a second line, as now (`made_by`): "Written down by an AI, not checked by a person". An AI never
  appears as the person (SD 9).

### 7.2 The path, on every idea card

```
Idea ● ── Draft ● ── Comments ◉ ── Decided ○ ── Project ○ ── Checked ○
                     until 22 Dec: last call
```

| Step | Enters when (computed, never typed) | Words under the current step |
|---|---|---|
| Idea | The record exists | "Raised by <name>" |
| Draft | A proposal with `answers: <idea>` exists and is not yet open | "Draft proposal by <name>" (several: "2 drafts") |
| Comments | The drafter opens it (`opened: <date>`). Reasons and suggested edits are invited. When the decider sets `last_call_until`, the same step reads "Last call until <date>" | "Open for comments" or "Last call until 22 Dec" |
| Decided | A decision record answers the proposal | "Accepted", "Declined: <first reason>", "Postponed until …"; and "Decided by: the OSOS steward, for now ▸" (section 8) |
| Project | An accepted proposal has a project (`becomes: <project slug>`) | "Not funded yet" · "Partly funded" · "Funded" · and the project's own word (In progress, Paused) |
| Checked | Deliverables of that project are approved by a person | "2 of 5 deliverables checked" · "All checked" |

- This replaces the road of UX 6 and the four-part track on today's card. "Talk" is gone as a stage; the number of voices shows
  on the card as words beside the path ("3 comments, 1 open challenge").
- **It agrees with the Projects design.** Its card has five marks (Idea, Proposal, In progress, Ready to check, Done). The
  mapping is fixed in data (`path:` in `views.yml`): Idea = Idea; Draft, Comments and Decided = Proposal; Project = In progress;
  Checked covers Ready to check and Done. Money uses the same three numbers as the project card: **asked** (the proposal's
  cost), **funded**, **spent**.
- Declined and postponed stay, with reasons. Accepted is not funded, funded is not done: three different marks.
- A feature idea for OSOS walks the same path; its "Project" is the build task and its "Checked" is a person trying the feature.

### 7.3 A proposal is a structured record

One file per proposal, `site/proposals/<slug>.yml`. The three pages (overview, explanation, details) are drawn from it, as the
project page is drawn from `deliverables.yml`. Fields, with the existing source of each:

| Field | Content | Comes from today |
|---|---|---|
| `answers` | `{idea, problem}`: the idea it comes from, the problem it answers | "Addresses" line; `site/problems/*.yml` |
| `offered_to` | The place that decides: `osos` today, a project later (section 8) | new |
| `idea_by` | Computed from the idea; never typed | the idea's `by` |
| `drafted_by`, `made_by`, `reviewed_by_person` | Who wrote the proposal; which AI wrote it down; who checked it | front matter `provenance` |
| `goal` | `{plain, expert}`: one paragraph each | template questions 1 to 3 |
| `method` | `{plain, expert}` | the explanation page |
| `deliverables` | List of `{id, title, criterion, due}`; `criterion` is the acceptance check, the same key as `deliverables.yml`, so that an accepted proposal's list is copied to the project unchanged | the table in the details page |
| `timeline` | `{months, start}`; start empty until funded | "month 3 … month 8" |
| `cost.money` | Rows `{item, low, high, currency, source, checked}` | the cost table |
| `cost.time` | Rows `{role, hours_low, hours_high, rate, rate_note}`; the valued time is computed | partly in the cost table; rate from the ledger's placeholder (I-045) |
| `cost.not_estimated` | List of items with no figure | "not estimated" rows |
| `funding` | `{state: unfunded \| partly \| funded, asked, funded, funders: [{name or pen name or "a private person", amount, date}]}` | "Funding: none" |
| `risks` | Rows `{risk, handling}` | template question 7 |
| `safety` | `{needed, threat_model, rules, stop_rules, reviewed_by}`; **required** when the proposal involves people who could be harmed; a proposal with `needed: true` and no reviewed safety case cannot leave Draft | the "Safety and ethics first" section |
| `open_questions`, `claims` | As today | details page |
| `versions` | Plain and expert are the two values of `goal` and `method`; the page shows one by the reader's Reading setting | F-054 |
| `source` | The file's path in Git and its history; shown as "Source" on the page | the provenance footer |
| `opened`, `last_call_until`, `becomes` | Dates and the project slug; they drive the path | new |

`tools/ideas.py --check` fails on a proposal with no `answers.idea`, a deliverable with no `criterion`, a cost row with no
source, or `safety.needed` unset.

### 7.4 Others can do it too

- **"Draft a proposal"** is in More on every idea. The form is the nine plain questions of `docs/proposal-template.md` in the
  same words, one per screen at 375, with the deliverables as repeatable rows (what · how will we know it is done · by when).
  It can be saved in the browser and sent unfinished; a draft is public as a Draft after review.
- **Credit is split and both show everywhere the proposal shows:** "Idea by Jolly Ocelot ▸ · Proposal drafted by Bold Finch
  0312 ▸". No permission is needed from the idea's person. He sees it under "On your records" and can comment, give reasons, or
  suggest edits like anyone. Several drafts for one idea may exist; the decision answers each.
- **Commenting on cost and deliverables:** every deliverable row and every cost row is a part that takes Comment, Challenge and
  Suggest an edit (the same `part` mechanism as a study block). "This deliverable has no way to check it" is a challenge on a row.
- **Fund or pledge: a placeholder.** The proposal page has a row "Fund this: not open yet. OSOS cannot take money until it has
  a fiscal host and a fair method for pay." with links to I-011, I-032, I-045 and Q-021, and one act that works today: "I can do
  part of this" (the existing `offer` kind). No amount field, no pledge counter: a pledge counter is a vote with money.

### 7.5 Worked example: I-015 and its proposal

**The idea page** (`#/r/osos/I-015`; the facts are those in the record today).

```
375
┌───────────────────────────────────────┐
│ i Idea · Digital democracy            │
│ Digital democracy research under      │
│ dictatorships, with Iran as a case    │
│ By Jolly Ocelot ▸                     │
│ first said 23 Mar 2023 ▸ in the 2023  │
│ repository · said again 9 Dec 2026    │
│ (that message is not in the public    │
│ log yet)                              │
│                                       │
│ Idea ● ─ Draft ◉ ─ Comments ○ ─       │
│ Decided ○ ─ Project ○ ─ Checked ○     │
│ Draft proposal, written by an AI,     │
│ not checked by a person               │
│ Would be decided by: the OSOS steward,│
│ for now ▸                             │
├───────────────────────────────────────┤
│ WHY                                   │
│ Answers: (no problem linked yet)      │
│   [ Suggest one ]                     │
│ Came from: Digital democracy for Iran │
│   (2023) ▸                            │
├───────────────────────────────────────┤
│ WHAT CAME OF IT                       │
│ ▤ Proposal · Draft                    │
│ Digital democracy under dictatorship: │
│ Iran as a case study                  │
│ Idea by Jolly Ocelot · drafted by an  │
│ AI for him                            │
│ 5 deliverables · 8 months             │
│ Asked: €1,270 + $1,200 to €3,464 +    │
│ $4,400 (3 items not estimated)        │
│ Funded: none                          │
│ ⚠ Safety case: not written            │
├───────────────────────────────────────┤
│ PROBLEMS RAISED (5, by the author on a│
│ related idea) · Challenged: nothing   │
│ yet                                   │
├───────────────────────────────────────┤
│ [ Comment ] [ Build on this ] [ ⋯ ]   │
└───────────────────────────────────────┘
```

What the example shows that is true today and uncomfortable: the idea has no problem record ("Problem addressed: Not recorded");
its second origin is not in the public log; its only proposal is an unread AI draft. The page says each of these in words. That
is the design working, not failing.

**The proposal page** (drawn from `site/proposals/digital-democracy-iran.yml`).

```
1366                                                                     375: the same blocks, stacked; the
┌──────────────────────────────────────────────────────┬───────────────┐ right column becomes the bar
│ ▤ Proposal · Draft          Reading: (Plain)(Expert) │ Your turn     │
│ Digital democracy under dictatorship: Iran as a case │ [Give a       │
│ Idea by Jolly Ocelot ▸ · drafted by an AI (claude-   │  reason]      │
│ opus-5-5) for him · not checked by a person          │ [Comment]     │
│ Answers the idea: Digital democracy research under … │ Suggest an    │
│ Offered to: OSOS · would be decided by its steward,  │  edit         │
│ for now ▸                                            │ I can do part │
│ Idea ● ─ Draft ◉ ─ Comments ○ ─ Decided ○ ─ Project ○│  of this      │
├──────────────────────────────────────────────────────┤ ☆ Follow      │
│ GOAL  Can people who live under a dictatorship, or   │ Source in Git │
│ who fled one, discuss online and find common ground  │ History       │
│ without endangering themselves?                      ├───────────────┤
│ METHOD  Start with reading and a threat model. Run a │ FUND THIS     │
│ small pilot with the diaspora only if the safety     │ Not open yet. │
│ case holds.                                          │ Why ▸         │
├──────────────────────────────────────────────────────┤               │
│ ⚠ SAFETY, FIRST   Not written · not reviewed         │               │
│ No data are collected until a threat model is        │               │
│ reviewed by two people with security experience and  │               │
│ an ethics board approves. No participants inside     │               │
│ Iran in the pilot. Stop rules ▸                      │               │
│ This proposal cannot leave Draft until this is done. │               │
├──────────────────────────────────────────────────────┤               │
│ DELIVERABLES                 Done when          By   │               │
│ 1 Literature review   40 or more sources, report  m3 │ each row:     │
│ 2 Threat model and    reviewed by 2 people with   m4 │ ⋯ comment,    │
│   safety case         security experience            │ challenge,    │
│ 3 Ethics approval     in writing                  m5 │ suggest an    │
│ 4 Pilot               100 to 300 people; opinion  m7 │ edit          │
│                       map; manipulation check        │               │
│ 5 Report, open data   aggregates only, in Git     m8 │               │
├──────────────────────────────────────────────────────┤               │
│ COST   estimate by an AI; sources checked 9 Dec 2026 │               │
│ Money   €54 to €99 server · $600 to $2,400 people …  │               │
│ Time    80 to 160 h reading, valued €1,216 to €3,365 │               │
│         at a published assistant rate ▸              │               │
│ Not estimated: security review, ethics review,       │               │
│ researcher time                                      │               │
│ Asked €1,270 + $1,200 to €3,464 + $4,400 · Funded:   │               │
│ none · Spent: €0                                     │               │
├──────────────────────────────────────────────────────┤               │
│ RISKS (4) ▸ · OPEN QUESTIONS ▸ · WHAT THIS RESTS ON  │               │
│ (5 claims, AI drafts) ▸                              │               │
├──────────────────────────────────────────────────────┤               │
│ REASONS   For (0) | Against (0) | It depends (0)     │               │
│ No reasons yet. Give the first.                      │               │
└──────────────────────────────────────────────────────┘───────────────┘
```

In this example the time row is already valued in the source table (assistant hours at a cited rate); "researcher time: not
estimated" stays a visible gap and is not filled with the placeholder rate.

## 8. Who decides: the steward now, the community later (D-040, I-051)

### 8.1 The model

- **An idea belongs to its person. It is offered to a place.** A place is anything that can take an idea up: the OSOS platform
  today; any project later. The place owns the proposal's path and the decision. The idea's credit never moves.
- **Each place says who decides and how, as data** (`site/map/places.yml`, or a `decides:` block on the project in `graph.yml`):

```yaml
places:
  - id: osos
    decides:
      role: steward                 # steward | consent | council | deliberation  (labels and sentences in views.yml)
      by: [person/jolly-ocelot]
      process: steward-last-call    # a last call of `last_call_days`, then a written decision with reasons
      last_call_days: 10
      rule: osos/D-040              # the record that says so
      change: osos/I-051            # the open proposal to change it
      since: 2026-12-12
```

- **Every decision record carries what applied when it was made:** `decided: {by, role, process, rule, date}`. When the rule
  changes, old decisions keep their line.
- **Shown on every decision and every card that waits for one:**

```
Decided by: the OSOS steward (Jolly Ocelot), for now.
How decisions are made here, and how this will change ▸
```

  The link opens D-040, whose "What came of it" row shows I-051 and, later, its proposal. One sentence under it on the D-040
  page: "Today one person decides, after ten days in which anyone can object, and writes down why. This is a starting rule."

### 8.2 What the steward binds himself to now

Taken from what a community would later expect of any decider (Rust RFC 3392, PEP 13, the Apache Way; topic
`steward-to-community-governance`):

1. A last call of ten days before any decision on a proposal; the date is on the card.
2. A written decision with reasons and with what was considered and not chosen. Declined stays visible.
3. Nothing decided in private: a decision exists only as a record.
4. The steward answers every open challenge on a proposal before deciding it, in writing.
5. On a proposal for his own idea he says so in the decision ("I am deciding on my own idea"). It is a conflict of interest
   that cannot be removed while there is one person; it can be shown.

### 8.3 The change is a proposal

I-051 is on the platform as an idea by the author, in area Participation, answering Q-012. Its first sketch has three steps:
steward with last call (now); **consent** once a small group of people have each had several contributions accepted (a proposal
passes unless someone gives a reasoned objection in the last call; Rust's and Loomio's form); a small **chosen group** later,
with a limit per organisation and a written way to change the rule (Python's form). The numbers are not set. They must not be
counted in pen names (P11). Anyone can comment on I-051, challenge it, or draft the proposal for it; that is the first real test
of sections 3 to 7.

Because `role`, `by` and `process` are data: moving to consent changes one block in one file and adds one decision record. The
card line reads "Decided by consent: no reasoned objection by 22 Dec ▸". A deliberation round (I-012) plugs in as a process
whose result the decision record cites. No screen is redesigned.

## 9. Mapping onto what exists

### 9.1 Now: one door, one public file, Forgejo as the back office

```
reader ─POST /say {project: open, kind, part, …, pen}─▶ queue (private, outside Git)
   ▲                                                      │ review: tools/open_queue.py or the dashboard
   │ GET /say?mine=PEN                                    ▼
   │   waiting + outcomes (private, 90 days)        site/map/contributions.yml ──commit──▶ build ──▶ graph, record page
   │                                                      │ for kinds that need an answer
   │                                                      ▼
   └──── state read from the graph ◀── open_queue.py sync ◀── Forgejo issue (label kind/…, state/…) ◀── the keeper answers here
```

| Piece | Today | Change |
|---|---|---|
| `say/server.py`, project `open` | kinds comment, idea, feature, topic, offer | add `challenge` (`source`), `edit` (`field, base, old, new`), `problem`, `solution`, `reason` (`side`, `source`), `metoo`, `answer` (`state, reason`; only from the pen that owns the part), `report`, and `proposal` (T8). `open_writing` becomes a list of kinds per site. Day-only dates (exists). One-off pen: the client sends a fresh key and forgets it |
| Outcomes | none; decline deletes | `outcomes.jsonl` beside the queue (chmod 600, in the backup): `{id, pen hash, state, reason code, note, date}`, no words, pruned after 90 days. `GET /say?mine=` returns waiting plus outcomes plus the ids published for that pen |
| `tools/open_queue.py` | list, approve, decline | `seen`, `return ID "sentence"`, `decline ID --reason CODE`, `answer ID --state … --reason "…"`, `merge ID` (applies an edit to the YAML or Markdown field when `base` still matches, else prints both texts), `sync` (below), `stats` (the public monthly counts of 6.4) |
| `site/map/contributions.yml` | `comments:`, `records:` | add `reasons:`, `edits:`, `challenge: true` and `source:` on a comment row, and `answer: {state, by, date, reason}` on any row. Still the only public store of what readers wrote; still read by `tools/ideas.py` and `tools/discussions.py` |
| Forgejo issues (the author's choice; no Mastodon) | used for the software | On approval of a challenge, edit, problem, solution or proposal, a bot account ("OSOS door") opens **one issue** in the place's repository: title, the words, the pen name, a link to the record page, labels `kind/challenge` … and `state/open`. The keeper answers by closing it with a label (`state/merged`, `state/linked`, `state/answered`, `state/declined`) and a last comment, which is the reason. `open_queue.py sync` reads issue states through the API at build time and writes `answer:` into `contributions.yml`. Issue forms (YAML templates) give account holders the same fields directly on the Git host. Plain comments and reasons get no issue |
| Links to Git | "Source in Git" on records | Every published contribution links to its line's history in `contributions.yml`; a merged edit links to the commit; a proposal's "Source" is its YAML file |
| The old `/en/problems/` form (`project: problems`) | own kinds, no pen | Retires into `problem`, `solution`, `metoo` |

Why one direction only: the public file in Git is the record; the issue is a work ticket about it. What account holders write
on an issue beyond the closing answer stays on the Git host, linked from the record as "Working notes on the Git host (needs an
account)". If the bot or the API is down, review and answers still work from the command line; nothing a reader sees depends on Forgejo.

The issue is created at approval, so its public timestamp is the approval's, not the writing's (6.2). The bot's token is a
secret outside Git with rights to open and label issues only.

### 9.2 Later, in this order, each when the step before hurts

1. **A merged edit as a pull request.** The bot opens a branch with the one-field change and a pull request that closes the
   issue; merging it is the answer. Credit by a `Suggested-by:` trailer (there is no e-mail to make a co-author line). When:
   more than a handful of edits a week.
2. **Accounts (level 3) through Forgejo sign-in**, key pasted once to keep a pen name's history (SD 7). When: a second person
   wants to keep a project or review.
3. **Trusted pen names** publish comments at once. When: the queue's median wait passes the promised days.
4. **A Pol.is round** on a problem (I-012). When: about thirty voices on one problem.
5. **Feeds** per record (Atom, built statically). When: someone asks to follow from outside the browser.

## 10. Turning writing on for the live site (D-038)

Nothing in this file changes `open_writing.live`. The switch becomes a list of kinds; it opens in steps, each a deliberate edit
of `site/chipin.yml` by the author.

| Step | Opens | Needs |
|---|---|---|
| A | Invited replies only (`live: true` of the chip-in block) | Lines 1 to 6 below |
| B | Comment, Challenge, "I have this too", for everyone | All 14 lines |
| C | Idea, problem, solution, reason, suggest an edit | Step B run for 14 days with the promised review time kept |
| D | Draft a proposal | Step C; `site/proposals/*.yml` exists (W9) |

**Go or no-go. Every line must be Yes, written with a date in `deploy/open-writing-checklist.yml`; the say service refuses to
open on the live site while any line is not.**

| # | Must be true | State today (2026-12-12) | Whose step |
|---|---|---|---|
| 1 | `docs/THREAT-MODEL.md` is signed by the author, after someone who knows Iranian security practice has read it | **No** (draft, unsigned, unread) | Author |
| 2 | The backup leaves the machine daily, encrypted, and includes the queue, the outcomes file and the invites; a restore test passed this month (T11) | **No** (same disk, not encrypted) | Author and operations |
| 3 | The Git host runs a version that gets security fixes, or `/git/` is off the public route | Yes after the upgrade of 2026-12-11, to be confirmed against `docs/FORGEJO-UPGRADE-2026-12-11.md` | Operations |
| 4 | The web server in front of `/say` writes no address to any log for that path; checked by reading its configuration and one day of logs | **Not examined** (threat model 3.5) | Operations |
| 5 | The code of conduct and the privacy text exist in English and Farsi, are linked from every form, and the Farsi was read by a native speaker | **No** (no privacy text; Farsi is AI translation) | Author; W13 |
| 6 | A named reviewer, a stated review time (`review_days`), and `paused_until` honoured by the form | **No** (W2) | Author; W2 |
| 7 | The public site is not served from a home connection, or the author has written in the threat model that he accepts it | **No** (threat model 3.1, undecided) | Author |
| 8 | The sender sees Seen, Returned, Not published with a reason; a decline no longer vanishes | **No** (W2) | W2 |
| 9 | Limits of 6.4 in force, slow mode tried on the preview with a flood of 1,000 messages; the queue never passed 500 and the service stayed up | **No** (W13) | W13 |
| 10 | Report and removal work end to end on the preview; `docs/REVIEWING.md` exists with the history-rewrite procedure | **No** (W13) | W13 |
| 11 | The safety paragraph of 6.3 shows in full, in Farsi, before the first form; one-off names work | **No** (W7, W13, W14) | W7, W14 |
| 12 | A full pass over the Git history for names, addresses and local paths was done (threat model 4) | **Not done** | Operations |
| 13 | Two invited people (the two named experts) each sent something on the preview or through step A and were answered within the promised time | **No** (W15) | Author; W15 |
| 14 | The monthly public count of what was not published, by reason, is on a page | **No** (W13) | W13 |

No-go, whatever else is true: any line 1, 2, 4 or 7 at No. A wish to "just try it" is not a reason; step A exists for that.

## 11. Flows, per persona

### 11.1 Mom (no background, Farsi, phone)

| Step | Screen | She sees or does |
|---|---|---|
| 1 | `/fa/`, then an idea reached from the home page | The idea in plain Farsi, right to left. Bar: `نظر بدهید · بر پایهٔ این بسازید · ⋯` |
| 2 | Taps Comment | First time: the safety paragraph in Farsi (6.3), then "You write as <name>. Nobody asks who you are." One button: "I understand" |
| 3 | The form | One box. No source field, no area, no kind. "A person reads this before it shows, usually within 3 days." Sends |
| 4 | Confirmation | "Sent. It is waiting for a person." Take back · See what I sent |
| 5 | Three days later, `#/me` (the bottom bar's + shows a dot) | "Published" and her comment's place on the record; or "Returned: please take out the name of the town" with her words back in the box |
| Or | On a problem | Taps "I have this too": one tap, no words; the line reads "Someone else says they have this too" |

```
375, right to left (sketch in English words, mirrored)
┌───────────────────────────────────┐
│             نظر             ‹ برگشت│      title right, Back on the right edge pointing right
│                …:دربارهٔ          │
│ ┌───────────────────────────────┐ │
│ │                        ▌      │ │      text starts at the right
│ └───────────────────────────────┘ │
│     ▾ «Quiet Heron 4821» با نام   │      pen name in Latin letters, isolated (bdi)
│   .یک نفر این را پیش از نمایش     │
│         می‌خواند، معمولاً تا ۳ روز  │      Persian digits
│                         [ بفرست ] │
└───────────────────────────────────┘
```

Test with a named person: she sends one comment without help and can say, in one sentence, who will read it and what is public.

### 11.2 The digital-democracy expert (contributor)

| Step | Screen | She does |
|---|---|---|
| 1 | A link to I-012 (or her invite) | Reads the card; "Challenged" shows one earlier objection |
| 2 | ⋯, Challenge | Writes that statement-voting needs tens of people; pastes a link. Sees the earlier objection listed, so hers adds to it. Sends |
| 3 | `#/me` | Sent ● Seen ○. She copies her key |
| 4 | Next visit | Published ● · "Answered by Jolly Ocelot: not changed, because …" or "Changed ▸". The idea showed "Contested" in between |
| 5 | On Moshkelat (I-021), ⋯, Raise a problem | "People will not trust a count they cannot check." Similar problems are shown: Q-018 is one; she taps "I have this too" there and offers a **solution** on it instead |
| 6 | The problem page | Her solution is a dashed card; she gives a reason For with a source. Later it turns solid: "Linked" |
| 7 | On I-051 (community control), ⋯, Draft a proposal | Nine questions; saves half; sends the draft. "Idea by Jolly Ocelot · Proposal drafted by Quiet Heron 4821" |

Test: she names one objection already made before writing her own (PLAN-DISCUSSIONS); she finds her challenge's answer without being told where.

### 11.3 The social scientist (contributor)

| Step | Screen | He does |
|---|---|---|
| 1 | Projects, the WLF study, a step of the method (Projects 4.5) | "Propose a correction" opens Suggest an edit on that block (same form as 3.4) |
| 2 | The form | Changes "three groups" wording; sees the difference; one line of why; sends |
| 3 | An idea in Participation | Build on this: his own idea in one sentence. Similar ideas are shown; none fits; sends |
| 4 | `#/me` | Two items on the trail. Later: edit "Merged with changes ▸", idea "Linked" |
| 5 | His profile `#/people/<pen>` | "1 edit merged · 1 idea". The idea sits on his page and in the thread under the idea it came from, on the author's page too |
| 6 | On the I-015 proposal, deliverable 4 | ⋯ on the row, Challenge: "100 to 300 is too few for stable groups", with a paper |

Test: he can show a colleague the merged edit with his pen name on it, from the record's history, in two taps.

### 11.4 The supervisor (academic)

| Step | Screen | She does |
|---|---|---|
| 1 | A record or a finding, desktop, More detail | Reads the trail down to the verbatim words and the commit |
| 2 | Right panel, Challenge | "This is wrong", with a DOI. Chooses "A new name for this one" so that review comments do not gather under one name (threat model: her name must not appear; a blind review stays blind) |
| 3 | No `#/me` trail for a one-off name unless she copies the key | The form says so before sending; she copies it into her notes |
| 4 | Later, the record | "Contested"; then the answer with the change linked to its commit and difference |
| 5 | A proposal in last call | Gives a reason Against with a source; sees "Decided by: the OSOS steward, for now ▸" and the ten days |

Test: she traces an answered challenge to the commit that changed the text; her name appears nowhere.

### 11.5 The author, as reviewer, keeper and steward

| Step | Where | He does |
|---|---|---|
| 1 | Dashboard "Waiting" or `open_queue.py list` (marks Seen) | Reads each against the six reasons; Publish · Return with a sentence · Not published with a code. Twice a day at most |
| 2 | Forgejo issue list, label `state/open` | One issue per thing that needs his answer. Closes with a label and a comment (the reason); or runs `open_queue.py merge` for an edit |
| 3 | Next build | The record shows the answer; the sender's trail moves |
| 4 | Platform, Proposals, "Comments" | Sets a last call (a date in the proposal file); after it, writes the decision record; the card reads "Decided by: the OSOS steward, for now" |

```
1366, the review list (dashboard; the same data as open_queue.py list)
┌─ Waiting (3) ─────────────────────────────────────────────────────────────────────────────┐
│ ! Challenge on "A discussion under every problem…"   Quiet Heron 4821   sent 14 Dec  NEW  │
│   "Statement voting needs tens of people; with three it shows noise."   source: https://… │
│   Check: names a person? identifies the writer? advertisement? insult? off the record?    │
│          already said?                                                                    │
│   [ Publish ]  [ Return… ]  [ Not published ▾ ]                                           │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

## 12. What this replaces, and what it shares

| In | Was | Now |
|---|---|---|
| UX 6, Add sheet | Five choices | At most four, by context (3.2). Design proposal and funding proposal are one act, "Draft a proposal" |
| UX 6, comment moods | wrong · missing · agree | Challenge is its own act; "missing" is a challenge; "agree" goes (give a reason For on solutions and proposals) |
| UX 6 and T8, the road | Idea → Talk → Proposal → Last call → Decided → Built | The six steps of 7.2; states still computed |
| T6 | Comment, idea, feature | Kept; W1 and W3 add the acts and the context bar |
| T7 | My page lists waiting and approved | W7: plus the trail, answers, "On your records", following, keys, one-off names |
| T8 | kind `proposal` as text with six answers | W9 and W10: the structured record of 7.3; the form asks the template's nine questions |
| SD 6 | "emptied on approval or refusal" | The words are; the state and reason are kept 90 days (W2) |
| Connections | Record page, rows, dashed edge for a proposed thing, "Suggest a link" | Shared: the dashed convention (5.2); "Suggest a link" is an edit of a record's links and goes through W4's store |
| Projects | Card track of five marks; asked, funded, spent; "Propose a correction" (P11) | Shared: the mapping of 7.2; P11 uses W4's form with a block id as the part; "Projects that answer this" on a problem page sits above Solutions |

## 13. Decisions (records in `site/decisions.md`; proposed by an AI; the author confirms or overrules)

| Id | Decision | Reason in one line | Rests on |
|---|---|---|---|
| D-035 | Six plain acts through the one door; each held for review; dashed until answered; a trail for the sender | Strangers' suggestions are held and answered on every long-lived site read; a Git host is not a way in for these readers | `contribution-flows` |
| D-036 | Support is reasons and sources, never a score; "I have this too" in words, ordering nothing | Counts can be made by one browser here; the author's rule is arguments, not names | `contribution-flows`; Q-018 |
| D-037 | Suggest an edit with a visible difference; the keeper answers; the suggester is credited | Decidim, GitHub and Stack Exchange do it this way; the store is what version history (F-053) needs | `contribution-flows` |
| D-038 | Live writing only against a written checklist, in four steps | The conditions were scattered; eleven are not met and two are not checked | threat model; `contribution-flows` |
| D-039 | Every idea has a person; a proposal is a structured record; one path on the idea | The author's direction; the fields exist in three places and are copied by hand | `navigating-and-contributing-ideas` |
| D-040 | The steward decides for now; who decides is data on every decision and changes by a proposal | The author's direction; Python and Rust wrote the rule down first | `steward-to-community-governance` |
| I-051 | (Idea) Hand decisions from the steward to the community by an open proposal | Q-012 has had no candidate answer on the platform | same |

## 14. Build tickets

One builder session each. **Preview only:** `./build-sites.sh --only shell`, http://127.0.0.1:8094; never `publish.sh`, never
`open_writing.live`. The rules of `docs/BUILD-SPEC-2026-12-12.md` hold (nothing named in code; words and lists in
`site/map/views.yml`; `tools/ideas.py --check`, `tools/check_views_data.py`, `tools/check_hardcoding.py` pass).

**Acceptance for every ticket with a screen** (called "the standard set" below): Playwright shots in
`dev/shots/2026-12-12/contribute/<ticket>/` at **375 and 1366**, **light and dark**, **English and Farsi (`dir="rtl"`)**: eight
shots per screen. At 375 no horizontal scroll, and the fixed bars never cover the Send button or the last line. Every target is
at least 44 px. One `h1`; all of it reachable and usable by keyboard; focus returns to the opener when a sheet closes. No
meaning by colour alone: in the dark shots "Proposed", "Removed" and "Added" are readable as words. In Farsi: no English
interface word, pen names in Latin letters inside `<bdi>`, Persian digits in dates and counts, back arrows and the trail
mirrored, the path read right to left. No console error. With `/say` down every form says "Writing opens soon" and keeps the draft.

| # | Ticket | Files | Accept when (besides the standard set where a screen changes) |
|---|---|---|---|
| **W0** | **For the author, not a builder:** confirm or overrule D-035 to D-040 and I-051; name the reviewer and `review_days`; answer lines 1, 2 and 7 of section 10; say whether I-015's proposal may be shown as the example on the preview | `site/decisions.md`, `site/chipin.yml`, `docs/THREAT-MODEL.md` | Each decision's status line changed by a person |
| W1 | The door takes the new kinds: `challenge`, `edit`, `problem`, `solution`, `reason`, `metoo`, `answer`, `report`; `open_writing` as a list of kinds per site; limits of 6.4 (per pen per day, per hour, slow mode) | `say/server.py`, `site/chipin.yml`, `tools/ideas.py` (writes the list into `api/graph-views.json`), `tests/test_say.py` | A test posts one of each kind to the preview service and finds each in the queue with its fields; a kind not in the site's list gets 403; an `answer` from a pen that does not own the part gets 403; the 31st message of a pen in a day and the 121st in an hour (from a pen with nothing published) get 429 with the plain sentence; no address in any file after the test (grep the queue directory for the test's address) |
| W2 | The trail: outcomes file, `seen`, `return`, `decline --reason`, extended `GET /say?mine=`; `review_days` and `paused_until` | `say/server.py`, `tools/open_queue.py`, `site/chipin.yml`, dashboard list | After `decline o-… --reason names-a-person` the sender's `mine` shows state and reason and **no words**; `return` gives the sentence and the draft reopens in the form; a row older than 90 days is pruned; the outcomes file is chmod 600 and inside the backup list; with `paused_until` in the future the form shows the date |
| W3 | "Your turn" by kind with More; the Add sheet by context; the Challenge form with "Already said"; "Contested" on the record; the old moods removed | `explorer/src/Add.tsx`, `Views.tsx`, `styles.css`, `site/map/views.yml` (`turn:` per kind), `tools/open_queue.py` (approve a challenge), `tools/discussions.py` (a challenge is a `challenge` step) | On an idea the bar shows Comment, Build on this, More; on a problem I have this too, Offer a solution, More; changing `turn:` in data changes the bar with no code change; a challenge approved on the preview shows under "Challenged" with "with a source", the record shows "Contested", and after `answer` the word goes; the sheet at 375 shows at most five rows without scrolling |
| W4 | Suggest an edit: two-step form, word difference component, `editable:` fields per kind, store in `contributions.yml` `edits:`, display on the record, `open_queue.py merge` with the base check, "Keep it as my own idea" on decline | `explorer/src/Edit.tsx` (new), `Diff.tsx` (new), `Views.tsx`, `tools/open_queue.py`, `tools/ideas.py`, `site/map/views.yml` | Changing two words of an idea's sentence shows exactly those words as Removed and Added, readable with a screen reader ("Removed: …") and in the dark shots; a Farsi sentence with one Latin word differs by whole words and does not reorder; `merge` changes the field, writes a commit with `Suggested-by:`, and the record's "Changed" line names the pen; when the field changed after `base`, `merge` refuses and prints the three texts; the same form opens from a study block (Projects P11) with the block id as part |
| W5 | The problem page: Solutions, reasons in three columns, "I have this too" in words, the raiser's "This would help me", order by proposal, checked source, date; the problem's five marks; `/en/problems/` form retired into the door | `explorer/src/Problem.tsx` (new, inside the record page), `Views.tsx`, `site/map/views.yml` (`voices:`), `tools/ideas.py`, `tools/problems.py`, `shell/problem.js` | `truth-about-iran-online` shows its two proposals as solutions with no change to their text; 0, 2, 5 and 12 me-toos (test data on the preview only) read as nothing, "Someone else", "Several", "Many"; adding ten reasons to the last solution does not move it up; at 375 a solution's three kinds of reason stack in the order For, Against, It depends, each with its word; 1366 shows three columns |
| W6 | Dashed until answered: the style on cards, blocks and link lines; `answer:` in data; solid, and folded with a reason when declined; "On your records" answering from a pen (`answer` kind); the 14-day rule shown to the steward | `styles.css`, `Views.tsx`, `Group.tsx`, `tools/ideas.py`, `tools/open_queue.py` | A reader's idea built on an author's idea is dashed on the parent and solid on her own page; after "Linked" it is solid in both and appears in the thread on both profiles; "Not linked" leaves it on her page only, with the reason on the parent, folded; an idea of the author built on a reader's idea is dashed on hers (test data); dashed elements keep 3:1 contrast in dark; the words "Proposed link", "Suggested edit", "Open challenge" are on the element |
| W7 | My page and contributor credit: trail per item, Answered, On your records, Following with "changed since your last visit", Copy my key, I have a key, one-off names, "What is public about me"; the Contributions line on a pen name's profile | `explorer/src/Me.tsx` (new), `Profile.tsx`, `Add.tsx` (name selector), `tools/ideas.py` | Everything this browser sent shows with its state; pasting the key in a second browser profile shows the same list; a one-off name leaves nothing in storage after sending; following a record and then approving a comment on it shows "1 new comment" on the next visit and not after; the profile shows counts in words and no order among people; no pen name is counted as an AI or as the author |
| W8 | A person and an origin on every record: the `by` line with a link on idea, problem, solution, proposal, decision; `origin` lifted from status history and discussions; "the author" on generated pages becomes the profile link; "Written down by an AI" kept apart | `tools/ideas.py`, `tools/discussions.py` (read only), `Views.tsx`, `tools/project_pages.py` or the decisions page hook | 51 of 51 ideas, every problem, question and decision show a linked person; I-015 shows both origins and says the second is not in the public log; a record with no origin says "origin not recorded"; on `/en/decisions/` "the author" links to the profile and the Markdown source is unchanged; no AI is shown as a person |
| W9 | The proposal as a record: schema and check; `digital-democracy-iran.yml` written by hand from the three pages with no new facts; the three pages drawn from it; plain and expert; safety block required when needed; `cost` in `graph.yml` read from the file | `site/proposals/digital-democracy-iran.yml` (new), `tools/proposals.py` (new: check, render), `tools/ideas.py`, `site/map/graph.yml` (the cost string goes), `tests/test_proposals.py` | The check fails on a missing `answers.idea`, a deliverable with no `criterion`, a cost row with no source, `safety.needed` unset; the rendered pages show every number of today's pages and no number that is not in them (a test compares the sets); "3 items not estimated" is shown beside the total; the proposal page matches the sketch of 7.5 at both widths; the two WLF proposals still build from Markdown until migrated (a list in the tool, shrinking) |
| W10 | The path of six steps on idea, solution and proposal cards, computed; the mapping to the Projects track in data; "Draft a proposal" form (nine questions, repeatable deliverable rows, saved in the browser); split credit; rows that take comments, challenges and edits; the "Fund this: not open yet" row | `site/map/views.yml` (`path:`), `tools/ideas.py`, `Views.tsx`, `explorer/src/Propose.tsx` (new), `say/server.py` (kind `proposal`), `tools/open_queue.py` (approve writes the YAML) | One test proposal on the preview walks all six steps and the idea card shows each with its words; I-015 shows Draft with "written by an AI, not checked by a person"; a proposal drafted by a pen name for the author's idea shows both names on the idea, the proposal and both profiles; a challenge sent on deliverable 4 shows on that row; the form's questions are the template's words; no amount or pledge field exists |
| W11 | Who decides, as data: `decides:` per place; `decided:` on decision records; the line and the governance link on every decision and waiting card; last call date; D-040's page shows I-051 | `site/map/places.yml` or `graph.yml`, `site/map/views.yml` (roles and processes with their sentences), `tools/ideas.py`, `Views.tsx`, `Ladder.tsx` | Every decision and every proposal in Comments shows "Decided by: the OSOS steward, for now" with a link that opens D-040; changing `role` to `consent` in a test copy changes the line on every card with no code change; an old decision keeps the role it was made under; the check fails on a place with no `decides.rule` |
| W12 | Forgejo as the back office: the door bot, one issue per answerable contribution at approval, labels, issue forms, `open_queue.py sync` reading states into `answer:` | `tools/open_queue.py`, `deploy/` (bot token outside Git), `.forgejo/issue_template/*.yml` in `osos/osos`, `tests/` with the API mocked | Approving a challenge on the preview opens one issue on the local Git host with the right labels and a link back; closing it with `state/answered` and a comment, then `sync`, puts the answer on the record; with the Git host stopped, approve and `answer` still work and `sync` says what it skipped; the issue holds no address and no time of writing; plain comments open no issue |
| W13 | Safety and abuse: the privacy text and the safety paragraph (English), `docs/REVIEWING.md`, Report this, removal with the public line, the monthly counts page, `deploy/open-writing-checklist.yml` read by the say service for the live site, a flood test | `site/privacy.md` (new), `docs/REVIEWING.md` (new), `say/server.py`, `tools/open_queue.py stats`, `tests/test_flood.py` | The first form shows the paragraph before any field; with any checklist line not Yes, `--site live` answers `open: false` whatever `chipin.yml` says; 1,000 messages in a minute leave at most 500 in the queue, the service answers, and slow mode shows its sentence; a reported item jumps the queue; a removed item shows "Removed by the reviewer: <reason>" |
| W14 | Farsi and right to left for every new string and screen, including the difference, the path, the trail and the safety paragraph; marked "AI translation, not checked by a native speaker" | `explorer/src/strings/fa.json`, `locales/fa`, `styles.css` (logical properties only) | The standard set's Farsi shots for W3 to W11; the safety paragraph is shown in full, not behind a link; the trail and path run right to left; a difference in a Farsi sentence is correct by a hand-checked example of three cases (word replaced, word added at the start, Latin word inside) |
| W15 | Walk the five flows of section 11 on the preview with `tools/simulate_guests.py` and by hand, with shots and a list of what failed; then the author invites the two named experts (step A or the preview) | `dev/shots/2026-12-12/contribute/flows/`, `docs/REVIEW-2026-12-12-CONTRIBUTE.md` | Each flow walked at 375 and 1366 with the number of taps; every failure listed with its ticket; line 13 of section 10 can be answered |

Order: W0 in parallel. W1 → W2 → W3 → W6 → W7 give a working loop for comment, challenge and build-on. Then W4, W5. W8 → W9 →
W10 → W11 for the path. W12 after W2. W13 and W14 before anything is shown to an invited person. W15 closes.
Depends on: T6 (built), T10 (Farsi strings in the Explorer; W14 needs it). Replaces T7 (W7) and T8 (W9, W10, W11).
Must not touch: the layout of the record page's rows and the small picture (Connections C-tickets); the Projects page and
project card (P-tickets), except that P11 calls W4's form; `publish.sh`; `open_writing.live`.

## 15. Open questions for the author

1. Is the reviewer you, and is three days a promise you can keep? If not, which number, or which second person?
2. May a keeper who is a pen name answer on her own records (5.4), or should every answer be the steward's for now? I chose
   the first; it is more work to review and it is what "others can do it too" means.
3. "I have this too": is a phrase enough, or do you want the number? I advise the phrase (P2).
4. For I-015: should its proposal be visible to everyone as a Draft, or stay reachable by link only until a person has read it?
5. Funders: may a funder always stay unnamed ("a private person")? For work about Iran I advise yes.
6. D-040 says "the steward" in public. Is that the word you want for yourself here?

## 16. What I did not do

- I did not build or run anything on the preview for this design; the sketches are text. The current state was read from the
  code and from yesterday's and today's shots (`dev/shots/2026-12-12/t356/`), not walked again in a browser.
- Sources were read as quoted extracts through a fetch tool. Three help centres could not be read (section 2).
- Nobody with knowledge of Iranian security practice has read sections 6 and 10. No person has read any of this.
- While this was written, `site/map/graph.yml` was found empty (0 bytes) for some minutes, probably two agents writing it at
  once. I rebuilt it from the last commit plus the lines known to have been added that day (D-028 to D-031 by the connections
  design, D-035 to D-040 and I-051 from this one). Anything a third party added to that file in the same minutes is lost and
  should be checked by its owner.
