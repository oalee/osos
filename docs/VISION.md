# OSOS vision: the document every plan and agent brief follows

Written by claude-fable-5-2 (AI) as product lead, 2026-12-11. Not reviewed by a person. Built from the author's own words (memory notes, `dev/questions.yml`, `JOURNEY-WLF.md`, `provenance/direction.md`). If a plan or brief disagrees with this file, the plan is wrong or this file gets changed first, in its own commit. The author overrides everything.

## 1. What OSOS is, and is not

OSOS (Open Source Open Science) is a place where one piece of research can be followed by anyone, from the problem a person has, to what was found, how we know, what it cost and what comes next, and where the people doing the research write it together in the open. The goal is **accessible knowledge**: being allowed to open a paper is not understanding it. OSOS is research and development on ways to get real people to understand (plain text, narrated video, depth on request, maps, translation, a way to speak back), each way judged by whether a real person understood. It is built from Git and existing tools, by one researcher with AI, and it is open itself: every change, decision, AI prompt and cost is public.

It is **not**: a political campaign (the Iran and democracy mission comes later, behind a threat model); a journal or preprint server; a wiki of everything; a showcase of features; a social network; a product with users to grow this quarter. It is not finished and must never say it is. Today it is shared with a few known people only.

## 2. Who it serves

| Person | Hires OSOS to | Passes when |
|---|---|---|
| **Grandma** (any non-academic, on a phone, five minutes) | understand one study without homework | she can say what was found, pressed play, and sent one sentence |
| **The author** (pseudonymous researcher, pays for everything, little time) | write the paper with his supervisor, show his work honestly, and steer many agents without reading logs | he sees what changed since his last visit and judges it from screenshots in ten minutes |
| **The supervisor** (not technical, often on a phone) | read a chapter, comment and suggest, with no account and no Markdown | she opens one link and leaves a comment in two taps; nothing she typed is lost or made public with her name |
| **An Iranian participant** | raise a problem or react without being identifiable | no real name, e-mail, phone or stored address; random name; only totals are published |
| **A developer** | reuse the AI dev workbench on their own project | cloned, configured and showing their own tickets in 15 minutes, with no OSOS content inside |

## 3. Goals to 2027-03-11 (each can be checked)

1. **The phone test passes.** Five non-academics, unhelped, on the live site: all three checks (say the finding, pressed play, sent a message) pass for at least four of five. Then three Farsi speakers on the Farsi case.
2. **The supervisor has really used the editor.** At least ten comments or suggestions from her on one chapter, answered and resolved; zero lost text; her name appears nowhere public (random pseudonym until publication).
3. **The core path is human-reviewed.** Home, both cases and the paper overview carry "reviewed by a person" with a date. Today nothing does.
4. **The paper reads on a phone.** Eight chapters, zero sideways scroll, zero broken figure, section or citation links, measured by `tools/paper_audit.py`.
5. **One problem went the whole way.** Raised, reactions from at least ten guest names, a written synthesis, and the named owner's answer (one of four outcomes) on the promised date.
6. **Three cases from one template** with no code change for the third, one of them not the author's work.
7. **Costs stay honest and small.** Per project and per task, public; server cost filled in; no guessed number. Fable under 15% of tokens; every build task has a spec.
8. **The workbench is its own repository** with a README, and one person other than the author has run it.
9. **Safety before reach.** A written threat model exists before the link is shared beyond known people or any Iran-related write path opens.

Not goals this quarter: public sign-up, all languages, live opinion maps, claims and consensus measurement, DOIs.

## 4. Principles (the author's corrections, as rules)

1. **Explain itself first.** Every entry page opens with "OSOS: Open Source Open Science" and one plain sentence, then the case. Never a menu of the platform.
2. **A story, not a database.** No kind labels, counted rows, ticket codes or record cards on the reader's path.
3. **Depth on request, beside the story.** No level tabs, no click-through "simple explanations", no Learn view, no forced basics menu. Audience versions (plain, standard, expert) are one quiet page-level switch.
4. **Video first, text always.** Video with sound and captions is the main explainer; transcript and text always exist. Images only when they teach; no decorative images.
5. **Nothing hard-coded.** Order and text live in data (`case.yml`, problem files, the graph). If a second project cannot use it, it is not done. No global numbers: slugs, search, neighbours.
6. **No pointless variants.** An option exists only if it answers a real question the author has. One direction, drop losers the same day. No "two wordings".
7. **Problems are about the world.** "I can't tell what is true about Iran online" is a Problem. "Language switch crashed" is a technical issue and lives in the workbench, never on the map.
8. **Writing is double-blind.** Everyone in the editor has a random pseudonym until the paper is published; guests get random names. The link between name and person is private.
9. **Reuse, then fork, then build.** Git is the record for everything public. A new service needs a reason one maintainer can live with.
10. **Honest by default.** One "AI draft" line per page until a person reviewed it; every number carries its source; unknown says "not given yet"; no promise or date in the author's name; no "not open yet" dead ends (hide what does not work).
11. **Transparent money.** Cost per project and per task, who paid, AI tokens at list price next to the flat subscription. The maintainer has a public CV page under his pseudonym.
12. **Localization is a project, not a section.** English is the source. "Localization (Farsi first)" covers the case and the video now; site-wide translation waits. Right to left must be real, and a native listener judges before anything is called ready.
13. **Light and dark always. Phone first** (375 px), then 1366 px.
14. **The workbench is a separate open-source project**: single user now, every answer and click records `by` so it can become collaborative later. Nothing OSOS-specific is baked into it.
15. **Decide, do not stall.** Fable decides and records it so the author can undo it. But see section 8 for the four things nobody decides for him.

## 5. The shape of the platform

One sentence: **a project is a folder in Git; the case page is its front door; everything else is depth behind that door or a way to speak back through it.**

```mermaid
flowchart TB
  subgraph Read["Reader side (public, static, from Git)"]
    Home["Home: name, one sentence, first case"] --> Case["Case page per project (case.yml): problem, video, findings, study, next, cost, your turn"]
    Case --> Paper["Paper and reading: overview, plain, full chapters, method and data"]
    Case --> Map["Projects and map: one item in the middle, its connections"]
    Case --> Fin["Finances: per project, per task"]
    Video["Video pipeline: script, voice, captions"] --> Case
    Loc["Localization (Farsi first)"] --> Case
    Loc --> Video
  end
  subgraph Write["Speaking and writing side (small services, private queues)"]
    Say["Say something / me too / build on this (guest, random name)"] --> Queue["Moderation queue"]
    Problems["Problems: raised, reactions, synthesis, owner's answer"] --> Queue
    Editor["Editor: comments, suggestions, typing together (invite, pseudonym)"]
  end
  Case --> Say
  Case --> Problems
  Problems --> Proposals["Proposals and projects"] --> Case
  Paper <--> Editor
  Queue -->|approved| Git[("Git: one repo per project, every version, frozen builds")]
  Editor -->|commits| Git
  Git -->|build, then publish.sh| Home
  Git --> MCP["MCP and API: read-only, same public data"]
  Bench["Dev workbench (own project): decisions, review, queue, costs"] -.steers.-> Git
  Bench -.shows.-> Queue
```

**Lifecycle of a project (added 2026-12-11, spec `docs/PLAN-2026-12-11-DELIVERABLES.md`).** Each step is a versioned file in the project's own Git repository, so the history is public. Roles: proposer, funder, deliverer (a person or an AI agent, always named as such), verifier (a person), the public (consulted). One person may hold several roles; the record says which, and "delivered and approved by the same person" is shown (default, the author may override).

| Step | Record |
|---|---|
| 1 Problem or requirement | `site/problems/<id>.yml`, graph records of kind problem, stories, goals |
| 2 Proposal | `<slug>-proposal.md`, front matter `answers:` (at least one link to step 1), checked |
| 3 Consultation | open at every step; blocks only if the proposal says `consultation.blocking: true` |
| 4 Funding | `funding:` list in the proposal; public pledges, no payment processing |
| 5 Delivery | `deliverables.yml`, status `building`, then `ready` with evidence and test steps |
| 6 Verification | a person tries it (the project page, section Deliverables; on the local preview Approve / Request changes) |
| 7 Approve or changes requested | `approved`, or `sent_back` with a note, back to step 5 |
| 8 Done | every deliverable approved; a person may set the project to `done` |

- **Case and explanations** are the spine. Every other part is reached from a case or feeds one.
- **Paper and reading** is depth: the same Markdown the editor writes, shown for reading. The thesis is presented in the explanation style now and transformed later.
- **Writing** (editor) and **reading** share one file and one paragraph address; review marks never reach the public build.
- **Problems** come before proposals; a proposal answers a problem; a project carries a proposal out; its case reports back. This loop is the democratic layer. Opinion maps (Pol.is) attach later, at about thirty participants.
- **Finances, versions and Git** are the trust layer: what it cost, what changed, who changed it. **MCP** exposes only what is already public. **The workbench** is how the author steers; it is not part of the public site.
- **Video and localization** are pipelines that take a case script in and give a watchable, listenable version out.

## 6. The hardest problems, and how to handle each

| Problem | Why it is hard | Handling |
|---|---|---|
| **Understanding is unmeasured** | Everything so far was judged by agents, not by a reader | The phone test is the only success measure for the reader side. After each test, the failure is the next task and nothing else is |
| **AI drafts read as facts** | No sentence on the site is human-reviewed; a stream reported "fact-checked" two and a half minutes after starting | "Checked" names what was opened and by whom. Numbers are checked at the original source, not at our own AI page. Review queue in the workbench; goal 3 |
| **Anonymity against manipulation** | Verifying people identifies them; not verifying invites coordinated voting | Pre-moderation, rate limits, no stored addresses, random names, results worded "what participants said". No identity checks. Threat model before reach (goal 9); home hosting stays an open risk the author accepted for now |
| **The supervisor's name** | Public Git plus suggestions equals her name in history | Pseudonym at invite; `.review/` private; real names only at publication, with her consent |
| **Live typing in rich text** | Markdown and rich text do not share a structure | Source view live first; rich text keeps autosave if it jumps after two fix rounds. Do not sink a day into it |
| **Local build equals live** | The public server serves the build folder: stream C's unreviewed Problems page was reachable publicly at 09:10 today; a commit named `--dry-run` went live yesterday | Build into a staging folder; only `publish.sh` copies to the served folder, after review. Until that exists, one builder builds at a time and says so in the log |
| **Six streams, one working tree** | Uncommitted edits from several agents sit together; stream E touched files it does not own | Worktree per stream, merge by the owner (section 8) |
| **Cost** | About 680 million tokens and 7 author hours in two days, most of it on things since dropped | Spec before build, depth before breadth, budgets in section 8 |
| **One person** | Every queue, review and moderation step ends at the author | Batch his work into one ten-minute sitting per day in the workbench; never design a step that needs him daily |
| **Too many surfaces** | Old `/fa/` site, Explorer, variants, history views, `/versions/` (now 404) are live and unowned | Each surface has an owner stream or is unlinked and removed. No orphan pages |

## 7. What the UX should feel like (testable)

- **Ten seconds:** at 375×667 the name, one sentence, the case question and a play button are visible without scrolling.
- **Five minutes:** a case is at most 450 words before any depth, under six phone screens, one address, one video shown once.
- **One place to look:** depth opens as one panel (desktop) or one sheet with "Back to the case" (phone); the story never moves or reloads.
- **Every number is a link** to the sentence it comes from, with only that sentence highlighted.
- **Speaking back is two taps and a sentence**, and the page answers "Received at 21:40. A person reads it." Nothing a visitor typed shows before approval.
- **Commenting never needs** Save, a pop-up, a paragraph number, an account or another program.
- **Calm pages:** one status line, five footer links, no chips, no counts, no codes, no "coming soon".
- **No sideways scroll anywhere at 375 px**; tables and equations scroll inside their own box; light and dark both readable.
- **Farsi is right to left end to end**, including captions and sheets, and sounds right to a native listener.
- **The workbench opens on "Since you were here"**: what went live, what was decided for him, what needs him; each with a screenshot; every click undoable; an answer shows as saved or it shows an error.

## 8. How agents are managed

**Roles.** *Fable* decides: vision, diagnosis, specs, what to stop, final review; reads text and screenshots only; at most two passes per stream (spec, review). *Opus* reviews plans and checks facts at sources when Fable has not written the spec. *Sonnet* builds from a spec. *Haiku* does mechanical work: screenshots, sweeps, file moves, list edits, applying hand-offs. The coordinator session dispatches and logs; it does not diagnose big UX complaints itself, it hands them to Fable.

**The loop, every task:** plan (why, for which person in section 2) → spec (files owned, done-when with named screenshots, stop-when) → build in the stream's worktree → verify by screenshot at 375 and 1366, in `dev/shots/<date>/<stream>/` (never in a temporary folder) → Fable review (at most five defects, one fix round) → one publish per stream through `publish.sh` → the result with its screenshot in the workbench. A task without a done-when is not started.

**Ownership and hand-offs.** A file has one owner stream per day, listed in the plan. Need something elsewhere: write it in `dev/handoff/<owner>.md`; the owner or Haiku applies it. Shared registries (`repos.yml`, `myst.yml`, `graph.yml`, `projects.md`, `locales/`) belong to the coordinator, not to whoever needs them. Each stream has its own worktree and commits only its own files; nobody builds into the served folder. Log every start and finish with `dev/log.py`. `build-sites.sh` = staging, preview at http://127.0.0.1:8094, only `publish.sh` goes live.

**Ask the author only for** what cannot be undone or is his alone: anything newly public (a write path, a wider audience), money, identity (names, pseudonym links, what is published about a person), and deletions of history. Everything else: decide, record it in the Decisions tab with the reason, continue. His typed notes are answers: if a note does not fit an option, save the note as the answer and act on it (A-017, A-018 and A-020 were saved with an empty choice; A-020's note was lost).

**Token rules.** Fable: specs and reviews only, never code, never whole logs. No Opus plan review when a Fable spec exists. One fix round, then ship or cut. A stream that finishes stops; it does not invent work. No task starts because a lane is free. Per-task cost is recorded, and a task that passes twice its estimate stops and reports.

**Failures seen, and the rule that prevents each.**
- *Overclaiming* ("verified" from link checks, "fact-checked" in minutes, "live" without a screenshot): a claim names its evidence or is not made. Reports say what was not checked. Evidence lives in the repository: review screenshots kept in `/tmp` are already gone.
- *Accidental publishes*: staging folder, `publish.sh` only, a dry run that cannot publish, public write paths only on the author's yes.
- *Answers not saving*: the workbench has a test that types a note with no option and reads it back from `questions.yml`. It runs before any other workbench work.
- *Breadth over depth*: one path made good before a second surface; the STOP list below is enforced by the coordinator.

## 9. Roadmap

- **Now (this week).**
  1. Staging build and the answer-saving test (coordinator, before anything else is published).
  2. A: case template, home, case list. B: Taiwan as the second case, after a real source check. F: paper on a phone to zero faults.
  3. C: one problem end to end with guest names. D: source view live plus pseudonyms (A-017, A-019).
  4. E: the Farsi listening page and `case.fa.yml`, so the author can judge in five minutes.
  5. The phone test with one person (the author, ten minutes). Its failure sets next week.
- **Next (to mid-January).** *I: workbench review* first: split it into its own repository, fix "since you were here", review queue for AI drafts, costs per task. *G: connections* (`docs/CONNECTIONS.md` when it appears): how case, problem, proposal, paper paragraph and editor link to each other, one address scheme; it must simplify, not add a surface. Human review of the core path. Supervisor's first real session. Farsi case and video after a native listener. Audience switch on the case page (plain and standard only).
- **Later.** *H: concepts* (prerequisite ideas as reusable short explanations with video, the "two things to know first" of every case). Public "say something" after the threat model. Typing together in rich text. Opinion maps at thirty participants. Outside projects opening themselves. Claims and counter-claims. More languages. Collaborative workbench.
- **Stop.** New voices or video pipelines before anyone has listened. Rich-text live sync beyond its time box. History of ideas (river, tree). Variants and `/variants/`. Explorer features beyond "centred on one item". MediaWiki, Pol.is, Forgejo sign-up, Zenodo. Site-wide Farsi (`/fa/` old site: unlink it). Finances depth beyond per-task. Q&A and FAQ growth. Any second problem, third case or new project page until the phone test passes.

## 10. The six running streams, judged

| Stream | Verdict | How |
|---|---|---|
| **A** Case template | **Keep** | It is the spine. Apply F's hand-off (`paper.css/js` in the shell). Farsi case last, marked AI draft |
| **B** Taiwan case | **Adjust** | Do not call it fact-checked: it was checked against our own AI pages in minutes. Fable or Opus opens the original source for every number before it is published |
| **C** Problem → proposal | **Adjust** | Its page went public before review: take it out of the served build until reviewed. Use guest users with random names (A-018), not "opens soon". Fix answer saving in the dashboard first, since C owns it today |
| **D** Typing together | **Adjust** | Finish source view live, saving and outside changes. Cut rich-text live sync. Add random pseudonyms. Then stop until the supervisor has used stage 1 |
| **E** Farsi and video | **Adjust** | Listening page, `case.fa.yml`, Taiwan video: yes. Two new voices: stop until the author has listened. Return the shared files it edited to the coordinator |
| **F** Paper on a phone | **Keep** | Finish to zero faults, list text problems for the author, stop |
