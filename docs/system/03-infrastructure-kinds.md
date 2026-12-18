# OSOS system design: the infrastructure we want, by kind

> Note (integration, 2026-12-18): for the technical layer (edge, accounts, repositories, workspace, release, backup) see `02-infrastructure.md`. Where its component names differ from those used below, the names in 02 win. This file is not rewritten.

By claude-fable-5-2 (AI), system designer, 2026-12-18. **AI draft, not reviewed by a person.**
For the author's direction of 2026-12-18: "first let's focus on the infrastructure we want." This file builds nothing.
Read `00-overview.md` first. The technical side (servers, backup, release) is Codex's `02-infrastructure.md` (task
INFRA-01), which did not exist yet when this was written; see "Component names" at the end.
Internal ids are used because this is an internal document.

The seven kinds are the author's (2026-12-11): software, AI, social media, forum, collaborative problem-solving,
educational and democratic infrastructure. They are the values of the `infrastructures` field on ideas
(`site/map/ideas.yml`) and are described in `site/map/infrastructures.yml`.

**Measured today** (`python3 tools/records.py check`, the data files, `systemctl --user`, `docker ps`): 907 records, 1,339
links, 0 disagreements. Of 74 ideas, 64 carry at least one kind and 17 carry two. Nothing here was checked in a browser.
No count below means "used by people": **no person other than the author has used any of the seven.**

## 1. The answer in one page

**The seven are not seven things of the same sort.** Stacking them as seven equal layers would hide that. I read them as:

| Sort | Kinds | Why |
|---|---|---|
| **The ground** | software | It is the technical layer itself, seen by the user: the record, its history, your own copy. |
| **Four steps a person takes** | educational, forum, collaborative problem-solving, democratic | Learn; raise; propose and work; decide. They follow each other. |
| **Two things that run beside every step** | AI, social | AI is a worker under rules. Social is the person: a name beside everything they did, and a way to follow. |

**Where each stands, in one line each.**

| Kind | Today | Honest word |
|---|---|---|
| Software | Git record, Git host, records store, build, editor: running | the strongest; on one disk at home |
| Educational | 4 courses (22 steps), 113 wiki pages, 54 people of science, 13 video records | much content; nobody has checked that anyone learned |
| Collaborative problem-solving | 7 problem pages, 4 proposals, 26 projects, 37 deliverables, the editor | the chain exists; it never carried one item with a second person |
| AI | 100 saved prompts, labels, MCP server, translation and video pipelines | works as a worker; "checked by a person" has no process |
| Forum | four places to write, none open; 74 discussion records that are empty slots | a label with plumbing and no talk |
| Democratic | 42 decisions, public costs, all decided by one person | a public record of one person's decisions; not democracy yet |
| Social | 1 public person page, pen names | a label; almost nothing |

**Where I push back.**

1. **"Software infrastructure" is not a kind beside the others. It is what the others stand on.** Keeping it as a
   seventh equal makes it a bin: 18 ideas carry it, more than any other. I keep the word for one thing only: *the
   open-source way of working, applied to science* (history, versions, your own copy, change requests). Servers and
   backups are the technical layer below it.
2. **Forum, collaborative problem-solving and democratic are one path cut in three.** Talk, then work, then decide. The
   data says the same: 7 of the 9 ideas tagged forum carry a second kind. A forum that leads to no proposal and no decision
   is only talk, and a general forum is the costliest thing to moderate. So: no forum as a place. A discussion belongs
   under one object (a paragraph, an idea, a problem) and always has a next step.
3. **"Social media infrastructure" is a label without substance, and I would not give it the substance the name
   suggests.** No feed, no ranking, no network of our own: that is a second product and a moderation load one maintainer
   cannot carry. What OSOS needs under this name is small: a person's page that shows what they brought, doubted and
   carried on, and a way to follow a person, a paper or a problem (a feed file, an e-mail, later the open social web).
   Call it **people and following**.
4. **"Democratic" carries two meanings that need two words.** (a) People decide about OSOS itself. (b) People decide
   together about a shared problem in the world. And a third use: the author calls "everyone can understand it" the
   democratic school; here that is the educational kind. With one maintainer and no users, (a) can only be a promise
   with a date and a rule; (b) is a research project (the Polis trial). Neither is running.
5. **AI is not a place a person goes.** It should never appear as a step in the path. It is a labelled worker beside
   every step, and it cannot decide.
6. **The real gap is the same in every kind: a second person.** Five of seven first steps below are "do it once with one
   invited person", not "build more".

## 2. The picture

```mermaid
flowchart TB
  subgraph beside["Beside every step"]
    direction LR
    AI["AI: drafts, translates, narrates.<br/>Always labelled. Cannot decide."]
    SOC["PEOPLE AND FOLLOWING (social):<br/>a name or pen name beside everything;<br/>follow a person, a paper, a problem"]
  end

  subgraph path["The path of a person"]
    direction LR
    learn["LEARN<br/><i>educational</i>"] --> check["CHECK<br/><i>software</i>:<br/>evidence, history"]
    check --> raise["RAISE<br/><i>forum</i>:<br/>error, question, doubt"]
    raise --> propose["PROPOSE<br/><i>collaborative<br/>problem-solving</i>"]
    propose --> decide["DECIDE<br/><i>democratic</i>:<br/>a person, with a reason"]
    decide --> carry["CARRY FURTHER<br/><i>software</i>:<br/>new version, own copy"]
    carry -. "explained in Learn;<br/>what is still open is shown" .-> learn
  end

  subgraph ground["SOFTWARE: the open-source way of working"]
    direction LR
    rec["the record:<br/>who, when, why"]
    ver["versions"]
    copy["your own copy,<br/>change request"]
  end

  subgraph tech["The technical layer (Codex, 02-infrastructure.md)"]
    direction LR
    git[("Git repositories<br/>and Git host")]
    store["records store<br/>and API"]
    editor["editor"]
    ident["identity, roles,<br/>review queue"]
    build["build and publish"]
    arch["hosting, backup,<br/>independent archives"]
  end

  beside --- path
  path --> ground
  ground --> tech
```

**In plain text.** A person **learns** a topic (educational). They **check** a claim: what it rests on and how it changed
(software). They **raise** an error, a question or a doubt, attached to the exact place (forum). They **propose** a
change or an answer and work on it with others (collaborative problem-solving). A person **decides**, with a reason
that is kept (democratic). The result is **carried further**: a new version, or someone's own copy that goes its own
way (software). What was found is explained in Learn, with what is still open, and the path starts again. Beside every
step stand the person's name or pen name (social) and a labelled AI that may draft and may not decide. All of it rests
on the open-source way of working, which rests on the technical layer.

**Today on that path:** learn and check work for anyone. Raise, propose and decide work for invited people in the
editor only. Carry further works as a new version; your own copy is being built (task WORKSPACE-2-4).

## 3. The seven kinds

Component names in (d) are from `01-subsystems.md`; see the table at the end.

### 3.1 Software (the ground)

- **(a) Means.** A paper is treated like open-source software: every change is kept with who, when and why; anyone can
  read the history, take a copy and send a correction (I-067, I-069, I-071).
- **(b) Today.** The record in Git (650 commits in the main repository), a Git host anyone can read, 907 validated
  records, a build in English and Farsi, stored releases, an editor that saves to Git. 18 ideas. Opening one paper in the
  editor for invited people is in build, not released. Missing: backup off the machine, a public server that is not a home connection, permanent
  identifiers, your own copy.
- **(c) Target.** Any text or record: read its history, cite a fixed version, copy it, propose a change, with no
  terminal. And the record outlasts us (I-066), which needs archives someone answers for.
- **(d) Needs.** Git repositories and Git host; records store and API; editor and paper workspace; build and publish;
  hosting, backup and independent archives.
- **(e) First step.** One copy of the record off this machine, and one restore from it, tested and written down.
  Until then "an idea outlives its bringer" is not true.

### 3.2 Educational (learn)

- **(a) Means.** Anyone can understand a topic from where they are, in their language, and see what is still open.
- **(b) Today.** 4 courses with 22 steps, 4 check files for the basics pages, 113 wiki pages, 54 people of science, 13 video records
  (9 films allowed on the live site), 191 Farsi translation files. 14 ideas. All AI drafts: no teacher has read a lesson
  and no native speaker has checked the Farsi. Six places with three looks.
- **(c) Target.** One topic page: plain first, deeper on request, video, the people, what is open, and a link to raise
  it. Every paper has "In short" and a topic in Learn (I-068).
- **(d) Needs.** Build and publish; records store (topics, claims); translation; video pipeline; AI under rules (3.6).
- **(e) First step.** One course read by one person who is not the author, with what they did not understand written
  down as issue findings. Not more content.

### 3.3 Forum (raise)

- **(a) Means.** Anyone can ask, doubt or report an error in public, at the place it concerns, and gets an answer.
- **(b) Today.** Four ways to write: comments and typed threads in the editor (invite only), the message service
  (running, closed on the live site), "me too" on problems (designed), invited replies (preview). 74 discussion records
  exist as empty slots, one per idea or decision. 9 ideas. Not one message from another person.
- **(c) Target.** Not a forum site. A thread under an object, typed (error, question, doubt, idea), read by a person
  before it is public, and closed with an outcome: answered, became a change, became a problem, set aside with a reason.
- **(d) Needs.** Identity, roles and review queue (the blocker); message service; editor threads; records store.
- **(e) First step.** One invited reader reports one error on the open paper, and it is answered on the record. The
  form for strangers stays off until D-038's checklist is met.

### 3.4 Collaborative problem-solving (propose and work)

- **(a) Means.** A problem someone raises becomes a proposal, then work, then a result that a person checked, with every
  step public. For a paper the same thing is a change request that states its claims.
- **(b) Today.** 7 problem pages (8 records), 4 proposals, 26 projects, 37 deliverables, 1 finished study, the editor
  with suggestions and accept or decline. 15 ideas. Every role in the chain has been the author.
- **(c) Target.** Two flows, same shape: *problem → proposal → project → result* and *paper → change request with
  claims → decision → version*. Each with an owner and a date.
- **(d) Needs.** Editor and paper workspace; records store; Git repositories (a project is a repository and a path);
  identity and roles.
- **(e) First step.** One change request on the open paper from one invited person, start to end. This is already the
  current build (WORKSPACE-2-4); nothing new to design.

### 3.5 Democratic (decide)

- **(a) Means.** Decisions are made in the open by the people concerned, with reasons, and anyone can see what became of
  them. This is where "civic technology" (I-065) becomes concrete: the users can inspect, question and change the tool.
- **(b) Today.** 42 decision records with reasons, public costs, public provenance, the rule that an AI cannot accept.
  12 ideas. Every decision was made by one person. Who decides once others take part is an open question (Q-012). A
  Polis trial runs locally; one of its three containers is restarting in a loop. No vote, no deliberation, no accounts.
- **(c) Target, in steps.** Now: every decision has a reason and can be objected to. Next: a decision about OSOS is
  proposed, open for comment for a stated time, then decided by the maintainer, who must answer each objection. Later:
  the people who take part decide (I-051). Deliberation on world problems (I-003, I-007) stays research until there are
  people to deliberate.
- **(d) Needs.** Records store (decisions); identity and roles (who may object, who decides); the review queue. A
  deliberation tool only later.
- **(e) First step.** Write the rule of the "next" step on one page, and run one real decision through it with the
  invited people. D-038 itself is a good candidate.

### 3.6 AI (beside every step)

- **(a) Means.** AI does drafting, translating, narrating and building. Each part says which model made it and whether a
  person checked it. AI can also read the record, so people can ask their own assistant about it.
- **(b) Today.** Most text is AI-made and labelled. 100 saved prompts, public AI usage and cost, a read-only MCP server
  (running), `llms.txt`, translation and video pipelines, the rule in the record core that refuses an AI setting
  "accepted". 7 ideas. About 890 records carry no provenance field. There is no way for a page to become "checked by a
  person" (Q-011).
- **(c) Target.** A reader can always tell AI text from checked text, and a person can mark a text checked, with their
  name and date. No AI feature for visitors until that exists.
- **(d) Needs.** Records store (provenance field, the "people decide" rule); build (the shared label, contract C7);
  editor ("who wrote this"); MCP server; identity (who may mark checked).
- **(e) First step.** The check itself: one page, read by the author, marked checked through one command, shown on the
  page. It answers Q-011 by doing it once.

### 3.7 Social: people and following (beside every step)

- **(a) Means.** Credit and continuity. A name or pen name stands beside what a person brought, doubted and carried on;
  others can follow a person, a paper or a problem. This is what lets an idea find its next carrier (I-066).
- **(b) Today.** 1 public person page (the maintainer), pen names and blind review in the editor, 26 editor accounts
  (16 authors, 10 reviewers; as far as I can tell mostly test accounts). 6 ideas. No following, no feed, no notification.
- **(c) Target.** A person page built from the record, not written by hand. A feed file per person, paper and problem.
  The open social web (I-056) only after hosting moves off a home connection, and with care: posts that federate cannot
  be taken back, and some users are at risk.
- **(d) Needs.** Identity and roles (pen names are the hard part); records store (who made what); build (person pages,
  feed files).
- **(e) First step.** A feed file for "what changed on this paper", made at build from public data. One-way, no
  accounts, no moderation.

## 4. What the kinds ask of the technical layer

One table for Codex and me to align on. A dot means the kind cannot work without it.

| Technical component (name in `01-subsystems.md`) | Soft. | Educ. | Forum | Collab. | Democ. | AI | Social |
|---|---|---|---|---|---|---|---|
| Git repositories and Git host (8) | ● | | | ● | | | |
| Records store and API (7) | ● | ● | ● | ● | ● | ● | ● |
| Editor and paper workspace (2c) | ● | | ● | ● | | ● | |
| Identity, roles and review queue (6) | | | ● | ● | ● | ● | ● |
| Message service and its queue (6) | | | ● | | | | |
| Build and publish (8) | ● | ● | | | | ● | ● |
| Hosting, backup, independent archives (8) | ● | | ● | | | | ● |
| Translation (9) | | ● | | | | ● | |
| Video pipeline (10) | | ● | | | | ● | |
| MCP server (7) | | | | | | ● | |
| Deliberation tool (trial only) | | | | | later | | |

Two things stand out. **The records store carries all seven**, so it is the one component that must not fork.
**Identity, roles and the review queue blocks five of seven** and is the least designed (level 1, subsystem 6: "the most
important gap"). If the author asks what infrastructure to build first, my answer is: backup and archives, then
identity.

**Component names.** Codex's `docs/system/02-infrastructure.md` was not in the `codex/infra` worktree when this was
committed (checked 2026-12-18, about 14:30 UTC). The names above are mine, taken from level 1. **They must be aligned
with Codex's names** once that draft exists; where they differ, Codex's names win for the technical layer and this table
is updated.

## 5. Order I propose

1. Backup off the machine and one tested restore (software; unlocks the promise of I-066).
2. One change request and one error report with one invited person on the open paper (collaborative, forum; in build).
3. "Checked by a person", done once (AI).
4. Identity, roles and the review queue, designed (unlocks forum, democratic, social).
5. One course read by an outside person (educational).
6. The decision rule, written, and one decision run through it (democratic).
7. A feed per paper (social).

## 6. Questions for the author, with my defaults

Work continues on the defaults unless you say otherwise.

1. **Are the seven equal, or is it ground, four steps and two companions?** Default: the second. The field on ideas
   keeps its seven values; only the picture changes.
2. **Is "social media infrastructure" a network of our own?** Default: no. People pages and following only; the open
   social web later.
3. **A forum as a place, or a thread under each object?** Default: a thread under each object, always ending in an
   outcome. No general forum.
4. **"Democratic": deciding about OSOS, about world problems, or both?** Default: about OSOS first, by a written rule
   (proposed, open for comment, decided with answers). World problems stay a research project until there are people.
5. **Should "everyone can understand it" be called democratic?** Default: keep your words in the record; in the system
   it is the educational kind, to keep "democratic" for deciding.
6. **What is first?** Default: the order of section 5, starting with backup and identity, not with new features.
7. **May the `infrastructures` field stay as it is?** Default: yes. No rename of `social` or `software` in the data
   until you have answered 1 to 3.
8. **Who is the second person?** Five first steps need one invited person each. Default: you name one or two people you
   trust; until then the steps run with you alone and are marked "not tested by anyone else".
