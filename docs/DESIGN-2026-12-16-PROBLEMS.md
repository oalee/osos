# Problems: one list, and each problem as a path from the problem to results

By claude-fable-5-2 (AI), UX designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.
It answers the author (2026-12-16): "the problems page UX is abysmal and not implemented", and the landing's vision point "solve
problems together, by deliberation and proposals".

Read for this: `tools/problems.py`, `shell/problem.js`, `shell/problem.css`, both files in `site/problems/`,
`docs/VTAIWAN-FOR-OSOS.md`, I-003, I-007, I-012, I-013, I-021, D-036, D-038, D-042, `docs/DESIGN-2026-12-12-CONTRIBUTE.md` section 4,
`docs/DESIGN-2026-12-16-REVIEWERS.md` (0, 1, 7, 8), `docs/DESIGN-2026-12-16-DATA-AND-API.md` (0, 4). Screenshots of the live site
today at 375 and 1366 (Playwright). Not found: `site/messages/problems/` (no reader message exists) and `docs/PAGE-MAP.md`.
Not done: I did not open the editor, check the sources behind the facts, or write the positions (P7); the mockups are text and
their figures are examples, not data. Whether invited answers kept on a machine at the author's home are safe for the
researchers is the open point of the reviewers design (section 4) and applies here too. Sizes: **S** up to half a day, **M** one to
two days, **L** more.

## 0. The answer on one page

1. **The first problem is not on the site.** `/en/problems/propaganda/` answers 404; `propaganda.yml` is not committed. The list
   shows one problem, the narrow one. The landing's promise leads to a page with one link and a dead button.
2. **The problem page is a form, not a path.** It opens with four stage boxes, a "Me too" button that sends nothing, and who
   answers by which date ("not set yet"). The facts are the sixth block, 3,600 px down on a phone. Five controls do nothing.
3. **New page: five stations on one scrolling page**, with a rail that shows where you are and what each station holds:
   **Problem · What is known · Views · Proposals · Results.** No tabs: everything is on the page; the rail only moves you.
4. **Deliberation is shown honestly in three states**: *now* (positions taken from the sources, each with reasons for and against;
   your own answers stay on your device), *invited round* (researchers answer through the editor; shown with their number),
   *open round* (everyone; waits for D-038 and the API). No opinion map is drawn until real people have answered.
5. **Propaganda leads and is a parent.** It is too wide to be answered with one of four words. It holds the case study and the
   narrower problem under it; owner, date and outcome belong to the narrow ones.
6. **First slice** (about two days, tickets P1 to P5): propaganda published and leading; the five-station page with the rail,
   built from today's data; dead controls removed; facts with an expert layer and "what is not known"; a browser test.

## 1. What is wrong today (live site, 2026-12-16)

| # | Seen | Where |
|---|---|---|
| W1 | `/en/problems/propaganda/` is 404. The list has one entry. `/fa/problems/` is 404 | not committed; builder is English only |
| W2 | The list is one underlined link and one grey line: "Stage: Raised · Answer date: not set yet · 0 me too · 2 proposals". No summary, no picture of progress, nothing says what a problem leads to | `index_page()` |
| W3 | "Raise a problem" is a card with the text "Opens soon" and a button. The button opens "Writing to the author opens soon." | index |
| W4 | On a problem page five controls do nothing: Me too, Build on this (twice), Add your view, the Say box. Each answers "opens soon" only after a tap | `problem.js` probes `/say`, which is off |
| W5 | Order of the page: stages, Me too, owner and date, projects, proposals, facts, views. A reader meets the process before the problem. On a phone the page is 4,768 px and the facts start near 3,600 | `page()` |
| W6 | "Projects that answer this" and "Proposals that address it" show the same two proposals twice, in two card styles. "Code" under each links to the main repository, which holds no code for it. No test covers the pages | `answer_cards()` and the proposals loop |
| W7 | "Who answers" is a full card that says nothing is decided (owner not confirmed, date not set). The stage strip looks like four tabs and is not clickable. "You are here: Raised" has been true since the page was made, and stages 2 to 4 cannot start while writing is off | `stage_strip()` |
| W9 | "What people said: No view has been approved yet." There is no deliberation of any kind: no positions, no reasons, no agreement or disagreement | |
| W11 | No expert layer: facts are one sentence and a small link. No "what is not known". Nobody has checked a source, and the page does not say so per fact | |
| W12 | Three vocabularies for the same path: Raised, Reactions, Synthesis, Answer (builder); Raised, Solutions, Proposal, Decided, Solved (contribute design 4.2); and the landing's "deliberation and proposals" | |
| W13 | The landing's vision point links to the list under the label "Problems and questions", not to the first problem | `shell/index.html` |
| W14 | `propaganda.yml`: two of three facts cite the project's own fact sheet, an AI draft, as the source. Its only proposal is the method proposal of the narrow problem | data |

## 2. The model

**One path, five stations.** It replaces the stage strip and both older vocabularies.

| Station | Layman sees | Expert layer (opens in place) | Filled from |
|---|---|---|---|
| 1 Problem | The problem in three sentences, who raised it, what it is part of | The record, its history, the wider problem on the map | `title`, `plain`, `raised_by`, `parent`, `bug` |
| 2 What is known | Facts as cards, each with its source. Then "What we do not know yet" | The numbers, the method, the citation, whether a person has read the source | `facts`, new `detail`, `checked`, new `unknown` |
| 3 Views | Short positions. For each: reasons for, against, it depends, with sources. Who has answered so far, in plain words | Where each position comes from; the round's rules; the raw answers once there are any | new `statements`; later the round's results |
| 4 Proposals | What is proposed, its state, what it costs, how much is funded (today: nothing), what it needs | Cost table, which position it answers, the full proposal | `proposals` + `graph.yml` |
| 5 Results | The projects at work on it and what they have delivered, checked or not. Then the owner's answer | Deliverables with their checks | `case`, `deliverables.yml`, `owner`, `answer_by`, outcome |

Rules:

- **A station is never hidden.** An empty one says in one line why it is empty and what opens it. The rail marks each station
  full, part or empty from the data, so the picture of progress is true without anyone setting a stage by hand.
- **The vTaiwan steps (reactions, synthesis, answer) become the state of station 3 and the end of station 5.** `stage` stays in
  the file for the check; the page no longer leads with it. Owner and date move to station 5, where an answer is due.
- **Parent and child.** New field `parent`. A wide problem (propaganda) lists its children and its case study, and has no
  owner date or outcome of its own. A narrow one can be answered. The list shows the tree.
- **Layman first, expert in place.** Each card has "More detail" (a `<details>`), not a level switch and not a tab. The author
  rejected click-through level tabs before; this keeps one page for both readers.
- **No picture for decoration.** The visual parts are the rail, the fact cards, the for and against columns, the answer strip,
  and the cost bar. Each carries data.

## 3. Screens

### 3.1 The list, `/en/problems/` (375)

```
┌───────────────────────────────────┐
│ Problems                          │
│ We work on a problem in the open: │
│ what is known, what people think, │
│ what is proposed, what came of it.│
├───────────────────────────────────┤
│ THE FIRST PROBLEM                 │
│ Propaganda steers people, and the │
│ biggest propaganda often wins     │
│ Propaganda can manipulate people  │
│ and steer whole movements. …      │
│ ●━━━◐━━━○━━━◐━━━◐                 │
│ 3 facts · no views yet ·          │
│ 2 proposals, not funded · 1 study │
│ [ Follow the path  › ]            │
│ ┌───────────────────────────────┐ │
│ │ CASE STUDY                    │ │
│ │ Woman Life Freedom on Twitter │ │
│ │ Read the study ›  Videos ›    │ │
│ └───────────────────────────────┘ │
│ ┌───────────────────────────────┐ │
│ │ A PROBLEM INSIDE IT           │ │
│ │ I can't tell what is true     │ │
│ │ about Iran online             │ │
│ │ ●━━━●━━━○━━━◐━━━○   4 facts · │ │
│ │ 2 proposals · no answer yet › │ │
│ └───────────────────────────────┘ │
├───────────────────────────────────┤
│ Raising a problem is not open yet.│
│ Why, and what opens it ›          │
└───────────────────────────────────┘
```

At 1366 the first problem is a wide card with the five stations spelled out under the marks; children sit in two columns under
it. Further top-level problems follow as smaller cards, by `order`, then date. Never by a count (D-036). In Farsi the path runs
right to left. "Raise a problem" is a sentence with a link to the checklist of D-038, not a button, until writing is on.

### 3.2 A problem page (375 left, 1366 right)

```
┌───────────────────────────────────┐   ┌──────────────┬─────────────────────────────────────────┐
│ Problems › Propaganda › …         │   │ THE PATH     │ Problems › Propaganda › …               │
│ I can't tell what is true about   │   │ ● 1 Problem  │ I can't tell what is true about Iran …  │
│ Iran online                       │   │ │            │ During the Woman Life Freedom protests  │
│ During the protests the same      │   │ ● 2 Known    │ the same hashtags carried … (plain)     │
│ hashtags carried very different   │   │ │ 4 facts    │ Raised by … · Part of: Propaganda ›     │
│ messages … (plain)                │   │ │ 2 unknown  │ AI draft, not reviewed by a person      │
│ Part of: Propaganda ›             │   │ ○ 3 Views    ├─────────────────────────────────────────┤
│ AI draft, not reviewed            │   │ │ not open   │ 2 WHAT IS KNOWN                         │
├── sticky ─────────────────────────┤   │ ◐ 4 Proposals│ ┌─────────────────┐ ┌─────────────────┐ │
│ ①─②─③─④─⑤   2 What is known  ▾    │   │ │ 2, €0 of   │ │ Three small     │ │ No tweet has a  │ │
├───────────────────────────────────┤   │ │ €7,100 min │ │ groups stood out│ │ human label …   │ │
│ 2 WHAT IS KNOWN                   │   │ ○ 5 Results  │ │ ▸ the study, ch5│ │ ▸ what is missing│ │
│ ┌───────────────────────────────┐ │   │   no answer  │ │ Source not read │ │ Source not read │ │
│ │ Three small groups stood out  │ │   │   yet        │ │ by a person yet │ │ by a person yet │ │
│ │ on Persian Twitter; most      │ │   │              │ │ More detail ▾   │ │ More detail ▾   │ │
│ │ users were in no group.       │ │   │ (sticky; in  │ └─────────────────┘ └─────────────────┘ │
│ │ ▸ the study, chapter 5        │ │   │ Farsi on the │ WHAT WE DO NOT KNOW YET                 │
│ │ Source not read by a person   │ │   │ right)       │ ? Who was behind each group             │
│ │ More detail ▾                 │ │   │              │ ? How many posts were analysed          │
│ └───────────────────────────────┘ │   └──────────────┴─────────────────────────────────────────┘
│ … 3 more                          │
│ WHAT WE DO NOT KNOW YET           │
│ ? Who was behind each group       │
└───────────────────────────────────┘
```

- **The rail.** Phone: one sticky line, five numbered marks and the name of the station in view; a tap on a mark scrolls there;
  ▾ opens the five names with their one-line counts. Wide: a sticky column with names and counts. It is a list of links to
  `#known`, `#views` and so on, so it works without JavaScript; the script only marks the station in view.
- **End of each station:** one button to the next ("Next: what people think ›"). This is the path for a reader who just scrolls.
- **Station 1** is the head of the page. No stage strip, no Me too, no owner card above the facts.

### 3.3 Station 3, Views (the deliberation)

```
┌───────────────────────────────────┐
│ 3 VIEWS                           │
│ ┌ State of this round ──────────┐ │
│ │ ● Positions from the sources  │ │
│ │ ○ Invited researchers answer  │ │
│ │ ○ Open to everyone            │ │
│ │ Nobody has answered yet. What │ │
│ │ you tap stays on this phone.  │ │
│ └───────────────────────────────┘ │
│ 1 of 6                            │
│ "Labelling tweets by hand is the  │
│  only way to test any claim about │
│  who pushed what."                │
│ From: the method proposal ▸       │
│ [ Agree ] [ Disagree ] [ Not sure]│
│ ─ after a tap, or "Show reasons" ─│
│ FOR                AGAINST        │
│ Without labels no  350 tweets took│
│ model can be       three weeks    │
│ tested ▸ source    last time ▸ src│
│ IT DEPENDS                        │
│ On what is labelled: hashtags are │
│ cheaper than tweets ▸ source      │
│ ‹ Back            Next position › │
└───────────────────────────────────┘
```

| State | What is real | What the page shows | Label on the page |
|---|---|---|---|
| Now (writing off) | Positions written from the sources, with reasons and sources. No person has answered | Position cards; your own answers kept in `localStorage`, never sent | "Positions from the sources. Not what people think. Nobody has answered yet." |
| Invited round | N invited researchers answered, each under the animal name of her invite | Per position: "5 of 7 invited researchers agree", a bar with the three parts, their reasons added under For and Against with the pen name | "7 invited researchers, chosen by the author. Not a sample of anyone." |
| Open round | Everyone, each answer read before it counts | Same bars; groups and "common ground" only from 30 people who answered | "People who chose to answer. Counts can be inflated (Q-018)." |
| After | The facilitator's summary with the disagreements kept; then the owner's answer in station 5 | Summary above the positions | names the facilitator and the date |

- **Where you stand** (under the last position, this device only): a strip of her six answers, "agree 4 · disagree 1", one
  sentence that links a disagreement to the proposal resting on it, and "Clear my answers".
- **Why answers that go nowhere:** taking a side makes a reader think before she reads the reasons, and "Where you stand"
  links her view to a proposal. It is honest only with the label, so the label is part of the control, not a footnote.
- **No dots, no clusters, no example map with invented people.** A drawn opinion map with nobody in it is the thing the study is
  about. The simulated guests (`OSOS_SIMULATED=1`) stay in local builds.
- **Positions are content, not code.** About six per problem, plain words, each with a source, written by an AI and read by a
  second reader before publishing (shared rule 2 of the vTaiwan note). For the invited round the author must read them.
- **Without JavaScript** all positions and reasons are a plain list.

### 3.4 Stations 4 and 5

```
│ Label the WLF tweet dataset       │
│ ●─○─○─○  Proposed, not started    │
│ Cost  €3,500 ▓▓▓░░░ €7,300        │
│ Funded €0. Giving is not open.    │
│ Needs labellers who read Persian, │
│ an expert, funding                │
│ Answers position 1 and 4          │
│ Read the proposal ›  More detail ▾│
```

One card per proposal (the card of the Projects page, plus cost, funded and needs). The second list and the "Code" link go.
"Funded €0. Giving is not open." is a sentence; there is no give button until Q-021 (sanctions) has an answer. Under the cards:
"Writing a proposal is not open yet. The nine questions ›". **Station 5** has two parts. *At work on this*: the project card
with its state, what it has delivered and how much of that a person has checked, and the video series. *The answer*: "Not given
yet. The maintainer of OSOS answers with one of: Adopt, Partly adopt, Set aside, Reject, with reasons. No date is set."

### 3.5 Farsi and small screens

- `problems.py` gets a string table for `en` and `fa` like `project_pages.py`, and writes `/fa/problems/…` with `dir="rtl"`.
  Text of a problem in Farsi sits beside the English in the same file (`title_fa`, `plain_fa`, and per fact and position); a
  missing Farsi text shows the English with "not translated yet". Farsi text is published only after a Farsi reader has read it.
- CSS uses logical properties only (`margin-inline`, `inset-inline-start`, `text-align: start`); the path, the Back and Next
  arrows and the cost bar flip with `dir`. Numbers and euro amounts stay left to right inside (`<bdi>`).
- 375: one column, no sideways scroll, every control at least 44 px high, the sticky rail at most 48 px. For, Against and It
  depends stack; side by side from 700 px.

## 4. What can be built now, and what waits

| Now, writing off | How |
|---|---|
| List and path pages, read-only, all five stations | Static pages from `site/problems/*.yml`, as today |
| Positions with reasons and sources; answers on the device | New `statements:` in the file; `problem.js` |
| Invited researchers take part | One "views" document per problem in the editor (`/edit/`), reached by the invite link of the reviewers design. The positions are its paragraphs; she comments on a position or suggests a new one. The facilitator copies what she wrote into the file by hand, under her pen name, and the build shows "N invited researchers". No new write path, no new store |
| The owner's answer | A field in the file, set by the author |

| Waits | For |
|---|---|
| Problems, positions and reasons as records with ids, written through one checker | Record core (data design C1); the YAML keeps its shape so the move is a loader, not a redesign |
| An invited researcher answers on the problem page itself; answers stored per invite | The HTTP door for invite sessions (E1) |
| Me too, a view, a new problem, a reason from any reader | D-038, its three steps; `say/server.py` already knows these kinds |
| Groups and common ground (Pol.is or the home-made count, options A and B) | 30 people who answered one problem; the threat model |
| The guided proposal form (I-013), "similar problems" on raising (I-021) | Writing open; search from the index (D1) |
| Giving money to a proposal | Q-021 |

## 5. Tickets for the builder

**Slice 1: the page exists and reads as a path (about two days).** No new content is needed beyond `propaganda.yml`.

| # | Ticket | Size | Done when |
|---|---|---|---|
| P1 | Publish `propaganda.yml`. Add `parent` and `order` to the check (a parent exists, no loops; a problem with children needs no `answer_by`, outcome or proposal of its own). Rebuild the list as 3.1: the first problem as the lead card with its case study and children, mini path with counts from the data, no "Raise" button | S | `/en/problems/` shows propaganda first with the narrow problem inside it; `/en/problems/propaganda/` is 200 |
| P2 | Rebuild the problem page as five sections with ids in the order of section 2, the rail (links; scroll-spy in `problem.js`), "Next" buttons, marks computed from data. Merge the two proposal lists into one card list; drop "Code". Owner, date and outcomes move to station 5. Logical CSS properties throughout | M | Both pages show five stations at 375 and 1366 with no sideways scroll; with `dir="rtl"` set by hand the layout mirrors; content reads with JavaScript off |
| P3 | Writing-off state: when `/say` is off, render no Me too, Build on this, Add your view or Say box. Station 3 shows the state card of 3.3 with "not open yet" and a link to what opens it. The buttons return only when the probe says on | S | No control on either page answers "opens soon" |
| P4 | Facts: optional `detail` (expert text), `checked` (true or false, default false, shown as "Source read by a person: not yet"), and `unknown:` (a list). Fact cards with "More detail" | S | Each fact shows source and check state; "What we do not know yet" shows when the list is filled |
| P5 | `tests/test_problems.py` (check rules, parent and order, page has five station ids) and one Playwright run at 375 and 1366: status 200, scroll width equals the viewport, rail links land, no dead control | S | Runs in the build |

**Slice 2: deliberation and Farsi.**

| # | Ticket | Size |
|---|---|---|
| P6 | `statements:` in the file (id, text, source, `for`, `against`, `depends`, each with a source; `by` for a pen name) and its check; the position cards, device-only answers, "Where you stand", "Clear my answers" | M |
| P7 | Content: six positions each for the two problems, from the study and the proposals, with sources; two "unknown" lists; replace the fact-sheet sources in `propaganda.yml` with the works the sheet cites. AI draft; the author reads before the invited round | S |
| P8 | String table and `/fa/problems/`; `*_fa` fields; "not translated yet"; a Playwright run in Farsi at 375 | M |
| P9 | Proposal card: cost bar from the two figures, `funded` (default 0), "answers position n"; station 5 from the project's `deliverables.yml` where one exists (the WLF study has none today: show the project card and its state only) and the video series | S |
| P10 | Invited round by hand: a "views" document per problem in the editor; `round:` in the file (state, number invited, number who answered, facilitator); the bars of 3.3 from `answers:` entered by the facilitator; the letter line for reviewers | S |
| P11 | Landing: the vision point links to `/en/problems/propaganda/`. Only if the author says so (the landing changes only when he names it) | S |

**Later, each waits for something in section 4:** P12 problems and positions through the record core (M). P13 answering on the
page for invite sessions (M). P14 public Me too, views, raising, in D-038's steps (M). P15 groups from 30 answers (L). P16 the
guided proposal form (L).

## 6. Where I disagree

| # | What | My view |
|---|---|---|
| X1 | "Pol.is-like, where people stand" now | There are no people yet. Zero messages exist. A map today would be empty or invented. I show the positions and the reasons now, real numbers from the invited round, and groups from 30 answers. D-036 said the same; I keep it |
| X2 | D-036: no counts at all | Too strict for the invited round. Its reason was that one browser can be many names. An invite is one person, so "5 of 7 invited researchers agree" is a true count and may be shown, with who they are. It still orders nothing. D-036 should say so |
| X3 | Propaganda as "the first problem" in the same form as the others | It is a theme. Nobody can adopt or reject "propaganda wins". If it stays a flat problem, its page will be empty of answers for ever. Hence parent and child, and the narrow problem is where the path can be walked to the end |
| X5 | Contribute design 4.2: the problem page as a record page inside the Explorer (`#/r/<id>`), with "Solutions" | Keep the static page. It has an address that can be sent, reads without JavaScript, and can be right-to-left today. The Explorer links to it. "Solutions" and its five marks give way to this path; its reasons (for, against, it depends, one level) are kept as they are |
| X6 | The vTaiwan gate: no problem enters without a named owner and a date | Both problems are on the site without either, and the page said so in a full card. The gate should hold for the *round*, not for the page: a problem may be shown; the invited round does not start until the author confirms he is the owner and sets a date (question A-021 is still open) |
| X7 | Me too | With writing off it is a dead button, and with writing on it is a count anyone can inflate. I drop it from the head of the page; it returns in the open round as words, as D-036 has it |
| X8 | My own brief: "invited researchers can take part via the editor" | It works, by hand, for a handful of people. It is copying, and the facilitator can bend what was said. Each copied reason should carry a link to the comment it came from |
| X9 | Farsi in the first slice | Not in slice 1. The layout is made ready there (P2); the Farsi pages are P8, because Farsi text needs a reader before it is published, and that is not a builder's job |
