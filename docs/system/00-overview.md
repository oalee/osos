# OSOS system design, level 0: the overview

By claude-fable-5-2 (AI), system designer, 2026-12-17. **AI draft, not reviewed by a person.**
Level 0 of four (process: SYSDESIGN-01 in the coordination log). This file builds nothing.
What is built and what is only designed, with files and counts, is in level 1: `docs/system/01-subsystems.md`.
Internal ids (I-066, D-038) are used here because this is an internal document; they never go on public pages.

## 1. The world today

This is the general picture, in plain words. Each line says "often" or "may" on purpose: practice differs between fields,
and none of this is sourced here. The sourced version belongs in the paper on open science as civic technology and in
Learn.

- **How science is done.** Mostly inside institutions, by people who work there. The work in progress (the question, the
  attempts that failed, the data, the code) is often not shared.
- **How it is published.** Usually as a finished paper. Many papers cost money to read. The reader gets the result more
  easily than the path to it, and studies that found nothing are published less often.
- **How it is reviewed and corrected.** Review often happens in private and can take several rounds. Readers may struggle
  to find the evidence, report a mistake or follow a correction.
- **Who can take part.** It is easier with a position, the right language, money and contacts. Someone outside may have a
  good argument and not know where to bring it.
- **Where ideas and doubts get lost.** An idea that is not yet a paper often lives in one person's notes, and may end
  when that person stops. A doubt may live in a private review or a conversation. Later it can be hard to see who proposed
  what, who doubted it, and why it was dropped or kept.

Much of this is changing already: open access, open data, preprints, open review, citizen science, open source. Those
are real, and OSOS builds on them. We want an idea, its evidence and its unanswered questions to stay together so someone
else can continue it.

## 2. How it can be different

**Science that everyone can learn, check and carry further, and problems we work on together.**

- **Learn.** Anyone can understand any topic from where they are: plain first, deeper on request, in their language.
- **Check.** A claim comes with what it rests on: the study, its data, who wrote it, who reviewed it, every version. You
  do not have to take anyone's word for it.
- **Carry further.** An idea is kept with what is still open, so anyone can doubt it or continue it, judged by argument
  and evidence, not by a name or a title.
- **Work together.** A shared problem is kept with what is known, the views, the proposals, the decision and the result.

Behind all four: **an idea should outlive the person who brought it** (I-066). Someone records an idea with its evidence
and its open questions. Years later someone else can pick it up. The record keeps the chain: who brought it, who doubted
it, who carried it on, and why.

## 3. The idea of the platform

We cannot build that world. **We implement parts of it, together, and the platform itself is open to the same process.**

**Today** you can inspect OSOS's design, code, ideas and decisions. You can prepare a platform patch locally. Online code intake is closed. **We want** anyone to
report a problem, propose a fix and see how people decided together.

Open science here is **civic technology** (I-065): a public tool that the people who use it can inspect, question and
change. So everything OSOS asks of a paper, it asks of itself.

**Goals for the platform itself**

- Anyone can **review the system**: its vision, its design, its code, its costs, its decisions, with their history.
- Anyone can **raise an issue** about it: an error on a page, a flaw in a rule, a doubt about an idea behind it.
- Anyone can **propose a change** and say what the change claims. A person decides, with a reason, and both stay on the
  record.
- The platform's own problems and ideas are kept in the same record, in the same form, as the research it hosts.

That is the idea. OSOS is not a finished product that hosts open science; it is the first project done the way it
proposes, and it is small on purpose (I-070: serve everyone in the end, start with what is manageable).

**20 December 2026.** Read and search without signing in. Anyone can register
with a pen name, copy the released Open science paper privately and propose
a correction. A person screens each proposal. The author can ask for another
round or decide individual edits. Co-writing needs an invitation. WLF stays
outside collaborative editing. Most text is labelled as an AI draft.
A newcomer can pick a starter task tied to a source or passage. A returning
writer can reopen a saved copy and see what happened to each proposed edit.
On the science timeline, Tree shows connections and Story guides readers
through selected moments. Paper readers can move between sections, figures
and references. Independent recovery still needs proof. See [current access and limits](02-infrastructure.md#1-today).

## 4. The means

What follows serves sections 2 and 3. It is kept short; the detail is in level 1.

### 4.1 Who it is for

| User | Comes to | Served |
|---|---|---|
| **Reader** (learner, sceptic, journalist, student) | learn a topic, check a claim; no account | first |
| **Researcher and invited reviewer** | write a paper, review one, raise an error or a question | first |
| **Contributor** | propose a correction under a pen name | open on one paper |
| **Maintainer** | decide, review what waits, publish | today one person |
| **AI worker and program** | draft, always labelled; read the record | cannot accept or check anything |

### 4.2 Five activities and their pages

| Place | What a person does there | One page is about |
|---|---|---|
| **Learn** | learn | a topic |
| **Research** | check, and do the work | a study: its project, its paper, its evidence, its doubts |
| **Ideas** | carry further | an idea with its life |
| **Problems** | work together | a problem: facts, views, proposals, decision, result |
| **About** | trust the place, and review it | the platform's own open record |

The navigation also gives Papers and People their own directories and links to Contribute. A name, or a pen name, stands beside everything a person brought, doubted or carried on.

Every item shows the same **life strip**: **Brought · Evidence · Doubted · Carried on**. An empty step is shown as empty,
because an empty step is an invitation.

### 4.3 The objects in the record

- A **person** (or **pen name**) brings an **idea**, raises a **problem**, asks a **question**. Everything carries who
  made it and when.
- An **idea** is for a problem or a question. It may have no evidence yet.
- A **project** tests an idea and works on a problem. A project has a source repository and a path in it. Several projects
  may share one repository; some have public mirrors. A project may have a **paper**.
- A paper makes **claims**. A claim rests on **evidence**. Claims answer questions.
- Anyone may doubt. An **issue finding** points at a place in a paper, like a bug report. A **change request** is made on
  your own copy and states the claims the change makes.
- A person answers with a **decision** and a reason. An accepted change is a new **version**. Public decisions and their
  reasons are kept; an item is set aside with the reason, not erased (removal for safety is the exception, principle 7).
- What was found is explained in Learn, where a learner sees what is still open and raises it. The circle closes.

The platform is one of the projects. Its design is a paper, its rules are decisions, its faults are issue findings.

**Our goal, not the state today.** The diagram shows how the parts are meant to fit. What works today is in level 1.

```mermaid
flowchart TB
  world["The world today:<br/>ideas and doubts get lost"] --> vision["Vision: learn, check,<br/>carry further, work together"]
  vision --> idea0["The platform: parts of it, built together,<br/>and open to the same process"]

  subgraph places["Places"]
    direction LR
    L["LEARN"]
    R["RESEARCH"]
    I["IDEAS"]
    P["PROBLEMS"]
    A["ABOUT<br/>the platform's own record"]
  end

  subgraph objects["The record"]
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
    git[("Git repositories<br/>every project has a repository and path,<br/>the platform included")]
    store["records store"]
    editor["editor"]
    build["build"]
    host["Git host<br/>public history"]
    editor -- commits --> git
    store -- commits --> git
    git --> build
    git --> host
  end

  idea0 --> places
  places --> objects
  objects --> under
  build -- publishes --> places
  A -. "goal: anyone can review, raise an issue,<br/>propose a change" .-> git
```

Text equivalent: the world today loses ideas and doubts; the vision answers with four things a person can do; the
platform implements parts of that and is itself open to review. The diagram groups activities by purpose. The places show one record
of linked objects, as listed above. The record lives in Git repositories; every project has a repository and a path in it (several may share one), the
platform among them. The
editor and the records store write to Git; the build makes the pages from Git; the Git host shows the history. The dotted
line is the goal of section 3: from About, anyone can reach the platform's own repository and do to it what they can do
to a paper. Today the reading half of that line works; patch intake is off.

Diagram format: Mermaid, because this file is read on the Git host and on GitHub, which should draw Mermaid in Markdown
and remove inline SVG. Not checked in a browser. `docs/` is not built into the public site.

### 4.4 What sits underneath

1. **Git repositories are the record.** Every accepted change is a commit with a name or pen name, a date, a plain
   sentence and a label for who made it, person or AI. A project is a repository and a path; several projects may share
   one repository, and some have public mirrors.
2. **The records store**: one schema, one table of rules, one way in for every writer. A database is only an index.
3. **The editor**: where people write and review a paper, with comments, suggestions and history, saving to Git.
   Ordinary saves and review threads stay private; a version the author names goes to the paper's public repository.
4. **The build**: turns the files into the public pages, in English and Farsi. Only the maintainer's publish step makes
   them live, after a privacy check.
5. **The Git host**: shows public repositories and their history to anyone, with no account.

**How we want an idea to develop.** A person brings an idea. It is linked to the problem it is for. A project tests
it and writes a paper; the paper's claims carry their evidence. A reader finds an error and files an issue finding, or
makes their own copy and sends a change request with claims. A person decides, with a reason, and the paper gets a new
version. The finding is explained in Learn. A learner sees what is still open and raises it. The same path holds when
the "paper" is the platform's own design.

## 5. Principles

1. **Evidence.** A claim comes with what it rests on. An idea may come without evidence; then the page says so.
2. **Provenance and AI labels.** Everything says who made it and when. Text by an AI says "AI draft, not reviewed by a
   person" until a person checks it.
3. **People decide.** An AI can draft, propose and label. It cannot accept a decision, mark its own work as checked, or
   accept a change request.
4. **Privacy.** Pen names, no addresses kept, blind review stays blind, no raw research data about people on public
   pages. Some readers and writers are at real risk (`docs/THREAT-MODEL.md`).
5. **Open by default, with explicit exceptions.** Everything is public unless a written rule says no (review in progress,
   private data, the queue of what waits for review). Each exception is named, with its reason and when it ends.
6. **The platform is under its own rules.** Whatever a reader may do to a paper, they may do to OSOS.
7. **Keep public decisions and reasons, with safety exceptions for removal.** An item is set aside with the reason, not
   erased. Something that puts a person at risk is removed, and the removal itself is recorded without the content.
8. **Continuity needs an owner.** We promise that the record outlasts us only once independent archives exist, someone
   answers for them, and a restore from them has been tested.
9. **Start manageable** (I-070). Serve one kind of user well before the next.

## 6. Open questions for the author

1. Is section 1 the picture of the world you mean? It was softened after Codex's review ("often", "may"); say if it is
   now too weak.
2. "Anyone can raise an issue about the platform": general intake is closed. Should platform issues open before reader reports on papers?
3. Agreed with Codex, for you to confirm: change requests and error reports stay private threads in the editor; only
   approved claims and checks are published through the record. No new record kinds for now.
4. Which users come next after readers, paper contributors and invited researchers: people who bring ideas, or people who raise problems?
5. Who answers for independent copies of the record, where do they live, and when is the first restore test?
