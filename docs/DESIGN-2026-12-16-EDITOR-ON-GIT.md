# The editor on Git: saves, comments, questions, claims and chat as one record

By claude-fable-5-2 (AI), system and UX designer, 2026-12-16. **AI draft, not reviewed by a person.** Design only: no code was changed.

The author (2026-12-16, in plain English): the editor should connect fully to the Git repository of the paper. It works on top of
Git; we also want to record chat and history, and to raise errors and questions, somewhat like GitHub. The editor is just a better
editor for GitHub. It should be as easy as the editor is now to comment and suggest changes, and it is connected to the whole
system: you can submit comments, make proposals (with claims?), and raise questions.

Read for this: `docs/PAGE-MAP.md`, the reviewers design and build log, the data-and-API, platforms and problems designs,
`editor/server.py`, `review.py`, `auth.py`, `pseudonym.py`, `blind.py`, `config.json`, the strings of `editor/src/`, the record
core (`tools/osos_records/core.py`), `schema/record.schema.json`, the WLF repository and its `study/checks.yml`, the private
histories in `/home/al/claude/osos-review/`, the Forgejo API. Not done: I did not open the editor in a browser, did not read
`tools/versions_compare.py` or `editor/src/` line by line, and ran no test. Sizes: **S** half a day, **M** one to two days, **L** more.

## 0. The answer on one page

1. **The editor already stands on Git, but for the paper on the wrong repository.** Every WLF save is committed to a private copy
   of the history (`osos-review/wlf-paper.git`, 16 commits), not to the paper's repository (39 commits). The two have drifted
   apart. Comments live in JSON files in a second private Git folder.
2. **"Everything in the paper's Git" cannot mean the public repository while the review is blind.** So: **Git everywhere, two
   repositories by visibility.** The text goes to the paper's repository. Comments, suggestions, questions and chat go to a
   private *review repository* of the same paper, and move into the paper's repository at reveal, for each writer who said yes.
3. **Not Forgejo issues, not Git notes.** Threads are files. Forgejo may later show a copy of what is public; never the source.
4. **One "Raise" menu on a selection**, six verbs, no new record kind: Comment, Suggest a change, Ask a question, Report an
   error, Mark a claim, Propose an idea. Each is a typed thread in the margin. The author *promotes* one to the public store
   (a question or idea record through the record core; an error or claim into the paper's checks register).
5. **Chat means a recorded discussion per document**, not live chat and not private messages. I am not sure this is what the
   author meant: Q1.
6. **Slice 1 (two days):** make the private history follow the paper's repository, add trailers to every editor commit, add the
   typed Raise menu. Promotion by a command is half a day more.

## 1. Today, measured

### 1.1 What the editor does on Git

| What | How it works today | Where in the code |
|---|---|---|
| A save | The file is written in place in the project's folder. A commit follows per person: after a 2 minute pause, on leaving, after 10 minutes of steady typing; at once for a named version and for a comment or decision | `save()`, `flush()`, `ticker()` |
| The commit | `git commit --only -- <that file>`. Author and committer = the shown name (in a blind project the pen name), address `<name>@editor.osos.local`. Message: "Quiet Heron: 1 comment, 2 suggestions in <title>" or "Version: <name>" plus `File: <path>`. People typing together become `Co-authored-by:` lines | `commit_file()` |
| Trailers | Only `Co-authored-by`. No `Record:`, `Change:`, `Made-by:`. No push to any remote, ever | same |
| Open roots (Site, Sandbox) | The commit goes into that folder's own repository. In the OSOS repository none of 513 commits is from the editor (all "OSOS maintainer"): nobody has written site text with it | `vcs()` |
| Private roots (WLF paper, WLF data requests) | The commit goes to a bare private copy, `osos-review/wlf-paper.git`, which uses the paper's folder as its work tree and has no remote. The paper's own repository gets no commit; hooks there refuse any commit or push that contains review marks | `shadow()`, `guard_public()` |
| History | The last 300 commits of the file, what changed in each, "Restore this version", named versions. Names become pen names at display. Reviewers cannot open History | `history()`, `diff()`, `hide_names()` |
| Two people at once | Three-way merge with `git merge-file`; live typing through the collab service | `merge3()`, `collab_write()` |

### 1.2 What lives outside the paper's Git

| Thing | Where | In Git? |
|---|---|---|
| Comment and suggestion marks | In the text itself: `{==words==}{>>c7k2m<<}`, `{~~old~>new~~}{>>s4x9q<<}`. On disk in the paper's folder, committed only to the private copy | private Git |
| Who, when, the messages, state, decline reason | `osos-review/threads/<root>/<file>.threads.jsonl`, one line per thread, with the quoted words and 40 characters before and after | its own private Git folder, one commit per action, no remote |
| Data requests | One Markdown file each in `osos-review/wlf-data-requests/` | a third private history |
| Pen names, invite links, sessions | `editor/pseudonyms.local.json`, `users.local.json` (mode 600) | no, on purpose |
| Who is in the document, last visit ("Since your last visit") | memory, `osos-review/seen.json` | no |
| Open checks beside the text | `study/checks.yml` **in the paper's repository**: 16 entries (12 proof needed, 3 possible error, 1 context), 9 placed in chapter 5 | yes, public |
| Chat | does not exist | |
| Records (questions, problems, ideas) | `site/decisions.md`, `site/map/graph.yml`, `ideas.yml` in the OSOS repository, written by the record core with `Record:`, `Change:`, `Made-by:`. The editor never calls it | yes, public; not connected |
| Forgejo | `osos/wlf-propaganda` is public, issues and pull requests are on, 0 issues. The editor never talks to it | |

Real use so far: 2 editor commits on the paper (2026-12-10 and 11), 0 real comment threads (the thread history holds test files only).

### 1.3 Gaps

- **G-a. The private copy does not follow the paper's repository.** It was cloned once; 25 commits later it sees 10 tracked
  files as changed and 5 paths as new. The next person who saves `wlf-overview.md` in the editor commits two weeks of other
  people's changes under her own pen name. History, and any "who wrote this", is wrong from that moment.
- **G-b. Editor work reaches the paper's repository only by hand,** as "OSOS maintainer". Who wrote it, and from which
  suggestion, is lost in the public history.
- **G-c. Three private histories for one paper** (text with marks, threads, data requests), no remote, one disk.
- **G-d. Two thread types only** (comment, suggestion). A question, an error and a claim are all "a comment".
- **G-e. No way from a thread to the record store.** The checks register shows in the margin; a reviewer cannot add to it.
- **G-f. No chat, no "who wrote this paragraph", no compare of two versions, no History for reviewers.**
- **G-g. Commit times carry the second.** Fine in private; the data design asks for the day only once a pen name's work is public.

## 2. The model

### 2.1 Two repositories per paper, both Git

| | **Paper repository** (public, on `/git/`) | **Review repository** (private until reveal) |
|---|---|---|
| Holds | The text without marks, figures, the checks register, the records of the project | The text with marks, every thread, the document discussions, data requests |
| A commit is made when | A person with the role author changes the text; a suggestion is accepted; a version is named; an item is promoted | Every save and every thread action, as today |
| Author of the commit | The person's public name or the project's pen name, a no-reply address. Committer "OSOS editor" | The pen name. Nobody else reads this history |
| Remote | Forgejo, pushed | none today; a private Forgejo repository as backup once the home-connection question of the threat model is decided |
| At reveal (`tools/invite.py reveal`, after the word-list scan) | receives `.osos/threads/` : the threads whose writers said yes, dated by day | stays as the archive |

The review repository is today's private copy made honest: it follows the paper's repository (ticket G1), and the thread files
and data requests move into it (slice 2), so one paper has one private history instead of three.

An open project (not private, not blind: the Site root, a later open paper) has no review repository. Its threads are written
straight to `.osos/threads/` in its own repository, with the same file format. D-038 still holds: only signed-in, invited people
write; a reader's words go through the queue first.

**Trailers on every editor commit** (both repositories), added to what `commit_file()` writes:

```
Quiet Heron: accepted a suggestion in Chapter 5

Doc: paper/wlf-paper-5-propaganda-analysis.md
Change: edit | suggest | accept | decline | comment | raise | restore | version
Thread: s4x9q                      (when the commit belongs to one)
Suggested-by: a reviewer           (pen name only after reveal or her yes)
Made-by: person                    (an AI that edits through the editor: ai <model>; none does today)
Co-authored-by: ...                (as now)
```

`Record:` is added only when the commit creates or changes a record (promotion, 3.3), so the record core's rule stays true.

### 2.2 Where comments and suggestions live: the three candidates

| | Git notes | Forgejo issues and pull-request comments | **Files in a repository** (recommended) |
|---|---|---|---|
| Anchors to | a commit, not a sentence | a line; a line of this paper is a whole paragraph (203 lines over 400 characters in the thesis source) | a mark in the text plus the quoted words |
| Blind review | names can be pen names | needs a Forgejo account per reviewer; shows the account, the second, and is public on a public repository | pen names; private while the review is blind |
| Clone, offline, fork | not fetched by default; merging notes is a known pain; Forgejo shows them poorly | not in the clone at all: a database inside one container | come with the clone; a fork keeps them |
| One source of truth = Git | yes, awkwardly | no: a second store to keep in step | yes |
| Export | custom | API | they are the export |
| Cost | new code everywhere | a bridge both ways, forever | a file writer; the JSONL of today is nearly it |

So: threads are files. Format in slice 1: unchanged (`*.threads.jsonl`, one more field). In slice 2: one YAML file per thread,
`threads/<doc path>/<id>.yml`, in the shape of `schema/record.schema.json` (kind `comment`, which the schema has and no data uses
yet), so the same loader and checks read them. Suggestions stay as marks in the text of the review repository; the thread file
holds who, when and the decision. **Forgejo, later and one way:** a promoted, public item may be copied to an issue with a link
back, for people who live in Git. Nothing is read back from it. I would not build this before somebody asks.

### 2.3 Chat

What "record chat" should mean here: **one discussion per document, and one per section if needed.** It is a thread with no
selected words, anchored to the file or to a heading. It sits in the same files, shows in the same margin under "Discussion", and
follows the same rules. What it is not:

- **Not private messages.** Everybody invited to the document reads the discussion. The box says so before sending: "Kept in
  the project's record. Read by the author and 3 invited reviewers. Not public."
- **Not live chat that vanishes.** Nothing sent is thrown away; nothing is recorded that the writer did not send.
- **Never public before reveal.** While blind it is in the review repository only. At reveal a writer's words are published only
  with her yes, after the word-list scan (R9), with the day and not the hour.
- **The WLF data rules hold for every message:** no post text, no account name or handle, no number about one account. The
  privacy filter warns before sending and stops publication on a hit. A message that breaks the rule is removed from the current
  files by the author; it stays in the private history, one more reason that history never gets a public remote.

## 3. Raising things from the text

### 3.1 Six verbs, and what each becomes

| Verb in the menu | Thread type | Promoted by the author to | Kind in the store |
|---|---|---|---|
| Comment | `comment` | nothing; published with the review at reveal | `comment` |
| Suggest a change | `suggestion` (a mark in the text) | a commit in the paper repository when accepted | none: it is a change |
| Ask a question | `question` | a question record of the project, `wlf-propaganda/Q-…`, link `asks-about` | `question` |
| Report an error | `error` | an entry in the paper's checks register, kind `possible-error` | check (today `study/checks.yml`) |
| Mark a claim | `claim`: "this sentence needs evidence" | an entry in the checks register, kind `proof-needed`, with the reviewer's "how would you test it" | check; later a `claim` record (140 exist) with `about` |
| Propose an idea | `idea` | an idea record, status proposed, with `addresses` to the question or problem it answers | `idea` |

No new kind is needed. "Error" and "claim" already have a home that is in the paper's Git, is shown on the study page and is
shown in the editor's margin: the checks register. A claim here means a sentence of the paper that needs evidence; its check
entry says what would settle it and, once settled, links the run or source that did.

**"Make a proposal" is not in the menu.** A proposal in this store is a costed plan (4 exist, with status and budget). It does
not start from four selected words. It starts as an idea; the idea becomes a proposal on the existing path. On "proposals with
claims": I read it as "a proposal names the claims it rests on", which the links `supports` and `addresses` already carry. Q4.

### 3.2 The anchor

`{doc, mark id, quote (up to 600 characters), before, after (40 each), paragraph (its first words, as the checks register does),
commit}`. The mark in the text is the anchor while it exists and moves with every edit. `commit` is the review repository's
commit at creation, so "show the text as it was when this was raised" is one `git show`. If the mark is gone, the quote is
searched; if that fails the item goes to a list "Lost its place (2)" at the top of the margin and is never dropped. A promoted
record stores `doc`, `paragraph` and `quote`, not the private commit.

### 3.3 Promotion: the one step from private to public

A reviewer's item is private. The author (later: a facilitator) reads it and chooses **Publish as a question** (or error, claim,
idea), edits the title, and confirms. Then: the word-list scan runs; the record core makes the record (`Record:`, `Change:
create`, `Made-by: person`, `Suggested-by: a reviewer`, author date = the day); the thread gets `record: wlf-propaganda/Q-004` and
its card shows a link. An author's own item can be raised public directly. This keeps D-038: nothing a person writes is public
before a person has read it.

### 3.4 Where items show

The editor margin shows every item the person may see, typed, beside its paragraph, with the open checks of the register as now.
The project page shows totals only while blind ("Review: 7 open, 4 answered, 2 accepted"). Problems, Ideas and the Explorer show
only promoted records, like any other record of that kind (PAGE-MAP rule 1: no special page). The paper's study page shows
promoted errors and claims in the checks list that exists. `/git/` shows the commits with trailers, and the thread files after reveal.

### 3.5 Lifecycle

Open, then answered (a reply by someone else), then accepted, declined with a reason, or closed. The starter may withdraw
her item at any time and may say once "this does not answer it", which opens it again.

| Type | Ends as | Who may end it |
|---|---|---|
| comment | closed | an author. Not the reviewer who started it (enforced today: "Only the author can resolve a comment") |
| suggestion | accepted, declined with a reason | an author; never her own suggestion alone once a second author exists (today: any author) |
| question | answered, then closed | answered by anyone invited; closed by an author or facilitator; the asker may reopen once |
| error, claim | settled (fixed, or shown right, with the commit or run that shows it), or declined with a reason | an author; a claim about the author's own analysis is better closed by a facilitator (Q5) |
| idea | accepted, declined, moved | an author; after promotion, the record's own status rules (an AI cannot set accepted) |

The role "facilitator" does not exist (`auth.py` has author and reviewer). Until it does, the author decides, and the thread
shows who decided and why.

## 4. "A better editor for GitHub"

| From GitHub | Here | The word a researcher sees |
|---|---|---|
| Commit | every save | "Saved" · in History: "Quiet Heron changed 2 sentences, Tuesday" |
| Commit hash | kept, shown only behind "Details for Git users" | a date and a name |
| Tag, release | named version (exists: "Save version") | "Version: sent to the supervisor" |
| Diff | "What changed" (exists per save); compare any two versions (new) | "Compare" |
| Blame | per paragraph: who last changed it, when, in which save, from which suggestion | "Who wrote this" |
| Issue | question, error, claim, idea raised from the text | "Raise" |
| Pull-request review, suggested change | suggestion, accept, decline with reason (exists) | "Suggest a change" |
| Branch | a draft of the whole document that does not touch the main text | "Try a different draft" |
| Merge | take the draft, or parts of it, into the text | "Use this draft" |
| Fork | a copy of the paper as a new project | "Start your own copy" |
| Push, pull, rebase, HEAD, staging | automatic or absent | never shown |

**Versions.** The site's Versions pages have two kinds: a *release* (a page as it was live) and an *experiment* (a variant
waiting for approval). They fit a document: a named version is a release; a draft (branch) is an experiment the author accepts
or rejects. Slice 3 lists a paper's versions and drafts under `/versions/` and reuses its compare view if the word comparison
fits Markdown (not read; the builder checks first). **"Who wrote this" needs G1 first:** today's private history would name the
wrong person for every file touched outside the editor.

## 5. Screens

### 5.1 The margin with typed items, 1366

```
+ WLF paper › Chapter 5 · you are Quiet Heron (reviewer) ········ Saved · History · Discussion (3) · More +
| Chapters      | 5.57  Each user is assigned a group by counting their use of   | ALL 9 · Questions 2 · Errors 1 · Claims 3 |
| 4 Dataset  3  |       labelled hashtags. An affiliation is ignored if the user |-------------------------------------------|
| 5 Analysis 9 <|       used its hashtags [fewer than 5 times].                  | ? QUESTION · Open            Quiet Heron  |
| 6 Persuasion  |                                                                |   Is 5 a count per week or in all?        |
|               | 5.58  ~~catalyzed~~ was followed by a rise in new accounts.    |   [Reply]                                 |
| Lost its      |                                                                | ~ SUGGESTION · Accepted      Quiet Heron  |
| place (1)     | 5.61  Most of the first posts with the slogan came from        |   "catalyzed" becomes "was followed by"   |
|               |       [one network].                                           | ! CLAIM · Open check, proof needed        |
| Since your    |                                                                |   What would show it is one network?      |
| last visit:   | 5.63  The share fell to [0.75%] in the second period.          |   Public check: slogan-network  [Answer]  |
| 2 answered    |                                                                | x ERROR · Answered           Amber Lynx   |
| 1 accepted    |                                                                |   Table 5.4 says 7.5%.  Author: fixed, see|
|               |                                                                |   the save of 14 Dec  [What changed]      |
+---------------+----------------------------------------------------------------+-------------------------------------------+
  Private to the author and the invited reviewers. Nothing is published without your yes.
```

Each type has a sign, a word and a colour; the word is always there, so colour is never the only signal.

### 5.2 The Raise menu on a selection

```
1366: a bar above the selected words                       375: the bottom strip, then a sheet
  used its hashtags [fewer than 5 times].                  +-----------------------------------+
        +---------------------------------------------+    | "fewer than 5 times"              |
        | Comment | Suggest a change | Raise v        |    | [ Comment ] [ Suggest ] [ Raise ] |
        +----------------------+----------------------+    +-----------------------------------+
                               | ? Ask a question     |    after Raise, then "This needs evidence":
                               | x Report an error    |    +-----------------------------------+
                               | ! This needs evidence|    | ! "fewer than 5 times"            |
                               | * Propose an idea    |    | Why? [                          ] |
                               +----------------------+    | What would show it? [           ] |
  then one box, the same for all types:                    | Seen by the author and reviewers. |
  | ! This needs evidence: "fewer than 5 times"       |    | Not public.        [Cancel] [Send]|
  | Why? [                ] What would show it? [   ] |    +-----------------------------------+
  | Seen by the author and reviewers. Not public.  [Cancel] [Send]
```

Comment and Suggest stay one tap, as now. The four rarer verbs are one tap further. Enter sends, Escape closes.

### 5.3 History and "Who wrote this" (1366; at 375 the list is the screen and a tap on a save opens what changed)

```
+ Chapter 5 · History ··························· Back to writing +    "Who wrote this" on: a name beside each paragraph
| VERSIONS                | 14 Dec, Tuesday · the author          |    | the author  14 Dec | 5.58 was followed by a rise...
| * sent to the supervisor| accepted a suggestion by a reviewer   |    | Quiet Heron via    | 5.57 Each user is assigned a
|   15 Dec                |---------------------------------------|    |  the author 12 Dec |      group by counting...
| SAVES                   | 5.58  - catalyzed a rise              |    | before the editor  | 5.56 The goal of this analysis
| 14 Dec  the author      |       + was followed by a rise        |    tap a name: opens that save
|   accepted a suggestion | From: suggestion by Quiet Heron       |
| 13 Dec  Quiet Heron     | [Open the thread]                     |
|   1 question, 1 claim   | [Restore this version] [Compare with  |
| 11 Dec  outside the     |  now]          Details for Git users  |
|   editor: 4 files       |                                       |
| [ ] Who wrote this      |                                       |
+-------------------------+---------------------------------------+
```

Reviewers get History too, with pen names, limited to the documents they are invited to.

### 5.4 A thread, and the document discussion

```
1366 (margin card, open)                                   375 (sheet from the bottom)
+---------------------------------------------+            +-----------------------------------+
| ? QUESTION · Answered   5.57  [show in text]|            | ? QUESTION · Answered        5.57 |
| "fewer than 5 times"                        |            | "fewer than 5 times"              |
| Quiet Heron · 13 Dec                        |            | Quiet Heron · 13 Dec              |
|   Is 5 a count per week or in all?          |            |  Is 5 a count per week or in all? |
| The author · 14 Dec    In all, see 5.86.    |            | The author · 14 Dec               |
| [Reply                               ]      |            |  In all, see 5.86.                |
| Quiet Heron sees: [This answers it] [It does not]         | [Reply                      ] Send|
| The author sees:  [Close] [Publish as a question...]      | [This answers it] [It does not]   |
| As it was when raised · Not public          |            +-----------------------------------+
+---------------------------------------------+
+ Discussion: Chapter 5 ············· kept in the project's record · read by the author and 3 reviewers · not public +
| Amber Lynx · 12 Dec   The chapter mixes two periods in 5.3 and 5.4; should the tables be split?                    |
| The author · 13 Dec   Yes. I will split them after the count is done.                    [Turn into a question]    |
| [Write to everyone in this document                                                                    ] [Send]    |
```

Farsi: the margin moves to the left and each message takes its own direction (the editor already sets direction per block).

## 6. Where I push back, the slices, the tickets

### 6.1 Push back

1. **"Everything in the paper's Git" is right as a rule and wrong for the public repository today.** A reviewer's words there
   break the blind review, D-038 and the promise in her invite. Two repositories, both Git, is the honest form.
2. **No Forgejo bridge.** The reviewers design said so this morning: two stores to keep in step, accounts, public by default.
3. **Chat is the part most likely to be misread.** Live chat and private messages are a product of their own and a privacy
   problem in a blind project. A recorded discussion per document gives the record that was asked for.
4. **Six verbs fit only as two plus a menu.** Six buttons over a selection on a phone is too many controls.
5. **Drafts (branches) wait** until two co-authors want different versions of a chapter at once. Named versions cover one author.
6. **The editor has had no real user** (2 real commits, 0 real threads). Slice 1 starts by making its history true, not by
   adding surface. The week of the author writing in it (R1) still comes before any invite.
7. **Nothing raised by a reviewer reaches Problems or Ideas by itself.** Promotion is a person reading it.

### 6.2 Slices and tickets

**Slice 1** is G1 to G3 (two days) plus G4 (half a day): nothing public changes, no new store, no new kind. **Slice 2** is G5 to
G9, about a week. **Slice 3** is G10 and: threads exported to `.osos/threads/` at reveal, open projects writing threads to their
own repository, a `claim` record per settled claim, the facilitator role, the one-way Forgejo copy only if asked for.

| # | Ticket | Size | Done when |
|---|---|---|---|
| G1 | **The private history follows the paper's repository.** Before an editor commit on a private root: flush pending work; if the paper's repository HEAD is not yet in the private history, record it as one commit "Changed outside the editor: N files" (author "Outside the editor", second parent = that HEAD), then commit the person's file. Same on start. A test with a change made outside between two editor saves | M | After the test the person's commit holds only her change; `git log` of the private history contains the paper's commits; the 10 drifted files of today are absorbed by one such commit |
| G2 | **Trailers.** `commit_file()` and `Threads.write()` add `Doc:`, `Change:`, `Thread:`, `Made-by: person`; committer "OSOS editor"; History hides the trailer block as it hides `File:` | S | A unit test reads the trailers of a save, a comment, an accept, a restore, a named version |
| G3 | **Typed threads and the Raise menu.** Field `type` on a comment thread: comment, question, error, claim, idea (old threads read as comment). Server checks the word and the states of 3.5. Selection bar: Comment, Suggest, Raise with four entries; one box with a second optional line for error and claim. Margin: sign, word, colour, filter chips with counts, "Lost its place". 375 and 1366, English and Farsi direction | M | Browser test: each type raised, shown, answered, closed by the author; a reviewer cannot close; phone sheet has no sideways scroll |
| G4 | **Promote by command.** `tools/raise.py list` and `promote <root> <doc> <thread> [--title T]`: dry run prints the diff; with `--write` runs the word-list scan, then for question and idea calls the record core (`core.new`, scope = the project of the root, `Suggested-by: a reviewer`, day-only author date), for error and claim appends an entry to the root's checks file with `paper: {file, anchor}`; writes `record:` or `check:` back to the thread | S to M | A promoted test question appears in `records.py dump`; a promoted claim shows as an open check in the margin; a planted private word stops it |
| G5 | Text commits to the paper's repository: on an author's save, an accept, a named version, build the file without marks (`review.strip`) and commit it there with the trailers, without touching the folder; push to `forge` | M | The paper's `git log` shows the author's pen name and `Suggested-by`; the hooks never fire; the site build is unchanged |
| G6 | One review repository per paper; one YAML file per thread in the record shape; `records check` reads them; migration of the JSONL | M | Old threads load; the loader reports no new disagreement |
| G7 | Document discussion: a thread with no selection per document and per heading; the notice line; "Turn into a question" | S to M | Browser test at both widths |
| G8 | History for reviewers; "Who wrote this" from `git blame` per paragraph with pen names; link from a save to its thread | M | Blame on the G1 test file names the right person for each paragraph |
| G9 | Publish button in a thread (calls G4); totals on the project page from a generated JSON with counts only | S | No thread text leaves the review repository in the build output (grep test) |
| G10 | Compare two versions; papers under `/versions/`; drafts as branches with "Use this draft" | L | after slice 2, on the author's word |

Order: G1, G2, G3, then G4. G5 waits for the author's answer to Q2. G6 should follow B1 of the data design (one file per
record), so the thread files are written once in the final shape.

### 6.3 Questions for the author

- **Q1. Chat.** Did you mean (a) a recorded discussion among the people of a document, as designed here; (b) the record of your
  own conversations with the AI that wrote parts of the text (an instructions log exists for the site, not for the paper); or
  (c) live chat? I designed (a). (b) is a different and smaller job: a `Made-by: ai` commit links to the instruction behind it.
- **Q2. May the editor commit your own text changes to the public paper repository by itself,** within minutes, under the
  project's pen name? Or only when you name a version? The first is "every save is a commit"; the second keeps drafts private.
- **Q3. Before reveal, how is a reviewer credited in the public history:** "a reviewer" (my proposal) or her pen name?
- **Q4. "Proposals (with claims?)":** is my reading right, that a proposal names the claims it rests on, and that marking a claim
  means "this sentence needs evidence"?
- **Q5. Who is the facilitator** who may close a claim about your own analysis: a named person, or nobody yet?
- **Q6. Forgejo issues:** do you want a copy of public questions there at all, or is the site enough?
