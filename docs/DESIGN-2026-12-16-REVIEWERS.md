# Invited researchers first: reviewing the WLF paper, sharing ideas, asking the data

By claude-fable-5-2 (AI), UX and system designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.
It answers the author's priority of 2026-12-16 and three additions of the same day (the first slice does not wait for code; ideas
need an Obsidian-like workspace with the five categories; what do reviewers actually see; D-042, the paper is written on the platform).

Read for this: `docs/DESIGN-2026-12-12-CONTRIBUTE.md` (0, 6, 9, 10), D-038, D-039, Q-008, `docs/THREAT-MODEL.md`, `docs/COLLAB-UX.md`,
`docs/REVIEW-COLLAB-STAGE2.md`, `docs/DESIGN-2026-12-12-WORKSPACE.md`, the WLF repository (README, `paper/`, `study/`, `latex/`,
`paper/research/method-evidence.md`), `tools/study.py`, `tools/invite.py`, `tools/chipin.py`, `editor/config.json`.
Not done: I did not open the editor or the workspace in a browser today, and did not read X's or Zenodo's pages myself (the
coordinator's facts are used as given). Sizes: **S** up to half a day, **M** one to two days, **L** more.

## 0. The answer on one page

1. **Reviewers see a document, not Git.** The paper as a readable page; select a sentence to comment; "Suggest a change" shows as
   struck-through and added text; the author accepts or rejects. This exists: the OSOS editor at `/edit/` (comments, replies,
   suggestions, history, personal invite links, pseudonyms, threads kept in a private folder). "WLF paper" is already set up in it as
   a private, blind project. The words branch, commit and pull request never appear. No Forgejo account in the first slice.
2. **Do not build the bridge "suggestion becomes a pull request, comment becomes an issue".** The editor already saves to Git. A
   second copy of each comment on Forgejo is two stores to keep in step. Forgejo is for the code, later, and for a reviewer who asks for Git.
3. **Ideas: grow the Explorer workspace, not Quartz.** `/explore/` already has the navigator, Find a note (Ctrl K), the local graph,
   the full graph, "Linked here" and "Outgoing links", and previews. Missing: `[[links]]` in the text, editing in place, tags, the
   category filter and colour. Move records to one Markdown file each with frontmatter, so the editor can edit a note and a
   contributor can open the same folder in Obsidian or VS Code. (section 5)
4. **Data in three tiers.** Public totals with the 10-and-5 rule; a small reviewer tier on Zenodo (Post IDs, restricted, later);
   everything else stays on the author's machine, and a reviewer checks a claim by asking a question that the author runs. (section 3)
5. **Invite-only does not remove the home-connection problem.** It makes it smaller for strangers and new for reviewers: their
   address and their words now sit on a machine at the author's home. (section 4)
6. **The first slice** (section 7): one invite link, the paper to read and comment, the register of open checks beside it, the
   ideas workspace with replies for invited people, and a form to ask the data. Sendable within days once four author steps are done.
7. **One thing found today that must be fixed before any invite:** `latex/sections/tweets.tex` in the public WLF repository holds
   20 quoted posts with their translation, date, follower count and group. The release policy says this is never published. (6.1)

## 1. What a reviewer does, start to end

| Step | What she does | Where | Exists today |
|---|---|---|---|
| 1 Invite | Gets a personal link and a one-page letter: what to read, the one question we ask her, what stays private, what not to write. The letter tells her the animal name she appears under | `tools/invite.py guest --role reviewer --roots "WLF paper"` | Yes. The letter is not written (R2) |
| 2 Read | Opens the link. The paper by chapter; beside each paragraph the open checks that touch it ("How many posts were analysed is not known yet") | The editor, read view | The editor yes; checks beside the text no (R3) |
| 2b Write (co-authors) | An invited co-author has the role author and types in the text with the author, live | The editor | Yes |
| 3 Comment | Selects a sentence, writes, sends. No Save, no paragraph number | The editor | Yes |
| 4 Propose a change | Switches to "Suggest", edits the sentence; old text struck through, new text marked with her name | The editor | Yes |
| 5 Raise an idea or discuss one | Opens Ideas from the same link; reads a note, its links and its discussion; replies or adds a note | `/explore/` with invited replies | Replies exist on the preview; one link for both does not (R4) |
| 6 Ask the data | "Ask the data" on the data card: the claim, the table she wants, optionally a program | A form in the editor project (a Markdown file per request) | No (R5) |
| 7 Run code | Later. Runs the public part (totals to figures) on her own machine; sends a program for the private part | The repository, a made-up sample with the real column names | No. Waits for the code (section 3.4) |
| 8 See what happened | Each of her threads shows: Open, Answered, Accepted, Declined with a reason. One line on opening: "Since your last visit: 2 answered, 1 accepted" | The editor | Threads and resolve yes; states and the line partly (R6) |
| 9 Credit | Chooses once: named in the acknowledgements, named under her pen name, or not named. Authorship is a separate rule, written in the letter (below) | `study/reviewers.yml`, public only with her written yes | No (R7) |

**Which text she reads.** The Markdown chapters (`paper/wlf-paper-*.md`), which become the paper (section 2). The checks register
still points at the LaTeX; R3 and R8 move it over.

**Line comments on the LaTeX.** The thesis LaTeX has 203 lines longer than 400 characters: a "line" is a whole paragraph. So a
comment on a sentence in the read view is finer than a comment on a line of the source. I did not design line comments on Forgejo.

**Credit and authorship, stated before she starts.** Commenting earns a line in the acknowledgements. Authorship needs a
contribution to the analysis or the writing that the author and she agree on in writing, by the usual roles (CRediT). Without this
sentence in the letter, "contribute to my paper" will be read as an offer of authorship by some and as free labour by others.

### Screen 1: the paper for a reviewer

```
+ WLF paper · Chapter 5 · you are Quiet Heron (reviewer) · Read | Suggest ---------------- Ideas · Data · Help +
| Chapters      | 5.57  Each user is assigned a group by counting their use of       | CHECKS HERE (2 open)     |
| 1 Introduction|       labelled hashtags. An affiliation is ignored if the user     | Proof needed             |
| 4 Dataset  3  |       used its hashtags [fewer than 5 times].                      |  Some users are in the   |
| 5 Analysis 7 <|              ^ selected: [Comment] [Suggest a change]              |  wrong group. How would  |
| 6 Persuasion  |                                                                    |  you test it?  [Answer]  |
| 7 Discussion  | 5.58  ~~catalyzed~~ {++was followed by++} a rise in new accounts   | COMMENTS                 |
|               |       suggested by Quiet Heron, 2 days ago                         |  Quiet Heron: is 5 a     |
| Since your    |                                                                    |  count per week or in    |
| last visit:   |                                                                    |  all? · Open             |
| 2 answered    |                                                                    |  The author: in all,     |
| 1 accepted    |                                                                    |  see 5.86 · Answered     |
+---------------+--------------------------------------------------------------------+--------------------------+
  Your comments are private to the author and the invited reviewers. Nothing is published without your yes.
```

## 2. The paper is written here (D-042): which editor, which source, how the thesis gets in

The author decided on 2026-12-16: "we write in our platform", no Overleaf. D-042 says OSOS has no writing editor for papers yet.
That is not quite so, and it changes the plan: an editor was built here on 2026-12-10 and 11 and is running (`editor/`, at
`/edit/`). The editor project (`site/projects/collaborative-editor/`, question Q-002) compared four outside editors and left the
choice open; it does not list ours as a candidate.

| | Fidus Writer | Overleaf CE | Docmost, Nextcloud | The OSOS editor (`editor/`) |
|---|---|---|---|---|
| Comments, suggestions as track changes | Yes; the reviewer test was not completed | No (paid edition) | Comments; no suggestions | Yes: threads, reply, resolve, accept, reject (CriticMarkup) |
| Git underneath | No | No (paid edition) | No | Yes: every save is a commit; private projects commit to a private history |
| Two people typing | Yes | Yes | Yes | Yes (the stage 2 review found seven faults; fixed and re-checked 2026-12-11) |
| Invite links, pen names, blind review | No | No | No | Yes |
| Citations, formulas, export to a journal | Yes | Yes (LaTeX) | No | A reference file is wired in; the rest is not tested (R18, R19) |

**Recommendation: close Q-002 with the OSOS editor.** It is the only one of the five with comments, suggestions and Git together,
and it is the only one already joined to the invites and the private review folder. The risk is that it is four days old and has
been used by nobody but its builder: R1 (a rehearsal) and one real week of the author writing in it come before any reviewer.
If that week goes badly, the fallback is Fidus Writer with a Git bridge (deliverable D5 of the editor project), which costs weeks.

**Who does what.** The author and invited co-authors have the role *author*: they type in the text, together, live. Reviewers
have the role *reviewer*: they comment and suggest, and an author accepts or rejects. Both roles exist in `tools/invite.py`.

**Source: Markdown (MyST), not LaTeX.** The site, the paragraph numbers, the checks, the print page and the editor all stand on
the Markdown chapters. A rich-text view with track changes on LaTeX source is what Overleaf sells and nobody offers open; building
it is not small. LaTeX is made at the end, as an export for the journal.

**How the thesis gets in.** It is in already: `paper/wlf-paper-*.md` was converted from the LaTeX. But the checks register says
"where they disagree, the LaTeX wins", and the conversion lost at least one thing (a commented-out filter). So: one reconciliation,
chapter by chapter, of the Markdown against `latex/sections/*.tex` (R8); after it the Markdown is the paper, the LaTeX folder is
frozen as "thesis, 2023", and each check gets a paragraph number beside its LaTeX place (R3). The writing history made in
Overleaf with the supervisor is not in Git and stays out unless the author adds it after a privacy scan.

**What I am least sure of:** export. A journal wants LaTeX or a PDF with Persian text set correctly; the thesis needed XeLaTeX
with Persian fonts and "is not yet verified to compile". R19 tries the export on chapter 5 early, so a bad surprise comes now.

## 3. Data in tiers

### 3.1 Public (anyone; in the repository and on Zenodo, open)

| File | What exactly | Rule |
|---|---|---|
| Posts per day | One number per day for the analysed set, and accounts created per month | Totals only |
| Group sizes | Accounts per group, for the two periods, with shares | Headline totals exact (ANSWERS 2026-12-12, Q1) |
| Hashtag labels | The few hundred hashtags with their label (the scheme of chapter 5) | Hashtags, not accounts. Leave out a hashtag used by fewer than 10 accounts, and any that names a private person (the author reads the list once) |
| Hashtag use | Distinct accounts using each labelled hashtag, per group, per week | Cells below 10 left out; the rest rounded to 5 |
| Phrase series | For each group and week, the top phrases with the number of distinct accounts | Same rule; weekly only; no phrase containing a handle or a private person's name |
| A made-up sample | A few thousand invented rows with the real column names | Says "invented" in the file name and the first line |

One grain per table: publishing the same count by day and by week lets a reader subtract and uncover a small cell. Every file names
the run that made it (`study/runs/`), the code version and a checksum. **None of these files can be made until the code is in the
repository and the author knows how many posts were analysed.** Until then the public tier is the figures of the thesis.

### 3.2 Reviewer tier (Zenodo, restricted record; the author approves each request)

Post IDs of the analysed set, and nothing else at first. Conditions on the request form: named person and institution, the purpose
(review or validation of this study), agreement to X's terms, no sharing onward, no attempt to identify anyone, delete after the review.
**Not in this tier: which account is in which group.** A list that marks accounts as "Islamic Republic" or "monarchist" is a list of
people's political positions; it stays on the author's machine. What this tier is worth should not be oversold: fetching the posts
back from IDs now costs money at X, and deleted posts and accounts do not come back. For most reviewers 3.3 is the real way to check.

### 3.3 On the author's machine only, and how a claim is still checked

Post text, account names and IDs, the group of each account, every number about one account. A reviewer checks a claim like this:

1. She fills "Ask the data": which claim or check it is about, the table she wants (rows, columns), and optionally a program
   written against the made-up sample.
2. The author reads it. A program is run in a container with no network and the data mounted read-only. An AI may help read the
   program; a person decides.
3. The output passes the same rule as 3.1 (no text, no account, cells of 10 or more, rounded). The author also checks it against
   what was released before, so that two answers cannot be subtracted into a small group.
4. The question, the program, the output and the run record are published together, or the request is declined with a reason from
   a short list (would show a small group; would show text or an account; outside the study; too costly to run).

By hand at first: about one request a week is what one person can do. No service is built until that hurts.

### 3.4 Screen 2: the data card (the existing dataset card of the study page, plus two rows and the form)

```
THE DATA                                                                        AI draft · the author has not checked it
 About 1 billion posts by about 465,000 accounts were COLLECTED.   How many were ANALYSED: not known yet (the author is counting).
 IN IT        post text · date · hashtags · the account that posted · the account's creation date
 NOT IN IT    likes · reposts · follower lists · anything after April 2023 · any human label on a post
 HOW FOUND    three Persian phrases, one of them a partisan slogan; the first search terms are lost (check: search terms)
 WHO CAN SEE  Anyone: totals by group and week, never below 10 accounts         [not released yet: waits for the code]
              Invited reviewers: Post IDs, on request, under conditions         [not set up yet]
              Only the author: text, accounts, the group of each account
 [ Ask the data ]  Which claim? [ misplaced users v ]  The table you want: [ per group: share of users whose top hashtag ... ]
                   A program (optional): [ attach ]     The author answers within [ N ] days. The answer is published as totals.
 ASKED SO FAR  0 asked · 0 answered · 0 declined
```

"In it" must be filled by the author from the real columns; the row above is my reading of chapter 4 and may be wrong. The
appendix of the thesis prints a follower count beside each quoted post while the card says follower counts were not collected: one
of the two is wrong, and it belongs in the checks register.

## 4. Identity and safety

**For the reviewer.** She appears under a random animal name to everyone, the author included, unless she chooses otherwise (the
blind setting that exists; only the local command line knows who is who). Her comments stay in the private review folder. Nothing
she writes becomes public without her yes; what is published carries the day of publication, not the hour she wrote. This keeps the
rule of D-038: nothing a person writes is public before a person has read it. Forgejo issues on a public repository would break
that rule, which is one more reason not to use them for review.

**For the author.** The invite itself is the largest new risk. A researcher who is asked to review will want to know who is
asking; an invite sent from a personal or university address ties the pseudonym to a name in someone else's inbox, for good. So per
reviewer the author decides one of two: she knows who I am (then the letter says "never write my name, city or university on the
platform", and R9 scans comments for the private word list before anything is published), or she does not (then the invite goes
from an address made for the pseudonym, and she must judge the work without knowing the person; expect some to say no).

**The home connection (threat model 3.1). What invite-only changes:**

| | Public site today | With invited reviewers |
|---|---|---|
| The site's name points at the home address | Yes | Yes, unchanged |
| Strangers can write | No | No, unchanged |
| A sign-in reachable from the internet at home | The editor link exists | Now used by real people: the invite links are the keys |
| What the home machine learns | Readers' addresses, if the web server logs them (not examined) | Also which reviewer came from which address and when, tied to a known person |
| What is lost with the one disk | The site (rebuildable) | The reviewers' comments, which cannot be rebuilt |

So invite-only does not make the home connection acceptable by itself. Still needed, all of them before the first invite:
(1) the author's written choice in the threat model: move `/edit/` and the Git host to a rented machine, or accept the home for this
step; (2) the web server keeps no address for `/edit/` (read the configuration and one day of logs); (3) a daily encrypted backup that
leaves the machine and includes the review folder; (4) the letter tells the reviewer where the service runs and that a VPN or Tor
Browser hides her address from it. Before a reviewer who has family in Iran, or more than about five reviewers: off the home
connection, no exception. Many people who study Persian-language propaganda are in exactly that group.

Not needed for this step, though D-038 lists them for open writing: flood limits, report and removal, the public monthly count, a
Farsi privacy text read by a native speaker (unless a reviewer wants to write in Farsi).

## 5. Ideas as notes: an Obsidian-like workspace

**What the author asked for, against what exists (`/explore/`, built 2026-12-12 on the preview, D-041):**

| Wanted | Explorer today | To add |
|---|---|---|
| Each idea a note | A record opens as a note | Notes as files (below) |
| `[[links]]` between notes | Links are typed fields in YAML | Parse `[[I-048]]` in the text into links (R12) |
| Backlinks panel | "Linked here", by link word | Nothing |
| Local graph and full graph | Both; depth 1 or 2 | Colour by category |
| Quick switcher | Find a note, Ctrl K, arrows, Enter | Nothing |
| Editing in place | No | "Edit" on a note opens the editor on its file (R13) |
| Tags | Chips for area and infrastructure | `tags` in frontmatter, shown as chips, searchable (R12) |
| Five categories | "Ideas by area" tree, already data (`site/map/areas.yml`) | A category filter in the navigator and the graph; `workspace.graph.color: area` (R11, a one-word switch exists) |

**Tools read today (pages fetched 2026-12-16):**

| Tool | What its own pages say | Fit |
|---|---|---|
| Quartz 5.5.0 | "A fast, batteries-included static-site generator"; Obsidian compatibility, wikilinks, backlinks, graph view (local by default, global by a button), full-text search on Ctrl K over titles, content and tags, popover previews. Needs Node 22. Content is written in a folder and published; no editing in the browser. One `locale` setting per site | Gives reading, not writing. It would be a second site with a second graph, without our kinds, link words, states, discussions or Farsi side by side |
| Obsidian + Git plugin | The plugin commits, pulls and pushes on a schedule, with history and diff views; MIT. On phones "highly unstable" by its author's words. Obsidian is free for any use; its licence page claims rights in the code (not open source). Properties are YAML at the top of the file; no nested properties; links in properties must be in quotes | Good for a contributor who works on her own machine. Not a platform |
| Foam | "A personal knowledge management system built on Visual Studio Code and GitHub": wikilinks, backlinks, graph, tags | The open-source way to work locally on the same files |
| Logseq | Markdown or Org files; a database version in beta where "data loss is possible"; AGPL | An outliner of blocks; does not match one record per file |

The workspace of D-041 is kept as it is; nothing below redesigns it. What is added is writing, sharing and discussion for invited people.

**Recommendation: one Markdown file per record, the Explorer as the web workspace, the OSOS editor to edit a note, Obsidian or Foam
as an optional local way in.** Reason: the Explorer already does five of the eight things and knows what Obsidian does not (kinds,
typed links, states, who raised it, discussions, two languages). What it lacks is editing, and editing needs files; with files the
editor that exists becomes the note editor, and Obsidian compatibility comes for free. Adopting Quartz would replace the part that
works and still leave writing unsolved.

**The file.** `site/notes/I-048.md`. The id is the file name so links never break on a retitle; the title is an alias so a switcher
finds it. The price: Obsidian's own graph labels notes by id.

```
---
id: I-048
kind: idea
state: proposed
date: 2023-03-30
title: "A wiki joined with Git, questions and discussions"
aliases: ["A wiki joined with Git, questions and discussions"]
category: platform
tags: [writing, git]
by: maintainer
came_from: []
part_of: ["[[software]]", "[[forum]]"]
---
An open writing platform, like a wiki joined with Git, where each text has questions and discussions. Relates to [[I-003]] ...
```

**What moving costs.** Today: 126 records in `site/decisions.md` (56 ideas), wording in `site/map/ideas.yml`, links in
`site/map/graph.yml`; eleven tools and tests read `decisions.md`; the Farsi file `decisions.po` has 1,583 entries.
The cheap path keeps all of that working: a script splits the records into files, and `decisions.md` becomes a **generated** page
built from them in the same format. The check is that the generated file equals today's file byte for byte. Then the tools, the
anchors (`#i-048`) and the Farsi entries (keyed by the sentence, which does not change) keep working untouched, and each tool can
move to reading the notes later, one at a time. `ideas.yml` folds into the frontmatter in a second step. Size: M for the split and
the generator, S for each later tool. All 126 records move, not only ideas: one store, one check.

### Screen 3: an idea note

```
+ <  >  Find a note (Ctrl K)        Notes | Graph view        Category: [All v]                Paper · Data +
| CATEGORIES        | I-048 · Idea · Proposed · The platform                  [Edit] | LOCAL GRAPH   depth 1|2 |
| > Education     6 | A wiki joined with Git, questions and discussions            |      (I-003)             |
| > Open science 11 | raised by the author, 2023-03-30   #writing #git             |   (I-012)--(I-048)--(osos)|
| v The platform 19 |                                                              |      (I-002)  colour =   |
|     I-002 ...     | An open writing platform, like a wiki joined with Git,       |               category   |
|   > I-048 ...     | where each text has questions and discussions.               | LINKED HERE (4)          |
| > Digital dem. 12 | Relates to [[I-003]], [[I-012]].                             |  led to: I-002, I-003    |
| > Comp. propag. 8 |                                                              | OUTGOING (3)             |
|                   | DISCUSSION (2)                                               |                          |
| + New note        |  Quiet Heron: Where would this fail? ...        [Reply]      |                          |
+-------------------+--------------------------------------------------------------+--------------------------+
```

(The counts are invented.) A reviewer's reply or new note waits for the author before others see it, as in the editor.

## 6. What blocks this

### 6.1 Only the author can do, in this order

| # | What | Why first |
|---|---|---|
| A1 | Decide on the quoted posts: `latex/sections/tweets.tex` (20 posts, public on the Git host today) and Appendix D of the Markdown paper. Remove, paraphrase or keep; if removed, the Git history needs rewriting too | It contradicts the release policy in public now, and a reviewer will be sent to this repository |
| A2 | Threat model: the home-connection choice of section 4 in writing, and sign it. Give a place and a key for the backup | Without it the reviewers' words sit on one disk at home |
| A3 | Choose the first reviewer and, for that person, whether she knows who you are. Agree to the letter (R2), with the credit and authorship sentence | The invite cannot be taken back |
| A4 | Write one real section of the paper in the OSOS editor for a few days, and say what is missing | D-042 rests on an editor no person has used yet |
| A5 | Read `study/checks.yml` and the dataset card once and correct them; both say "the author has not checked" | It is the first thing a reviewer reads |
| A6 | Count the posts that were analysed | The first question any reviewer asks; not needed to send the invite |
| A7 | Add the code after a privacy scan | Opens 3.1, 3.4 and step 7; not needed for the first slice |
| A8 | Ask whoever is responsible (the university of the thesis, a lawyer or an ethics board) whether Post IDs from a scraped collection may be shared under conditions | Needed only for the reviewer tier, 3.2 |

### 6.2 Can be built now

| # | Ticket | Size | Slice |
|---|---|---|---|
| R1 | Rehearse the editor as a reviewer on a scratch chapter, desktop and phone: comment, suggest, accept, history; list what breaks | S | 1 |
| R2 | The invite letter and a one-page "How to review" (what to read, what is private, what not to write, credit) | S | 1 |
| R3 | Checks beside the text: a paragraph number on each check, the open checks shown in the editor's margin, "Answer" starts a comment there | M | 1 |
| R4 | One invite link opens the paper, the ideas workspace with replies, and the data card (today two invite tools, `invite.py` and `chipin.py`) | M | 1 |
| R5 | "Ask the data": the form, one file per request in the private project, and the public page of answered requests | S | 1 |
| R6 | Thread states (Open, Answered, Accepted, Declined with reason) and "Since your last visit" | S to M | 1 |
| R9 | Scan of reviewer comments against the private word list before publication | S | 1 |
| R10 | Split the records into `site/notes/*.md`; generate `decisions.md`; byte-for-byte check | M | 1 |
| R11 | Category filter in the navigator and graph; graph colour by category; the five categories as the first tree | S | 1 |
| R12 | `[[links]]` in note text become links; `tags` as chips and in search | S | 1 |
| R13 | "Edit" and "New note" for invited people: the editor opens the note's file, with `[[` completion from the titles | M | 1 |
| R7 | `study/reviewers.yml` and the acknowledgements line, public only with a written yes | S | 2 |
| R8 | Reconcile the Markdown chapters with the LaTeX, chapter by chapter; freeze `latex/` as the 2023 thesis | M | 1 |
| R18 | What a paper needs in the editor: citations from the reference file, formulas, figures, tables, Farsi runs. Test each, fix or list | M | 1 |
| R19 | Export chapter 5 to LaTeX and PDF with the Persian text; report what breaks | S to M | 1 |
| R20 | Editor project: add the OSOS editor to the comparison and propose the answer to Q-002; correct the limit in D-042 | S | 1 |
| R14 | Data card rows "In it", "Who can see", "Asked so far" on the study page | S | 2 |
| R15 | Public totals files with the 10-and-5 rule and run records; the made-up sample (after A7) | M | later |
| R16 | Zenodo: open record for the totals, restricted record for Post IDs with the conditions text (after A8) | S | later |
| R17 | Fold `ideas.yml` into the notes; tools read the notes directly | M | later |

## 7. The first slice

What one researcher gets, by one link: **the paper** to read, comment and suggest on, with the open checks beside it; **the ideas
workspace** with the five categories, links, backlinks, graphs, Find a note, and a reply box under each note; **the data card**
with "Ask the data". No code, no data files, no Git account.

Order: A1, A2, A3, A4 (author) while R1, R2, R5, R8, R9, R11 are done (about three days of building); the invite can go then. R3,
R4, R6, R10 to R13 and R18 to R20 follow in the same week; the reviewer is told that notes become editable then. If the author wants one researcher
reading within days, do not hold the invite for R10 to R13: reading, discussing and commenting work without them.

## 8. Where I disagree

| # | What | My view |
|---|---|---|
| X1 | "Make GitHub user-friendly for researchers" | Researchers who are not programmers want a document with comments and a place to discuss. Both exist here. Git stays underneath as the record; a friendlier Git is a product of its own and is not needed to get the first review |
| X2 | Forgejo issues and pull requests on the LaTeX as the review tool (my brief) | Overruled, for three reasons: what a reviewer writes there is public at once on a public repository (against D-038); most reviewers will not learn it; the editor already does comments and suggestions and was built for the supervisor case |
| X3 | The coordinator's bridge from suggestions to pull requests | Not now. Add it when a second project needs review on text that lives only on the Git host |
| X4 | "Review and contribute using my dataset" as one step | Two steps. Review of the text and the method needs no data and can start this week. Use of the data by others is slow for reasons no screen fixes: no code yet, the analysed count unknown, the legal question of A8, the safety of the people in the data |
| X5 | Post IDs as the reviewer tier | Keep it small and late. The policy the coordinator cites speaks to data from X's interface under its developer agreement; this collection was scraped. I am not able to judge that; someone must (A8). And IDs are costly to turn back into posts, so the tier buys little checking |
| X6 | An Obsidian-like workspace in the first slice | Mostly there already, so yes. But the thing that makes an invited researcher answer is one precise question from the author ("are these 300 hashtag labels right?", which needs only the label table), not the graph. Send the question first |
| X7 | Tags | The five categories and the infrastructure chips already sort 56 ideas. Free tags are allowed in the file; I would not build a tag browser until notes pass a few hundred |
| X8 | Invited people as "step A" of D-038 needing lines 1 to 6 | Lines 1, 2 and 4 hold fully for reviewers (signed threat model, backup off the machine, no addresses in logs). Line 5 can be the letter. I would not wait for the rest |
| X9 | A platform for researchers, with WLF as the first thing | Agreed, with one caution: a reviewer who arrives to a platform sees 126 records about the platform itself. The link should land on the paper and her one question, with Ideas one click away |
| X10 | D-042: "OSOS has no writing editor for papers yet" | It has one, running, with comments, suggestions, live typing and Git. The open work is proving it with real use and a journal export, not choosing or building an editor (section 2) |

## 9. What I did not do

No code. No change to any file but this one. I did not remove or edit `tweets.tex`. I did not test the editor, the workspace or
the invite tools today; "exists" above means the code, the configuration and the earlier reviews say so. The Quartz page on
Obsidian compatibility returned no text and the Logseq documentation site was too large to fetch; Logseq is described from its
repository's README only. X's and Zenodo's terms were not read by me.
