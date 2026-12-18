# The contributor path: design

By claude-fable-5-2 (AI), designer-writer, 2026-12-18. **AI draft, not reviewed by a person.** Nothing here is built.
For the author's words: "one of the most important UX for now is the contributor path: how they can contribute to the
platform or to the propaganda paper." Every word of the page, English and Farsi, is in `site/contribute.yml`; this file
says how the page is put together. Keys are written `like.this`. Internal ids appear here, never on the page.

**What the tests found** (simulated users, `osos-coordination/usertest-*.md`): a developer cannot propose anything and
would not contribute (dev-contrib 1 to 3); a researcher finds the rules but no way in (en-researcher blocker); an invited
person is given a made-up name and cannot tell which paragraph was declined (invited-collab 1, 2). `/en/contribute/` is
written for paper writers only, says "licence to be chosen" although the code is MIT, and lists seven ways of which none
is open.

**Two decisions of the author already built in (2026-12-18):**
- **Papers are English only.** Writing, proposing a change and reporting an error in a paper's text exist only on the
  English page. Farsi contributors work on **questions, answers and plain-language texts** for the general public.
- **The writer is part of this path, not a separate app.** "The writer should be connected to the UX we want; we need
  to build upon the open-source editors to make what we want." Sections 6 and 7 take a reader from a paragraph into the
  editor and back, and say what we build on Tiptap/ProseMirror, CodeMirror and Yjs.
- **No self-serve account system yet.** One guest tester account exists for testing, with no sign-up. "Ask to join" is
  designed here as the future route and shown on the page as **not built yet**.

## 1. The shape

One page, `/en/contribute/` and `/fa/contribute/`, one name everywhere: **Contribute** / «مشارکت». Two tracks, the same
four steps in each, so a person learns the ladder once.

| | English page | Farsi page |
|---|---|---|
| Track A | **A paper** (`en.paper`, `en.wlf`) | **Questions, answers and plain texts** (`fa.plain`) |
| Track B | **The platform** (`en.platform`) | **The platform** (`fa.platform`), with Farsi as a named area |
| Cross link | `en.plain_note` + link to `/fa/contribute/#plain` | `fa.paper_note` + link to `/en/contribute/#paper` |

| Step | Needs | State today | Tool |
|---|---|---|---|
| 1. Read and report an error (or ask a question) | nothing | papers: built, switch OFF (`reader_reports`); platform faults and Farsi questions: not built | reader error report under each paragraph; later the private box |
| 2. Ask to join | no account; a private note | **not built** | the private message box, section 4 |
| 3. Invited contributor | an invitation link | **works** (editor: comment, error, your copy, send for review, accept or decline with a reason) | `/edit/`; for code the Git host |
| 4. Maintainer of a part or area | offered by the author | proposed rule, not decided | a recorded role |

Each step card says the same five things in the same order: what you need, what you do, **what happens next**, **who
decides**, **how long**. `{days}` comes from one number, `join_days` in `site/chipin.yml` (default 7, decision 3). A card
whose step is not open shows its `off` line in place of a button, never a dead control.

## 2. Entry points

All four use the word in `entry.*` and go to the same page. No other page explains how to contribute; they link.

| From | What | Change |
|---|---|---|
| Top bar | A plain text link "Contribute" after the six doors, not a seventh door (no dropdown, no highlight rule). At 760 px and below it is the first line of the About sheet and of the footer group "Take part"; the six-target dock stays as it is | `contribute:` in `site/map/views.yml` beside `add`, read by `tools/inject_topbar.py`. PAGE-MAP says a new bar item needs the author's yes: decision 1 |
| Landing | One link, `entry.landing`, in the links of block 5 (`close`). No new block, no new sentence | `site/landing.yml`. The landing changes only when the author names it: decision 1 |
| Every paper page | In the paper bar: `entry.paper_bar` → `/en/contribute/?paper=<slug>#paper`. The dead tabs "Errors" and "Changes" become links to the same address and show "none yet" plus that link. On a Farsi paper page the link reads `fa.entry.paper_bar` and goes to `/fa/contribute/#plain` | `tools/papers.py`, `shell/paper-bar.js` |
| System design page | In `recursive.change` of `site/how-it-works.yml`: replace the "Anyone" line's dead end with `entry.system` → `#platform` | `site/how-it-works.yml` only |

`?paper=<slug>` opens that paper's card and preselects it in the form. About already links here ("Take part").

## 3. The page

Built by a new `tools/contribute_page.py` from `site/contribute.yml` (pattern of `tools/about_page.py`: hook in
`tools/build_hooks/`, `shell/contribute.css`, `shell/contribute.js`; no words in code). The present `site/contribute.md`
keeps its rules (credit, the draft authorship rule, licences, how suggestions are decided), loses its lists of ways, moves
to `/en/contribute/rules/`, and has its licence line corrected to MIT. DEV-01's "Contribute code" paragraph is replaced by
`platform.dev`; its task page `/{en,fa}/contribute/tasks/`, README and CONTRIBUTING are **linked, never copied**.

Sections, top to bottom (ids are the anchors):

1. **Head**: `kicker`, `h1`, `lead`, `ai_note`.
2. **`#today`**: one honest paragraph, `today.off` (always, until the form exists) or `today.on`.
3. **`#tracks`**: two cards, each a link to its section. English page: under them `plain_note` with `plain_link` (in
   Farsi script, `lang="fa" dir="rtl"`). Farsi page: `paper_note` with `paper_link`.
4. **`#paper`** (en only): one card per entry of `papers:`. Title, status and address come from the papers data. The
   open-science paper shows `paper.open_now` and the four step cards (`<ol>`). The WLF card is section 5.
   **`#plain`** (fa only): `plain.intro`, the two `where` links, four step cards, `plain.safe`.
5. **`#platform`**: `intro`; five area chips (`areas`); "For developers" (`dev`: five links, the tasks link first on
   screens under 760 px); `licence`; four step cards; `decide` in a bordered box that carries the label
   `decide.proposed` at its top.
6. **`#credit`**, **`#leave`**: two short lists, then `credit.rules_link`.
7. **`#ask`**: the form, or its not-built state (section 4). Then `rules_note` with the code of conduct link.

**1366 px.** One column of 720 px for text, as on the landing. The two track cards sit side by side (2 × 348 px, 24 px
gap). Step cards are full width, numbered, with a state chip at the inline end of the heading (`state.*`): open (accent
outline), by invitation (plain outline), not open yet (dashed outline, muted), proposed (dashed, with the word; never
colour alone). The three facts "what happens next / who decides / how long" are a three-column definition list inside the
card. A sticky in-page list (Today, tracks, Credit, Leaving, Ask to join) sits in the right margin from 1100 px up.

**375 px.** Everything in one column, 16 px side padding, no sideways scroll. Track cards stack. The in-page list
becomes a row of chips under the lead that scrolls sideways inside itself. Step cards are collapsed (`<details>`): the
summary shows number, name and state chip; the first card that is open today is expanded. The three facts stack as
label over value. Every target is at least 44 px high. The form's Send button is full width. Nothing is fixed above the
dock, and the page keeps the dock's bottom padding.

**RTL.** `dir="rtl"` on the Farsi page; only logical properties (`margin-inline`, `inset-inline`, `text-align: start`).
Numbers in step names are Persian digits and are typed in the yml, not generated. The code `{code}`, addresses, "README",
"CONTRIBUTING", "MIT", "CC BY 4.0" and "CRediT" are wrapped in `<bdi dir="ltr">`. The reach field is `dir="auto"`. The
step order is never drawn with arrows; the list number carries it. English-only targets say so in the link's `sub`.

**Accessibility.** One `h1`; each section an `h2`; step cards are list items with an `h3`. State chips are text. The
form's errors are tied to their fields with `aria-describedby` and shown beside the field (invited-collab 4), and focus
moves to the first one. The result of sending is announced in a `role="status"` region. Works without JavaScript: the
page then shows the not-built state and everything else.

**Empty states.** No paper open: `paper.none`. No questions yet (fa): `plain.none`. No tasks: `platform.tasks_none`
(the task page owns its own list). No contributors: `credit.none`. Paper tabs with nothing: "none yet" plus the entry link.

## 4. "Ask to join": the future route (NOT BUILT)

**Today.** The author invites people directly, and one guest tester account exists for testing. The page says so in
plain words (`form.off_h`, `form.off`), lists four things a person can do now (`form.off_today`) and links the decision
on when writing opens (`form.off_why` → D-038). No disabled form is drawn: a form you cannot send is a false promise.

**When built**, it is one more kind on the existing private box (`say/server.py`, `POST /say`: no account, no cookies,
the address used only in memory for the rate limit):

- Request: `{project: "join", kind: paper|plain|platform|fault|question|remove, part: "<paper slug>" or
  "<area ids, comma separated>", name: <pen name, ≤ 48>, text: <2 to 1000>, reach?: <≤ 120>, lang, website: <honeypot>}`.
- Stored in the same queue outside Git (chmod 600) with `private: true`. A private row **can never be approved for
  publication**: the dashboard shows it with Invite, Answer, Decline (reason required) and Delete only.
- The answer returns `{id, receipt, name}`. The receipt is 12 characters shown as `XXXX-XXXX-XXXX`; only its hash is
  stored. `GET /say?receipt=CODE` gives `{state: waiting|invited|answered|declined|removed, note?, link?, days}`;
  `POST` kind `undo` with the receipt deletes a waiting note at once. This is what makes "how to reach you" truly optional.
- The text and `reach` pass the same private-words and link scan as reader reports; a hit is refused (`errors.private_words`).
- Retention: the row, with `reach`, is deleted 30 days after it is answered. It is never copied to Git, logs or prompts.
- Switch: `ask_to_join: {preview: false, live: false}` in `site/chipin.yml`, read per request; `GET /say` adds
  `"join": bool`. Page states: `checking` → form, or the not-built/off block. It stays OFF until the author turns it on,
  and turning it on live also needs `/say` to be reachable from the public site (D-038's list).
- After an invitation: the pen name the person chose becomes their name in the editor (no second made-up name, and their
  copy is called "Your copy"); the welcome card says once which name their credit will carry (invited-collab 1).

**Error states** (`form.errors.*`): too short, too long, bad pen name, private words, rate limit (429), inbox full
(503), no answer from the service (text kept in the field), switched off while writing (text kept, can be copied),
unknown receipt. After `{days}` without an answer the receipt view says so and apologises (`states.late`).

## 5. Track A in English: improve a paper

- **Step 1** uses the reader error report that exists (INFRA-08, one open report per paragraph, private until the author
  has read it, public only as the author's own summary). It is OFF (`reader_reports: false`); the card shows `off`.
- **Step 3** is the writer, reached from the paragraph being read: sections 6 and 7.
- **Step 4** and co-authorship are the draft rules on `/en/contribute/rules/`; the card carries `proposed`.
- **Credit.** A "Contributors" block on the paper page, made from the history: pen name, CRediT roles, a link to what was
  accepted. AI lines read "AI: model, checked by pen name" and are never in the author list.

### The propaganda paper (WLF): an option behind a switch, default OFF

Today the WLF study is denied in the editor in code (`editor/proposals.py`, `FORBIDDEN`), and that stays the default.
The page shows `wlf.off` with links to read the paper and its method. If, and only if, the author confirms (decision 2):

| Could be opened (invited people only) | Never opened |
|---|---|
| The prose of the introduction, the two background chapters and the discussion: `paper/wlf-paper-{1,2,3,7}-*.md` (no tables in these four) | `latex/sections/tweets.tex`, everything under `data/`, `code/`, `study/` |
| Figure captions, as one generated text file of captions only | Figures, tables and the chapters that carry them: dataset, analysis, persuasion, appendices (`wlf-paper-{4,5,6,8}`), word clouds, hashtag labels |
| | Any handle, account name, quoted tweet or per-account number, in any file or message |

How, so that a mistake cannot open the rest:
1. A separate small repository holds **copies** of the four prose files and the captions file. The editor never opens
   `osos-projects/wlf-propaganda`. `FORBIDDEN` stays; one exact mirror path is exempt, and only while `wlf_text: true`
   in `site/chipin.yml`. A test asserts that every other WLF label, path and file name is still denied with the switch on.
2. The mirror is built by a script that runs `privacy-check.sh` and a handle pattern on its own output and refuses to
   write if either finds anything. Step 1 (reports from strangers) stays closed for this paper: invited people only.
3. Every proposed change and comment passes the same scan before it is stored (`wlf.rule`).
4. An accepted change is carried into the real manuscript **by the author by hand**, who runs the privacy gate before
   any release. Nothing flows from the mirror automatically.
5. Public words: "the propaganda paper" or its title; never "thesis"; no year; no account, handle or tweet in any example.

## 6. From a paragraph to a published version: the flow we want

The reading page and the writer are one path. The place is the paragraph anchor the reading page already has
(`p-<section>-<n>`, the same one reader reports use), and it is carried in both directions.

1. **On the reading page**, every paragraph has two actions at its end (44 px, shown on focus and hover, always on a
   phone): "Report an error" and "Suggest an edit". They are the same for everyone; who you are decides what opens.
2. **Suggest an edit** opens the writer **on that paragraph**, in the same tab: address
   `/edit/#<paper>&at=p-<section>-<n>&go=suggest`. The paragraph is scrolled to, focused and outlined; the rest of the
   paper is around it, readable. Back returns to `…/papers/<slug>/#p-<section>-<n>`. Not invited: the same address shows
   the paragraph read-only with one line, "Suggesting is by invitation", and the link to `/en/contribute/#ask`.
3. **Typing is a tracked suggestion from the first key.** Deleted words are struck, new words underlined, in the
   person's colour, with their pen name; the original stays readable. There is no separate "copy" to understand and no
   Editing/Suggesting switch for a contributor: an invited person always suggests, the author always edits.
4. **Send as a proposal.** A side panel (a bottom sheet on a phone) lists the changed paragraphs by anchor. Per
   paragraph: one line "what this change claims" and a source, which may be a link **or a plain reference**, or a
   citation picked from the paper's bibliography. One claim per paragraph by default; "same claim as above" is a tick.
   Pure wording fixes tick "no new claim" and need no source. Then "Send for review".
5. **Follow it like a pull request.** The proposal gets its own address, `/en/papers/<slug>/changes/<n>/`, linked from
   the paper's Changes tab and from the proposer's view: title, pen name, state (waiting, in review, decided), and per
   paragraph the before/after diff, its claim and source, the comments on it, and the decision.
6. **Review** is per paragraph: Accept, Decline (reason required), or "Ask for a change" (a comment that sends it back).
   The proposer sees each paragraph marked "Accepted" or "Declined: reason" at the paragraph itself, and can revise a
   declined one and send it again in the same proposal.
7. **Credit and versions.** Accepting writes the commit with the proposer's pen name. The proposal page then says "In
   version N" with a link to that version and its diff; the paper's Contributors block gains the name and role; the
   History entry reads "Your change was accepted by <author>".

The words of these steps are under `en.writer` in `site/contribute.yml` (English only: papers are written in English).

**Where today's `/edit/` breaks this flow** (read from `editor/src/main.js`, `shell/paper-bar.js`,
`tools/paper_workspace.py` and the invited-collab test):

| # | Step | What happens today | Needed |
|---|---|---|---|
| 1 | 2 | The place is passed as the first ten words of the paragraph (`&q=`) or a count (`&p=`), matched by trial; the code notes it fails where the page renders text differently. The anchor is not used | Carry `at=p-<section>-<n>`; map anchors to source blocks at build time |
| 2 | 2 | The editor rewrites the address to the file name, so reload and Back lose the paragraph; nothing links back to the reading page at the same place | Keep `at=` in the address; a "Back to reading" link with the anchor |
| 3 | 2 | A reader with no invitation lands on a sign-in page that says a message box "opens soon" | Read-only view of the paragraph plus the Contribute link |
| 4 | 2 | Phone: the file drawer and the welcome card cover the paper on arrival | Open on the paragraph; the card once, dismissible, never over the text |
| 5 | 3 | "Propose a change" makes a whole copy of the paper; typing there is plain editing. Suggestion marks appear only after sending, made from the sent copy. There are also two modes (Editing/Suggesting) and two wordings for one act | One mode for a contributor: suggestions as you type |
| 6 | 3 | Live typing (Yjs) is bound to the Source view only (`y-codemirror.next`); the Rich text view (Tiptap) is not shared, so two people in the view a non-programmer uses do not see each other | A shared Rich text view |
| 7 | 3 | The person has two made-up names ("Dana Reviewer", "Copy by Rustic Panda") | Section 4: the chosen pen name, "Your copy" |
| 8 | 4 | The source field refuses a plain reference; its error shows at the bottom of a long form; one claim is spread over several paragraphs by ticking boxes | Step 4 above; errors beside the field |
| 9 | 5 | A proposal has no address and no page: it is a row in the author's Changes list inside the editor. The paper's "Changes" tab is a dead label | The proposal page; the tab lists them |
| 10 | 6 | After the decision the copy shows counts and one reason, not which paragraph; a declined paragraph still looks live and is listed again in the next send | Per-paragraph state at the paragraph |
| 11 | 6 | Comments are tied to quoted words and go to "Lost its place" when the text changes | Comments tied to the paragraph anchor first, the words second |
| 12 | 7 | The accepted change names the author in History; the proposer finds their name in a third place. Nothing says which published version holds the change | Step 7 above |
| 13 | all | The editor's own words are English only, with no RTL layout; Farsi contributors (section 8) need it in Farsi | Words in a yml, `dir` per document and per interface |
| 14 | 2 | `shell/paper.js` still builds an editor link to a "WLF paper" root; the editor denies it, so it can only fail. To check and remove | Remove |

## 7. Writer: what we build on the open-source editors

We keep building on open-source parts and do not write an editor from nothing. Today: Tiptap 2 on ProseMirror (Rich
text view), CodeMirror 6 (Source view), Yjs with our own small websocket provider, `markdown-it` and `tiptap-markdown`,
the `diff` library, KaTeX; suggestions and comments are stored as CriticMarkup in the Markdown file, and every save is
a Git commit. **Fixed by the platform, whatever the parts:** the manuscript stays a text file in Git; every accepted
change is a commit that names its proposer; the paper reads and prints without the editor; nothing a contributor types
reaches the public page before a person accepts it; no account with a third party.

| Capability | What a person gets | Today | Open choice (the research decides) |
|---|---|---|---|
| **Suggestion mode** | Type and see your change tracked; per-change accept or decline | CriticMarkup marks in Tiptap behind a mode switch; in a copy, plain typing and a diff on send | Keep our own marks, or adopt an open-source track-changes extension for ProseMirror/Tiptap; either must still write CriticMarkup or another format that survives as text in Git |
| **Comments anchored to paragraphs** | A thread at a paragraph that stays there when words change; typed (error, question, claim, idea) | Threads tied to quoted words, in thread files; they can lose their place | Anchor by paragraph id plus a quote; whether ids live in the Markdown or in a side file; whether threads ride on Yjs relative positions |
| **Review queue** | For the author: what waits, oldest first, with the promised date. For the proposer: where mine stands | A Changes list inside the editor, author only | Our own page from the thread files (likely, it is our data), not an editor feature |
| **Diff view** | Before and after per paragraph, by word; between any two versions; readable on a phone and in RTL | Word and line diff with the `diff` library; the versions page has its own diff | One diff component for the editor, the proposal page and the versions page; a ProseMirror-aware diff or the text diff we have |
| **Citations and claims** | Pick a source from the paper's bibliography or add one; attach a claim to a paragraph; see claims without sources | `{cite}` keys rendered from the `.bib` file; claims typed in the send form | A citation picker (open-source reference pickers exist for ProseMirror); claims as our own node or as a thread type |
| **Live co-writing** | Two people in the same view see each other | Yjs in the Source view only | Bind the Rich text view to Yjs (the standard ProseMirror binding), or make one view the only shared one |
| **Farsi and RTL** | The Farsi texts edited right to left, the interface in Farsi | English only | Direction per block; interface words in a yml |

A research agent is comparing the open-source options (`osos-coordination/research-editors.md`). **That file did not
exist when this design was finished**, so no library is chosen here: the last column is the list of questions it should
answer. If it recommends replacing a part, the flow of section 6 and the fixed rules above do not change.

## 8. Track A in Farsi: questions, answers and plain texts

Papers are not offered for writing in Farsi (`fa.paper_note` says why and links the English page). The Farsi track is:

- **Step 1: read and ask.** The reader reads `/fa/questions/` and the plain texts under `/fa/learn/`, and asks a
  question or says an answer is unclear or wrong. Needs the private box, kind `question`: not built; the card shows `off`.
- **Step 3: answer and improve.** The same writer and the same flow as section 6 (suggest, send, per-item decision),
  with the interface in Farsi (break 13). An invited person works on a space "Farsi plain texts": the Q&A and FAQ
  files (`site/qa/`), the Farsi explainers and the Farsi words of pages. Each answer has a source and must not claim more
  than the paper does (`plain.steps[2].after`); the author accepts or declines with a reason, as for a paper.
- **Step 4: maintainer of the Farsi texts**, proposed.
- A question about a study of real people names no account, handle or tweet (`plain.safe`); the scan of section 4 applies.
- Credit roles here: plain-language answer, translation, Farsi review. They do not make a person an author of the paper.
- The builder must check where the FAQ is published before linking it; `links.questions` and `links.learn` are the
  addresses known today.

## 9. Track B: improve the platform

- **Areas**: code, design, Farsi, documentation, accessibility. Each is a chip and a choice in the form.
- **Developers** get five links and no prose: README (run it), the task page, CONTRIBUTING, the system design, the code.
  Those three documents are DEV-01's; this page never repeats their content.
- **Step 3 by kind of work.** Code: an invited account on the Git host under the pen name, a copy, a change request.
  Words (Farsi, documentation): the editor, as in section 8. Design and accessibility: findings become tasks.
  Registration on the Git host stays closed; an account is made by the author for an invited person.
- **How a platform change is decided** (`platform.decide`): **proposed rule, not yet decided by the author.** Propose
  (problem, who meets it, the change, and the option of doing nothing) → open for comment 7 days (small fixes skip it) →
  the founder decides and answers every objection in writing → decision, reason and change linked in the record; a
  declined proposal is kept. An AI may draft or check, never accept. Releases stay with the author. CONTRIBUTING holds
  the detailed rule for code; if the two differ, the author picks one and both files are made the same.
- **Credit.** Git authorship under the pen name plus roles (Software, Design, Translation, Documentation,
  Accessibility review) on "Who made what". AI-assisted changes are labelled in the commit and on the page.

## 10. Leaving and removing a name

Stop at any time, no reason asked. A waiting request is deleted with the receipt. On request (editor today, the form
later) the pen name is replaced by "a contributor (name removed)" on pages, in contributor lists and in later versions,
within `{days}` days. The honest limit is on the page: published versions and Git history keep the pen name as written,
which is why a pen name is asked for and a real name is discouraged.

## 11. Build order for the builder

1. `tools/contribute_page.py`, hook, CSS and JS; the page with the not-built state; move the rules to
   `/contribute/rules/`; fix the licence line. No server change. Check: `yaml.safe_load`, both languages have the keys
   section 3 names, no `{placeholder}` left in the output, 375 px without sideways scroll, keyboard pass, a Farsi reader's pass.
2. The four entry points (after decision 1).
3. The writer, in the order the breaks of section 6 hurt: place by anchor both ways (1, 2, 4); the chosen pen name
   (7); per-paragraph state after a decision (10); the send panel (8); the proposal page and the Changes tab (9, 12);
   then suggestions as you type and the shared Rich text view (5, 6), once the editor research has reported.
4. The paper page "Contributors" block; the Farsi plain-texts space and Farsi interface (section 8, break 13), tested
   with the guest tester account.
5. `POST /say` project `join`, the receipt, the dashboard rows, the switch (OFF). Tests: a private row cannot be
   published; no address on disk; the scan refuses a handle; undo deletes.
6. The WLF mirror, only after decision 2.

## 12. Decisions for the author

1. **May "Contribute" get a link in the top bar and one link on the landing (block 5)?** Recommended: **yes**, a text
   link, not a seventh door and not a new landing block.
2. **Open part of the WLF paper's text to invited people?** Recommended: **keep it OFF now.** Later, if you wish, only
   the prose of four chapters and the figure captions, on a separate copy, with you carrying each accepted change over by hand.
3. **How long do we promise for an answer?** Recommended: **7 days** for every step (`join_days: 7`), said on the page,
   with an apology shown when it is missed. Shorter only if you can keep it.
4. **Adopt the platform-change rule** (propose, 7 days for comment, you decide and answer each objection, recorded)?
   Recommended: **yes, as a trial for the first three changes**, then decide it properly; until then the page says "proposed".
5. **May an invited person choose their own pen name, kept across the site?** Recommended: **yes**; a generated name only
   when the field is left empty, and real names never required.
