# OSOS system design, level 0: the overview

By claude-fable-5-2 (AI), system designer, 2026-12-17. **AI draft, not reviewed by a person.**
Level 0 of four (process: SYSDESIGN-01 in the coordination log). Level 1 is `docs/system/01-subsystems.md`.
This file builds nothing. Every statement about the site is marked **built**, **partial**, **designed** or **not started**.
Internal ids (I-066, D-038) are used here because this is an internal document; they never go on public pages.

## 1. What OSOS is for

**Science that everyone can learn, check and carry further, and problems we work on together.**

The reason behind it: **an idea should outlive the person who brought it** (I-066). Someone records an idea with its evidence
and its open questions. Years later someone else can pick it up. The record keeps the chain: who brought it, who doubted it,
who carried it on, and why.

So OSOS is one thing: **a public record of ideas, each kept with its evidence, its doubts and its history, and four things
people do with that record.**

| A person wants to | OSOS gives them |
|---|---|
| **Learn** | Any topic from where they are: plain first, deeper on request, in their language |
| **Check** | What a claim rests on: the study, its data, who wrote it, who reviewed it, every version |
| **Carry further** | An idea with what is still open, so they can doubt it or continue it |
| **Work together** | A shared problem, what is known about it, what could be done, what was decided |

OSOS is **civic technology** (I-065): a public tool that the people who use it can inspect, question and change, including
its own rules. Open science is treated the same way, as something people do together in the open, not a label on a PDF.

## 2. Who it is for

| User | Comes to | Account? | Served |
|---|---|---|---|
| **Reader** (learner, sceptic, journalist, student) | learn a topic, check a claim | none; everything public is free to read | **first** (built) |
| **Researcher and invited reviewer** | write a paper, review one, raise an error or a question on it | personal invite link, pen name possible | **first** (partial) |
| **Contributor** | bring an idea, doubt one, carry one on, raise a problem | pen name, reviewed before public | later: waits on the go or no-go list of D-038 |
| **Maintainer** (today one person, the author) | decide, review what waits, publish | owner | built, by hand and by AI workers |
| **Program** (AI assistant, script) | read the record | none for reading | built, read-only |
| **AI worker** | draft text, records and code, always labelled | a token; cannot accept or check | built as a habit, enforced in the record core |

We serve everyone in the end (I-024, I-070), but we **start manageable**: reading with no account, and for invited
researchers an editor with a paper view and a text view with comments.

## 3. Where people go: four places and About

| Place | It is for | One page is about | State |
|---|---|---|---|
| **Learn** | understanding anything | a topic (also courses, videos, people of science) | built as separate parts; the merge is designed |
| **Research** | seeing the work behind a claim, and doing it | a study: its project, its paper, its evidence, its doubts | built as separate parts; paper workspace designed |
| **Ideas** | bringing, doubting, carrying on | an idea with its life | built for reading; sending is closed |
| **Problems** | working on what is wrong | a problem: facts, views, proposals, decision, result | built for reading; sending is closed |
| **About** | trusting the place | the open record: vision, decisions, costs, who made what, code and history, versions | built as a page of links |

People are not a place. A name stands beside everything a person brought, doubted or carried on, and opens their page.

**The life strip** is the same on every item: **Brought · Evidence · Doubted · Carried on**. An empty step is shown as
empty, because an empty step is an invitation. (Built on idea and problem pages; not yet on studies and topics.)

## 4. The core objects

| Object | What it is | Stored today as | State |
|---|---|---|---|
| **Person / pen name** | who did something. A pen name is a stable public name with no link to the real one | `site/people/*.yml`; pen names in a private file outside Git | built (1 public person; pen names in the editor) |
| **Idea** | something proposed; may have no evidence yet | record, kind `idea` (70) | built |
| **Claim** | a statement that can be true or false; evidence attaches to a claim, not to an idea | record, kind `claim` (140) | built for reading |
| **Evidence** | what a claim rests on: a cited work, a fact with a source, data, a study | a link (`supports`, `cites`, `tested`) to a work, a fact or a study; not a record kind of its own | built |
| **Question** | something not known yet | record, kind `question` (30); questions with answers in `site/qa/` | built |
| **Problem** | something wrong in the world or in research | record plus `site/problems/<id>.yml` (7 pages) | built |
| **Project** | a piece of work with its own Git repository | record, kind `project` (25); `site/projects/<slug>/` | built |
| **Paper** | the text of a study, in publication form | Markdown files in the project; `paper.yml` on Codex's branch; not a record kind | partial |
| **Version** | the state of anything at one time | a Git commit; a named version in the editor; a stored release of the whole site | built |
| **Change request with claims** | a proposed change to a paper, made on your own copy; its description is the claims the change makes (I-069) | nothing yet | designed, in the level 2 paper workspace document |
| **Issue finding** | a reader's report of an error in a paper, like a bug report (I-067) | in the editor: a thread of type `error`; the public form does not exist | partial |
| **Decision** | what a person with the right to decide chose, with the reason | record, kind `decision` (42) | built |

How they relate, in words (the text equivalent of the diagram):

- A **person** brings an **idea**, raises a **problem**, asks a **question**. Every object carries who made it and when.
- An **idea** is *for* a **problem** or a **question**. An idea may lead to another idea.
- A **project** tests an idea and works on a problem. A project has a Git repository and may have a **paper**.
- A **paper** makes **claims**. Each claim rests on **evidence**. A question is answered by claims.
- Anyone may doubt: an **issue finding** points at a place in a paper; a **change request** proposes new text and states its
  claims. A reviewer (a person) answers with a **decision** and a reason. Accepted or declined, it stays on the record.
- Every accepted change is a new **version**. Nothing is deleted; an item is set aside with the reason.
- What a paper found is explained in **Learn**, where a learner sees what is still open and can raise it. The circle closes.

```mermaid
flowchart TB
  subgraph places["What a visitor sees"]
    direction LR
    L["LEARN<br/>topics, courses,<br/>videos, people of science"]
    R["RESEARCH<br/>studies: project, paper,<br/>evidence, doubts"]
    I["IDEAS<br/>brought, doubted,<br/>carried on"]
    P["PROBLEMS<br/>facts, views,<br/>proposals, decision"]
    A["ABOUT<br/>the open record"]
  end

  subgraph objects["The record: objects and links"]
    direction LR
    person(["person / pen name"])
    problem["problem"]
    question["question"]
    idea["idea"]
    project["project"]
    paper["paper"]
    claim["claim"]
    evidence["evidence"]
    doubt["issue finding /<br/>change request with claims"]
    decision["decision"]
    version["version"]
    person -- brings --> idea
    person -- raises --> problem
    idea -- "is for" --> problem
    idea -- "is for" --> question
    project -- tests --> idea
    project -- has --> paper
    paper -- makes --> claim
    claim -- "rests on" --> evidence
    claim -- answers --> question
    doubt -- "points at" --> paper
    decision -- "answers, with a reason" --> doubt
    decision -- "makes a new" --> version
  end

  subgraph under["Underneath"]
    direction LR
    git[("Git repositories<br/>one per project")]
    store["records store<br/>schema + rules + record core"]
    editor["editor<br/>invited people"]
    build["build<br/>static pages + JSON"]
    host["Git host<br/>public history"]
    editor -- commits --> git
    store -- commits --> git
    git --> build
    git --> host
  end

  places --> objects
  objects --> under
  build -- publishes --> places
  L -. "what is still open" .-> I
```

Diagram format: Mermaid, because this file is read on the Git host and on GitHub, which draw Mermaid in Markdown and remove
inline SVG. Not checked in a browser. The public site draws neither today, and `docs/` is not built into the site.

## 5. What sits underneath

1. **Git repositories are the record.** One per project; the platform is a project too. Every accepted change is a commit
   with a name (or pen name), a date, one plain sentence and a label for who made it (person or AI). **Built.**
2. **The records store** is files in Git, one schema (`schema/record.schema.json`), one table of rules
   (`schema/rules.yml`) and one record core that every writer should go through. A database is only an index that can be
   rebuilt. **Partial**: the check and the command line are built (896 records, 1,327 links, no disagreements); most
   records are still spread over several files; writing over HTTP is a dry run.
3. **The editor** (`/edit/`) is where invited people write and review: comments, suggestions, questions, error reports,
   history, pen names, blind review. It saves to Git. **Built**, invite only. The paper workspace around it (issue
   findings from readers, your own copy, change requests with claims) is **designed**.
4. **The build** turns the files into static pages and JSON files, in English and Farsi, into a staging folder. Only the
   maintainer's publish step makes staging live, after a privacy check. **Built.**
5. **The Git host** (`/git/`) shows every repository and its history to anyone, with no account. A copy sits on GitHub.
   **Built.**

**The life of an idea through it all.** A person brings an idea (a record, a commit, their name). It is linked to the
problem it is for. A project tests it and writes a paper; the paper's claims carry their evidence. A reader finds an error
and files an issue finding, or makes their own copy and sends a change request with claims. A person decides, with a
reason, and the paper gets a new version. The finding is explained in Learn. A learner sees what is still open and raises
it. At every step the page shows the same strip: Brought, Evidence, Doubted, Carried on. Today this whole path has been
walked once by hand (the first study); the steps a stranger would take themselves are the ones not open yet.

## 6. Principles

1. **Evidence.** A claim comes with what it rests on. An idea may come without evidence; then the page says so.
2. **Provenance and AI labels.** Everything says who made it and when. Text by an AI says "AI draft, not reviewed by a
   person" until a person checks it, in one wording, everywhere.
3. **People decide.** An AI can draft, propose and label. It cannot accept a decision, cannot mark its own work as checked,
   and cannot accept a change request. The record core refuses it (built for decisions).
4. **Privacy.** Pen names, no addresses kept, blind review stays blind, no raw research data about people on public pages.
   A word-list check stops a publish that would leak. Some readers and writers are at real risk; see `docs/THREAT-MODEL.md`.
5. **Open by default, with explicit exceptions.** Everything is public and free to read unless a written rule says no:
   review in progress, private data, the queue of what waits for review. Each exception is named, with its reason and when
   it ends.
6. **Nothing is deleted.** An item is set aside with the reason; the history stays.
7. **Start manageable** (I-070). Serve one kind of user well before the next. Writing opens to the public only when the
   written checklist of D-038 is met.

## 7. What is honest to say today

One maintainer, one finished study, one server at a home connection. Most text is drafted by AI and says so. Reading works
for everyone; writing works for invited people; nothing a stranger writes has ever been published. The record is real and
checked by a program, but is not yet stored one file per record. No person outside the project has tested this design.

## 8. Open questions for the author (level 0)

1. Is "paper" a record kind of its own, or always a file inside a project? (The level 1 contracts assume: a file in a
   project, described by one `paper.yml`.)
2. Is a change request a record in the store (so the life strip can show it as "Doubted"), or only a thing on the Git
   host? Proposed: a record, mirrored one way to the Git host.
3. Which users come second, after readers and invited researchers: people who bring ideas, or people who raise problems?
4. Where do lasting copies of the record live, beyond one disk and GitHub? "Outlives the person" needs an answer.
