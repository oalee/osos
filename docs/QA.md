# OSOS questions and answers (Q&A) and FAQ: design

How anyone asks a question in OSOS, how answers are built from sourced claims and checked by a person, how value questions go to a Pol.is discussion, and how frequently asked questions (FAQ) are curated from all of this.

- **Status:** design draft, 2026-12-10. Written by AI (claude-opus-5-5) from the author's direction; not yet reviewed by a person. Nothing here is built.
- **Author's direction:** "maybe we can start with QA, and pol.is connector"; "questions and answers and FAQ"; earlier: "how we chose X … would be a link to a RQ and Answer pair", "answer has claims"; everyone must be heard; accessible knowledge for everyone.
- **Builds on:** docs/DESIGN.md sections 0, 1a, 2, 4, 4a, 5, 5a; docs/UX.md personas (section 2), US-35, US-60–US-64, US-106, J4, J7, migration step M4; site/decisions.md (records Q-…, claims `D-001/C1`); site/map/graph.yml and tools/idea_map.py, tools/api.py, mcp/server.py.
- **Records it answers or advances:** `osos/Q-013` (how can anyone be heard), `osos/Q-011` (verification), `osos/I-003` and `osos/I-012` (Pol.is), `osos/I-002`, `osos/I-004` and `osos/Q-009` (certainty; not answered here).
- **Story numbers:** US-120–US-139 are reserved for Q&A and US-140–US-149 for FAQ.

## 1. What a question and an answer are

### 1.1 Question

A **question** is a record (kind `question`, letter Q, as today) asked by anyone, in plain words, about something.

- **Who:** anyone, without an account. Shown as a chosen pseudonym or "a reader". The author's own questions and today's Q-records are the same kind.
- **About what:** a topic, an item (project, claim, bug, paper, proposal, record) or nothing yet (the triage step attaches it).
- **Type** (suggested by AI at triage, set by a person), because it decides where the question goes:

| Type | Example | Goes to |
|---|---|---|
| `fact` | "Do bots really change what people talk about?" | An answer built from claims |
| `explanation` | "What is propaganda, in simple words?" | An answer that links the wiki article |
| `how-we-chose` | "Why does OSOS use MyST?" | The **decision** that answers it (the existing Q → D pair, `answers` link). The decision's claims are the answer's claims |
| `values` | "Should OSOS let people stay anonymous?" | A **Pol.is discussion** (section 4.2); its results become claims about what participants think |
| `research` | "Did WLF hashtags spread faster from diaspora accounts?" | Answer "not known yet" plus a **research question** or **proposal** (`became` link) |
| `error` | "This number on the paper page is wrong" | The error-report path of US-35; becomes a challenge or a problem record |

- **Question status:** `open` (no answer) · `drafted` (only an AI draft exists, not shown as an answer) · `answered` (a person checked an answer) · `accepted` · `contested` · `duplicate` (points to the original) · `moved` (became a research question, proposal or discussion; points there).

### 1.2 Answer

An **answer** belongs to one question and is made of **claims** (DESIGN.md section 4). It has three layers, matching the reader setting (UX.md 5.4):

1. **Short answer:** at most 50 words, D-001 "Easy" rules (about 15 words per sentence, everyday words). This is what P-1 sees first and what the FAQ shows.
2. **Full answer:** a few paragraphs at "Standard", each key sentence tied to a claim.
3. **Claims:** each one sentence with its source (a work, a DOI or URL, or an OSOS item), its counter-claims (with source and status: open, addressed, accepted), and optional certainty.

Claim IDs follow the decision pattern: `qa/Q-17/A1/C2`. A claim that is reused elsewhere is promoted to a graph claim (`claim/<slug>`) and the answer links to it with `supports`, so one claim has one history across answers, decisions and proposals.

**Answer status** (on the answer, shown in words, never only as a colour):

| Status | Meaning | Shown to readers as |
|---|---|---|
| `ai-draft` | Drafted by an AI model; no person has checked it | Not shown as an answer; the question page says "An AI draft is waiting for a person to check it" with a link to read the draft, labelled |
| `checked` | A named person (or pseudonym) checked every claim against its source (the checklist in 4.1) | "Answered by <name>, checked <date>" |
| `accepted` | The asker said it answers the question, or, if the asker is gone, a second person who did not write it confirmed it | "Accepted" |
| `contested` | At least one counter-claim was raised, approved by a moderator and not yet addressed | "Contested: 1 open objection" with a link to it |
| `superseded` | Replaced by a newer answer; still reachable by version | Hidden from the current view (DESIGN.md 5a) |

"Accepted" means *the answer helped the asker*. It says nothing about truth and never changes certainty (vision: "Popularity never changes a certainty rating").

### 1.3 Certainty

The vision (site/vision.md, Living knowledge) asks to show how sure we are, using the IPCC's calibrated language as the example, and to keep three things separate: strength of evidence, agreement among experts, public opinion.

- **Per claim, optional:** `likelihood` from the IPCC terms (virtually certain 99–100%, very likely 90–100%, likely 66–100%, about as likely as not 33–66%, unlikely 0–33%, very unlikely 0–10%, exceptionally unlikely 0–1%), and `confidence` (very low to very high) from `evidence` (limited, medium, robust) × `agreement` (low, medium, high) [S10]. Each rating carries `rated_by`, `rated_on` and `method`.
- **Default is "not rated".** Who may rate is open (`osos/Q-009`). An AI never assigns a rating; it may quote a rating from a source (for example an IPCC report), with the source.
- **Per answer:** no computed score. The short answer may use calibrated words only if they come from a rated claim it cites ("Scientists say it is *very likely* that…").
- **Public opinion** from a Pol.is discussion is a separate claim with `basis: opinion` (section 4.2). It is shown next to, never folded into, certainty.

### 1.4 When a question becomes something else

```
question ──type fact/explanation──▶ answer (claims)
         ──type how-we-chose──────▶ decision (answers link; existing Q→D pair, e.g. osos/Q-001 → osos/D-001)
         ──type values────────────▶ discussion (Pol.is) ──results──▶ opinion claims ──▶ answer / decision / proposal
         ──type research──────────▶ research question or proposal (became link); answer says "not known yet; being studied in <link>"
         ──same as an existing one─▶ duplicate-of (counts as "asked again"; feeds the FAQ)
```

A question that moves keeps its page and URL; the page says where it went and why.

### 1.5 FAQ

An **FAQ** is a curated, versioned list of questions for one scope: an item (topic, project, proposal, paper) or OSOS itself.

- **Built only from Q&A records.** Every FAQ entry points to a question with a `checked` or `accepted` answer. No FAQ entry exists without a full, claim-based answer behind it.
- **Each entry:** the question, the short answer (at most 50 plain words, normally the answer's short layer), and "Read the full answer" linking to the question page.
- **Why it is there, said on the page:** `picked` (by a named person), `most-asked` (count of the question plus its duplicates), or `most-viewed` (only once privacy-preserving counts exist; there are none today). Every entry also says who approved it and when.
- **AI may propose** entries, for example by clustering repeated questions; a person approves. Proposals appear in the moderation queue, never directly on the site.
- **Versioned in Git** like everything else; the FAQ page shows its last change and links its history.
- **Shown** as "Common questions" on item pages (above "Questions about this") and as a site FAQ for OSOS (in the Take part / About area, UX.md 9.4).

## 2. Reuse first: existing open tools

Criteria from DESIGN.md: Git as the record (principle 1), claims with sources (section 4), pseudonymity and no account (principle 6, D-003, P-6), moderation for a public write path, right-to-left and Farsi (section 11), scale (principle 5), and what one maintainer can run.

| Tool | Licence, stack | Git record | Claims with sources | No account / pseudonym | Moderation | RTL | One maintainer | Fit |
|---|---|---|---|---|---|---|---|---|
| **Discourse + Solved** [S1] | GPL-2.0; Ruby, PostgreSQL, Redis | No (database) | No: an answer is one post marked as the solution | Accounts needed; anonymous mode exists for signed-in users | Strong (approval queue, flags, trust levels) | Yes | Heavy server; frequent upgrades | Good forum, wrong record. Solved is bundled with core; topic author or staff marks a solution |
| **Apache Answer** [S2] | Apache-2.0; Go, React; one binary or Docker | No (database); edits are versioned in the database | No: votes and accepted answers only | Login-based access in the docs read; anonymous posting not documented | Admin, moderator and user roles; review queue not confirmed in the pages read | Translations by the community; RTL not confirmed | Light to run | Closest ready-made Q&A, but answers are posts, not claims, and the record is a database |
| **Question2Answer** [S3] | GPL-3.0; PHP, MySQL | No | No | Allows anonymous questions (setting) | Basic | Partial | Light | Last release 1.8.8, July 2023: slow maintenance. Not recommended |
| **Stack Exchange model** [S4] | Proprietary software; content CC BY-SA 4.0 | No | No (votes, accepted answer, duplicate closing, edits) | No | Strong, community-run | Yes | Not self-hostable | **Reuse the patterns**, not the software: duplicate closing, one canonical question, edit history, accepted answer |
| **MediaWiki talk pages + DiscussionTools** [S5] | GPL-2.0; PHP | Wiki revisions in a database (would be mirrored to Git if the wiki trial chooses MediaWiki) | No | Logged-out editing is possible but historically exposes the IP address: a risk for P-6 | Strong (patrol, revert, abuse filter) | Yes | Medium | Good for "talk about this article" if MediaWiki wins `osos/E-016`. Flow (StructuredDiscussions) is unmaintained and closed to new deployments [S6] |
| **Forgejo issues and pull requests** (already running) | MIT/GPL; Go | Issues in a database; **pull requests are Git** | No | Account needed | Yes (review, merge) | Yes | Already run | Not for P-1. **Reuse pull requests as the moderation queue** once there is more than one moderator |
| **Wikidata / Scholia claim model** [S7] | CC0 data; Wikibase | — | **Yes**: statement + references + qualifiers + rank (preferred, normal, deprecated with a reason, "statement disputed by") | — | — | — | — | **Reuse the data model** for claims, and link topics to Wikidata items. Deprecated statements are kept, not deleted, which matches DESIGN.md 5a |
| **Pol.is** [S8, S9] | AGPL-3.0; Docker stack (Node, PostgreSQL, Python, Rust services) | Export to CSV, which can be committed | Gives agreement per statement and opinion groups, not claims | Anonymous participants (integer IDs in exports) | Built-in statement moderation | Not checked | Self-hosting is heavy | **Connect, do not build**: the deliberation layer for value questions (section 4.2) |

**Recommendation: build a thin Q&A layer on what OSOS already has, and connect Pol.is.**

- **Build (small):** a no-account Ask form with duplicate search, a private moderation inbox, question and answer files in Git, validation in tools/idea_map.py, pages and API from tools/api.py, read tools in mcp/server.py. Reason: every candidate keeps answers in a database as posts; none models claims with sources and counter-claims; most require accounts. Adopting one would split the record in two and still leave the claims model to build.
- **Reuse patterns and models:** Stack Exchange (canonical question, duplicates, accepted answer), Wikidata (statement, reference, rank, deprecated with reason, disputed by), IPCC language for certainty.
- **Reuse tools:** Git and publish.sh's privacy gate; Forgejo pull requests as the moderation queue later; Pol.is for deliberation (hosted for a low-risk pilot, self-hosted for anything sensitive).
- **Revisit** if threaded talk becomes a real need: MediaWiki DiscussionTools (if the wiki trial chooses MediaWiki) or Discourse, linked by item ID, never as the record of answers.
- Record this choice as an exploration (principle 0, DESIGN.md 4a), for example `osos/E-018 Q&A on Git versus a Q&A product`.

## 3. User stories

Priority: Now (first slice, section 7), Next, Later. Status on 2026-12-10: all missing.

### 3.1 Q&A (US-120–US-139)

| ID | Story | Acceptance criteria | Priority |
|---|---|---|---|
| US-120 | As P-1, I want to ask a question in one minute without an account, so that I can be heard | One field ("Your question"), optional name to show, optional "How can we tell you?"; works without JavaScript and at 375 px with large text; no captcha that needs a third party; sending shows the question's tracking link and what happens next in plain words ("A person reads every question. This usually takes N days."); median time from opening to sent under 60 seconds in the test (T-QA1) | Now |
| US-121 | As P-6, I want to see existing answers before I ask, so that I do not wait for something already answered | While typing (or after pressing Ask without JavaScript), up to 5 similar questions and items appear with status; "This answers my question" counts as asked again (`duplicate-of`) and opens it; "Mine is different" continues; the check runs on a static index in the browser, nothing is sent until Send | Now |
| US-122 | As P-1, I want the answer in plain words first, so that I understand it | The question page shows the short answer first (≤ 50 words, D-001 Easy), then "Read more" for the full answer, then the claims; status line after the first sentence (UX.md US-01); readable at 375 px | Now |
| US-123 | As P-3, I want to see the claims and sources behind an answer, so that I can judge it | Every key sentence of the full answer links to its claim; each claim shows one sentence, source (title, author, year, link or DOI), counter-claims with status, certainty or "not rated", and whether a person checked it; a claim has its own URL | Now |
| US-124 | As P-5, I want to challenge a claim, so that a wrong answer gets fixed in the open | "Challenge this claim" on every claim; fields: what is wrong, a source (optional, encouraged), name to show; goes to the moderated queue; once approved it appears as an open counter-claim and the answer shows "Contested"; the answerer replies, revises or rejects with a reason; every step is a commit; the challenger is credited | Now (form and display); Next (reply flow) |
| US-125 | As P-6, I want to be told when my question is answered, without giving my identity, so that I am not speaking into a void | Each question has a public Atom feed and a private follow link shown once after asking; email is optional, kept only in the private inbox, never in Git, deleted 30 days after the question closes; one message per status change | Next (feed Now) |
| US-126 | As P-9, I want to draft an answer from OSOS sources, so that people get answers faster, while a person must check it (`osos/Q-011`) | The drafter reads only OSOS items and cited works through the API; every claim it writes has a source that resolves and a short quote from it; output status is `ai-draft` with model, date and the verbatim prompt saved in provenance; the validator rejects a draft with an unsourced claim or a dead link; a draft never counts as an answer and is never in the FAQ until a person checks it | Now (local) |
| US-127 | As P-3 or P-5 (checker), I want a short checklist to check an AI draft, so that "checked" means something | For each claim: source opened, quote found, claim says no more than the source, counter-evidence looked for; plain-language check of the short answer; the checker's name or pseudonym and date are recorded; any unchecked claim keeps the answer at `ai-draft` | Now |
| US-128 | As P-6, I want a question about what we should do to go to a discussion, so that my view counts without a fight | A `values` question shows "This is a question about values. It will be discussed." and the discussion's status; when open, the Pol.is discussion is on the question page (US-60); until then "Discussion is not open yet" with the Ask form (US-63) | Next |
| US-129 | As P-6, I want to see what came of a discussion, so that I know I was heard | After closing: participants, statements, statements most people agree on, statements that divide, opinion groups, all as plain words with numbers; the raw export is downloadable from Git; each result claim links back to the discussion; the question or decision that used it links to it (US-61, US-64) | Next |
| US-130 | As P-3, I want to turn a question nobody can answer yet into a research question or proposal, so that it gets studied | "Not known yet" is a valid answer with sources showing the gap; a moderator can mark the question `moved` with a `became` link to a new research question or proposal (prefilled from the question, US-70); the original question page links there | Next |
| US-131 | As P-1, I want "Questions about this" on the page I am reading, so that I can ask in place | Every item page (once UX.md M2 exists) shows up to 3 answered questions, a count, and "Ask about this", which prefills `asks-about` | Next (Explorer panel Now) |
| US-132 | As P-6, I want to see what happened to my question, even if it was not published, so that I trust the process | The tracking link shows: received, waiting, published, merged as a duplicate of <link>, moved to <link>, or not published with a reason from a fixed list (spam, personal data, off-topic, abuse); no reason is shown publicly | Now |
| US-133 | As P-6 (asker), I want to say whether the answer helped, so that unhelpful answers get improved | The private follow link offers "This answers my question" and "Not yet: what is missing?"; the second goes to the queue; acceptance is labelled "helped the asker", never as "true" | Next |
| US-134 | As P-9, I want to read a question with its answer, status and certainty, so that I cite it honestly | `/api/qa.json` and an MCP tool `get_question` return ID, URL, version (commit, date), question, short answer, status, `reviewed` (true only when `checked` or `accepted`, with by whom), claims with sources and certainty, open counter-claims; drafts are returned only with `status: ai-draft` | Now |

### 3.2 FAQ (US-140–US-149)

| ID | Story | Acceptance criteria | Priority |
|---|---|---|---|
| US-140 | As P-1, I want the common questions about OSOS in one place, so that I understand what it is in two minutes | A site FAQ page; 5–10 entries; each a question and a short answer of at most 50 plain words; "Read the full answer" goes to the claim-based answer; every entry says why it is listed and who approved it | Now |
| US-141 | As P-1, I want "Common questions" on a topic or project page, so that I get quick answers where I am | Up to 5 entries above "Questions about this"; only entries with a `checked` or `accepted` answer; same entry format as US-140 | Next |
| US-142 | As the author (moderator; not yet a persona), I want to pick and order FAQ entries, so that the most useful ones come first | A file per scope in Git; adding, removing or reordering is a commit that names who and why; the page shows the last change and history | Now |
| US-143 | As P-9 (drafter), I want to propose FAQ entries from repeated questions, so that the FAQ follows what people actually ask | Proposals list the cluster (question IDs and counts) and a draft short answer taken from an existing answer; they go to the queue; nothing appears on the site until a person approves; the approval is recorded | Next |
| US-144 | As P-3, I want to see when an FAQ answer changed and why, so that I can trust a short answer | The entry links to the history of the FAQ file and of the full answer; a changed full answer marks the FAQ entry "check the short answer" until a person confirms it | Next |

## 4. Flows

### 4.1 Ask → match → draft → check → publish → challenge → revise

```
 P-1 types a question (search field "Ask", item page "Ask about this", or footer link)
   │
   ▼
 MATCH (in the browser, static index: questions, answers, items)
   ├─ "This answers my question" ──▶ open it; record "asked again" (count only, no text)
   └─ "Mine is different" ──▶ SEND (no account; optional name and contact)
   │
   ▼
 PRIVATE INBOX (not public, not in the public Git)
   │  automatic: length and link limits, honeypot, rate limit, personal-data flags,
   │             AI pre-triage = suggested type, topic, duplicates, spam score (advice only)
   ▼
 TRIAGE BY A PERSON (the author for now)
   ├─ reject (reason code) ─────────────▶ tracking link shows the reason
   ├─ duplicate ────────────────────────▶ duplicate-of link; counts toward the FAQ
   ├─ how-we-chose ─────────────────────▶ link to the existing decision (answers)
   ├─ values ───────────────────────────▶ flow 4.2
   └─ accept as fact / explanation / research
          │  commit: qa/<scope>/Q-n.yml, status open; publish.sh privacy gate
          ▼
 DRAFT ANSWER
   ├─ by a person ─────────────┐
   └─ by AI (P-9) ── validator: every claim sourced, every link resolves, quote present
          │ status ai-draft; question status drafted; provenance saved
          ▼                    │
 HUMAN CHECK (checklist, US-127) ◀┘
   ├─ fails ──▶ edit or discard; stays ai-draft
   └─ passes ─▶ status checked; question answered; commit names the checker
          ▼
 PUBLISH (build → pages, API, feed; asker notified)
          ▼
 ASKER: "helped" ──▶ accepted   │  "not yet" ──▶ back to the queue
          ▼
 CHALLENGE (anyone, on a claim) ──▶ inbox ──▶ moderator approves ──▶ open counter-claim; answer contested
          ▼
 REVISE (answerer or another person)
   ├─ claim corrected or removed ─▶ new answer version (commit); counter-claim "accepted"
   ├─ claim stands, with reply ───▶ counter-claim "addressed: <how>"
   └─ answer replaced ────────────▶ old answer superseded (reachable by version)
          ▼
 when no counter-claim is open: contested → checked (or accepted if it was)
```

### 4.2 Question → Pol.is discussion → results become claims and records

```
 values question (or a contested claim whose disagreement is about values, or a proposal that needs consent)
   │
   ▼
 PREPARE (person)
   │  discussion node in Git: discussion/<slug>, status planned, discusses <question>
   │  seed statements: 10–20, from the question and both sides of its claims;
   │  AI may propose seeds; a person approves; risk check (who could be harmed by taking part?)
   ▼
 CHOOSE HOST
   ├─ low-risk topic ─────────▶ hosted pol.is (pilot)
   └─ sensitive topic ────────▶ self-hosted Polis only after a threat model;
                                 nothing Iran-related before proposal/digital-democracy-iran's threat model is done
   ▼
 OPEN: embedded on the question page; anonymous; agree / disagree / pass; short statements; no replies (US-60)
   │  statement moderation in Pol.is by the author
   ▼
 CLOSE (date announced at opening)
   │  export CSV: summary, comments, votes, participant votes (anonymous IDs) [S9]
   │  commit to data/discussions/<slug>/ (CC BY 4.0), status closed
   ▼
 IMPORT (tools/polis_import.py)
   │  computes: participants, voters per statement, agree/disagree/pass shares overall and per opinion group
   │  writes: summary.md (plain words + numbers) and claims with basis: opinion, e.g.
   │   "In discussion <slug> (2027-02, 214 self-selected participants), 81% of 190 voters agreed: '…'"
   │  source = the export in Git; never a certainty rating; self-selection stated every time
   ▼
 USE (person)
   ├─ answer to the values question cites the opinion claims (and factual claims beside them)
   ├─ a decision's "How it was decided" links the discussion (US-64)
   ├─ statements that reveal a factual dispute ──▶ new fact questions
   └─ statements proposing action ──▶ ideas or proposals (became / addresses)
   ▼
 status summarised; participants see the outcome on the question page (US-61, US-129)
```

## 5. Data model and where it appears

### 5.1 Files and IDs

- **Scope.** A question about a project is scoped to it (`wlf-propaganda/Q-3`). A question about general knowledge or a topic is scoped to a new project `qa` ("Questions and answers", repository `osos/qa`, `supports osos`): `qa/Q-17`. This keeps the existing ID rule (DESIGN.md 4). Note: `qa/Q-n` grows like a global number, against principle 5; acceptable for the slice; later split by main topic (`qa-science/Q-n`) or move to slug IDs. Open question for the author.
- **One file per question** (decisions.md is already 1.5 MB as one page): `site/qa/<scope>/Q-<n>.yml`, holding the question, its answers and their claims. Today's Q-records in decisions.md stay where they are and are rendered by the same question template; moving them is a later migration.
- **Answers** are numbered inside their question (`qa/Q-17/A1`), claims inside their answer (`qa/Q-17/A1/C2`), like `osos/D-001/C1`. No global answer or claim numbers.
- **FAQ:** `site/qa/faq/<scope>.yml` (`osos.yml` for the site FAQ; a project slug, `topic/<id>` or any item ID).
- **Discussions:** node list `discussions:` in graph.yml; exports in `data/discussions/<slug>/`.
- **Inbox:** `data/qa-inbox/` locally, git-ignored and outside the build; never published.

### 5.2 Example question file

```yaml
id: Q-17
scope: qa
kind: question
type: fact                      # fact | explanation | how-we-chose | values | research | error
status: answered                # open | drafted | answered | accepted | contested | duplicate | moved
audience: general
title: "Do bots really change what people talk about?"
asked: 2026-12-12
asked_by: "a reader"            # pseudonym as given; never an email or IP
asks_about: [topic/computational-propaganda, bug/manipulation]
via: "item page bug/manipulation"   # where the Ask button was
answers:
  - id: A1
    status: checked             # ai-draft | checked | accepted | contested | superseded
    made_by: "AI: claude-sonnet-5-5"
    prompt: provenance/prompts/qa-draft-Q-17.md
    checked_by: "<name or pseudonym>"
    checked_on: 2026-12-14
    short: "Sometimes. Studies show organised campaigns, including bots, push topics on social media. How much this changes people's own views is less clear."
    full: |
      … each key sentence ends with [C1], [C2] …
    claims:
      - id: C1
        statement: "The use of automated accounts and algorithms to manipulate public opinion is on the rise around the globe."
        ref: claim/computational-propaganda-rising     # promoted graph claim; source lives there
      - id: C2
        statement: "…"
        source: [woolley2018computational]             # or source_url
        quote: "…"                                     # short quote the checker found
        certainty: {likelihood: null, confidence: null, rated_by: null}   # not rated (osos/Q-009)
        counter_claims:
          - {id: X1, statement: "…", source_url: "…", raised_by: "…", raised_on: 2026-12-20, status: addressed, reply: "…"}
history:
  - {date: 2026-12-12, event: asked}
  - {date: 2026-12-13, event: drafted, by: "AI: claude-sonnet-5-5"}
  - {date: 2026-12-14, event: checked, by: "<name>"}
```

### 5.3 Additions to graph.yml, idea_map.py and api.py

| Change | Detail |
|---|---|
| Node kinds (`NODE_KINDS`) | `answer` (level 3, shown inside its question, not as a separate map node by default); `discussion` (id `discussion/<slug>`, level 3) |
| Record status (`RECORD_STATUS`) | add `drafted`, `contested`, `duplicate`, `moved` (`open`, `answered`, `accepted` exist) |
| Answer status | new list: `ai-draft`, `checked`, `accepted`, `contested`, `superseded` |
| Link types (`LINK_TYPES`) | `asks-about` (question → any node); `duplicate-of` (question → question); `became` (question → question, proposal, project, idea, discussion); `discusses` (discussion → question, problem, idea, bug, claim, proposal). Existing `answers` gains a rule: from a decision or answer to a question. Existing `supports`/`contradicts` from claims are reused for answer claims and counter-claims |
| Claim fields | `basis` (`evidence` default, or `opinion` for discussion results); `certainty` block (1.3); `quote`; `checked_by`/`checked_on`; `status` for counter-claims (`open`, `addressed`, `accepted`) |
| Discussion fields | `title`, `platform: polis`, `host` (hosted, self-hosted), `url`, `status` (planned, open, closed, summarised), `opened`, `closes`, `participants`, `export` (path), `summary` |
| FAQ fields | `scope`, `entries: [{question, short, reason: picked/most-asked/most-viewed, picked_by, approved_by, approved_on, order}]` |
| Validation (`idea_map.py --check`) | every answer claim has a source, a `ref`, or `basis: opinion` with a discussion export; `checked` needs `checked_by` and `checked_on`; `ai-draft` needs `made_by` and `prompt`; a question with status `answered` has a `checked` or `accepted` answer; `duplicate`/`moved` have their link; FAQ entries point to questions with a `checked` or `accepted` answer and have `approved_by`; no email-shaped or phone-shaped text in any qa file; the privacy word list passes |
| API (`api.py`) | `graph.json`: questions as nodes with `answer_status` and short answer; new `qa.json` (questions with answers, claims, history) and `faq.json`; `records.json` keeps question records; `reviewed` per answer (true only for `checked`/`accepted`) |
| MCP (`mcp/server.py`, read-only, as DESIGN.md 12) | `search` covers questions and answers; new `get_question(id)` and `faq(scope)`. No write tool until the human write path has run safely (later: `suggest_question`, going to the same inbox) |

### 5.4 Where it appears

| Place | What |
|---|---|
| **Landing page search** | One field labelled "Search or ask a question". Results first; under them "Didn't find it? Ask this as a question" with the text prefilled (US-120, US-121) |
| **Item pages** (template of UX.md 9.3, after M2) | "Common questions" (FAQ, if any), then "Questions about this" (answered first, then open, with counts) and "Ask about this" (US-131, US-141) |
| **Question page** | Question; status line; short answer; Read more; claims with sources, counter-claims and "Challenge this claim"; where it went (duplicate, moved, discussion); history; follow (feed) |
| **Every page footer** | "Report an error or ask a question" (US-35) opens the same Ask form with the page and version attached |
| **Explorer map** | Questions are nodes (as today); the panel shows status, short answer and "Read the answer"; filter "open questions"; contested shown in words; answers and their claims are opened from the question, not drawn as nodes by default |
| **Records place** | Filter by kind question, type and status ("open questions about propaganda") |
| **Site FAQ** | `/en/faq/` from `faq/osos.yml`, linked from the landing page "Take part" and from About |
| **API, MCP, llms.txt** | 5.3 |

## 6. Safety and moderation

A public write path is new for OSOS. **Going live needs the author's explicit approval** (UX.md M4); the first slice runs locally only.

- **Pre-moderation.** Nothing anyone sends is public until a person approves it: questions, challenges, "not yet" replies, AI-proposed FAQ entries. AI pre-triage only suggests (spam score, type, duplicates, personal-data flags); every rejection is a person's decision (about.md: "AI assists, people decide").
- **Private inbox.** Submissions are stored outside the public repository and outside the build. Approved text is copied into `site/qa/` in a commit that goes through publish.sh's privacy gate. Later, with several moderators, the inbox becomes a private Forgejo repository and approval becomes merging a pull request.
- **Spam.** Hidden honeypot field; minimum time on page; per-address rate limit kept in memory only (addresses are never written to disk); length limits (question 300 characters; challenge 1,000); no links in the question field, sources only in the source field and only as URL or DOI; self-hosted proof-of-work if needed, never a third-party captcha (it would leak visitors to a third party and fail P-1).
- **Privacy.** No account, no cookies needed; pseudonym by default ("a reader"); contact optional, kept only in the inbox and deleted 30 days after the question closes; the private follow link is a random token, not tied to identity. Triage removes names of private people, contact details and identifying stories, and rejects questions about private individuals. The privacy gate is never weakened (DESIGN.md 10). The form works over Tor and without JavaScript, because P-6 may be at risk if identified.
- **Content rules.** The code of conduct applies. Fixed rejection reasons: spam, personal data, about a private person, abuse or hate, off-topic, needs urgent help (with a pointer to appropriate help, no advice). Defamatory claims about named people are not published as questions or counter-claims without a source.
- **AI risks.** The drafter treats question text as data, has no write tools beyond its draft file, and reads only OSOS data and cited works (prompt injection in a question must not change its behaviour). The validator rejects unsourced claims and dead links; a person checks quotes (hallucination: `claim/llm-hallucination`). Every draft names its model and saves its prompt (principle 2).
- **Pol.is.** Participants are anonymous; hosted pol.is sees participants' network data, so it is for low-risk pilots only; exports are anonymous IDs [S9]; seed statements and moderation are recorded; participation is self-selected and every result says so.
- **One maintainer.** The form shows the honest queue length and expected wait; when the queue passes a limit (for example 50), the form says so and still accepts questions. A weekly triage slot is better than silent backlog. Withdrawn or rejected items leave no public trace.
- **Licence and consent.** The form says that published questions and challenges are CC BY 4.0 under the name the sender chose, with a checkbox.

## 7. First slice: local prototype

Goal: prove the Q&A record, the human check and the FAQ end to end on the author's machine, plus a Pol.is import on public open data. Nothing is published; no public write path.

**Build:**

1. **Data and checks.** The `qa` project; `site/qa/` files; the additions in 5.3 to tools/idea_map.py (kinds, statuses, links, validation).
2. **Seed content.**
   - Three `qa` questions on the showcase chain (UX.md J4), for example "Do bots really change what people talk about?", "What is propaganda, in simple words?", "Can deliberation change people's minds?", answered from existing graph claims (`computational-propaganda-rising`, `wlf-slogan-spread`, `deliberative-polls-change-views`) and topics: one `checked` by the author, one left as `ai-draft`, one `open`.
   - The "how we chose" pair `osos/Q-001` → `osos/D-001` rendered with the question template, its claims `D-001/C1`–`C5` shown as the answer's claims.
   - One `values` question ("Should people be able to take part in OSOS without any name?") linked to a `planned` discussion.
3. **Seed FAQ for OSOS** (`site/qa/faq/osos.yml`), five entries, each backed by a question and answer drafted **only from existing pages**, status `ai-draft` until the author checks them, `reason: picked`, `picked_by: the author` once approved:

| Question | Short answer (draft) | Sources |
|---|---|---|
| What is OSOS? | A website where research is done in the open: every page, paper, decision and line of code has a public history, and errors can be corrected for everyone to see. | site/index.md (first paragraph); docs/DESIGN.md sections 0 and 1 |
| Has a person checked what I read here? | Usually not yet. While OSOS is being tested, nothing is verified by a person unless the page says so. A checking process is still an open question. | site/decisions.md (introduction); `osos/Q-011`; DESIGN.md principle 4 |
| Who pays for OSOS? | For now the author pays. Costs are meant to be public per project, with the author's time shown as unpaid work. The public finances page does not exist yet. | DESIGN.md section 10; site/about.md; UX.md US-80 (finances page returns 404) |
| How can I take part? | Reading needs no account. Sending questions, ideas and fixes is not open yet; for now ideas reach the author, who records them with credit. | `osos/Q-013` (interim answer); site/contribute.md |
| How is AI used? | AI models draft most pages and code. Each AI-made page names the model and links the exact instructions it was given. People decide; AI drafts are not checked unless the page says so. | site/provenance.md; DESIGN.md principles 2 and 7, section 13; site/about.md |

4. **Ask form, local.** `tools/ask_server.py` (Python standard library) on localhost: the form of US-120 with the static duplicate search of US-121, writing to `data/qa-inbox/`; tracking link (US-132).
5. **Triage tool.** `tools/qa_triage.py`: list, approve (writes the question file), duplicate, reject with reason, type.
6. **AI drafter.** `tools/qa_draft.py`: reads `/api/` data only, writes an `ai-draft` answer with sources and quotes and saves its prompt in provenance; then the validator.
7. **Pages and API.** Question pages, `/en/faq/`, `qa.json`, `faq.json`, Atom feed per question; "Questions about this" in the Explorer panel; MCP `get_question` and `faq`.
8. **Pol.is connector, import only.** `tools/polis_import.py` on the Pol.is open data export `vtaiwan.uberx` (CC BY 4.0, [S9]), producing `discussion/vtaiwan-uberx` linked `relates-to case/vtaiwan`, a plain summary and three `basis: opinion` claims. Embedding and opening a live discussion come in the next slice, after the author chooses hosted or self-hosted.

**Acceptance tests** (automatic unless marked):

| # | Test | Pass |
|---|---|---|
| AT-1 | `tools/idea_map.py --check` on the seeded data | Passes; and fails, with a clear message, on each of: a claim without source, `checked` without `checked_by`, `answered` without a checked answer, an FAQ entry pointing to an `ai-draft` answer, an email address in a question |
| AT-2 | Send a question through the local form with JavaScript off, at 375 px | Inbox gets one file; nothing under `site/` or the build changes; tracking link shows "received" |
| AT-3 | Type "bots change topics" in the form | The seeded bots question is among the first 3 matches; choosing it increments its "asked again" count and sends no text |
| AT-4 | Spam: honeypot filled; 20 sends in a minute; a question with a URL; 1,000 characters | All refused or held, with a plain message; no IP address written anywhere on disk (grep) |
| AT-5 | Approve via `qa_triage.py`, build, run publish.sh in dry run | Question page appears with status "open"; privacy gate passes; a question containing a privacy word is blocked |
| AT-6 | Run `qa_draft.py` on the open question | Draft has `ai-draft`, model, saved prompt; every claim has a source that resolves (HTTP 200 or a known work) and a quote; the page shows "AI draft, not checked by a person"; it is not in `faq.json`; `reviewed` is false in `qa.json` and MCP |
| AT-7 | Mark the draft checked without `checked_by` | Build fails; with it, the question shows "answered", `reviewed: true`, checker named |
| AT-8 | Add a counter-claim to a checked answer | Answer shows "Contested: 1 open objection"; after `status: addressed` with a reply it shows "checked" again; both states are in Git history |
| AT-9 | `/en/faq/` | Five entries; each short answer ≤ 50 words with an average sentence of at most 15 words (D-001 Easy; a new check beside the existing word and sentence checks in tools/ux-lint.py); each links its full answer and lists its sources; each says who picked and approved it (after the author's check) |
| AT-10 | `osos/Q-001` page | Shows D-001 as the answer, with claims C1–C5 and sources; same template as `qa/Q-17` |
| AT-11 | `polis_import.py` on `vtaiwan.uberx` | Summary with participant and statement counts matching the export's summary file; three opinion claims citing the export path; validation passes; claims are labelled "self-selected participants" and carry no certainty |
| AT-12 | MCP `get_question("qa/Q-17")` and `faq("osos")` | One call each; ID, URL, commit, date, status, `reviewed`, short answer, claims with sources |
| AT-13 (people, or simulated and labelled so) | T-QA1: P-1 asks a question on a phone; T-QA2: P-3 names the source of the main claim of an answer; T-QA3: P-5 challenges a claim; T-QA4: P-1 answers "Who pays for OSOS?" from the FAQ | 4 of 5 (or 3 of 3) finish unaided: T-QA1 in 60 s, T-QA2 in 2 min, T-QA3 in 2 min, T-QA4 in 1 min |

**Not in the slice:** a public write path, email, live Pol.is embedding, certainty ratings, community acceptance, item pages for every item (UX.md M2), Farsi.

**Open questions for the author:** (1) approve the `qa` scope and per-question files (5.1); (2) who may check an AI draft besides the author (`osos/Q-011`); (3) hosted pol.is for a low-risk pilot, or self-hosted only; (4) whether to record this design as `osos/I-017` with a decision after the slice.

## Sources

Checked 2026-12-10 unless marked.

- [S1] Discourse Solved, bundled with core; topic author or staff mark solutions: https://meta.discourse.org/t/discourse-solved/30155 . Discourse licence GPL-2.0 from the project repository (not re-read today).
- [S2] Apache Answer, Apache-2.0, Go and React: https://github.com/apache/answer ; features (votes, tags, roles, edit history, plugins, community translations): https://answer.apache.org/docs/ . Accepted answers, review queue, anonymous posting and RTL were not confirmed in these pages.
- [S3] Question2Answer, GPL-3.0, PHP/MySQL, latest release 1.8.8 (25 July 2023): https://github.com/q2a/question2answer , https://github.com/q2a/question2answer/releases . Anonymous-question setting: from memory, not re-read.
- [S4] Stack Exchange content licence CC BY-SA 4.0: https://stackoverflow.com/help/licensing (fetch refused today; not re-read).
- [S5] MediaWiki DiscussionTools, bundled since MediaWiki 1.40; subscriptions need Echo: https://www.mediawiki.org/wiki/Extension:DiscussionTools . IP exposure of logged-out edits: general MediaWiki behaviour, not re-read.
- [S6] StructuredDiscussions (Flow): no feature development since 2015, new deployments suspended, unmaintained: https://www.mediawiki.org/wiki/Extension:StructuredDiscussions
- [S7] Wikidata ranks, references, qualifiers, "statement disputed by", deprecated statements kept with a reason: https://www.wikidata.org/wiki/Help:Ranking
- [S8] Polis, AGPL-3.0, Docker Compose self-hosting, services: https://github.com/compdemocracy/polis ; Small et al. 2021 (`work/small2021polis` in graph.yml).
- [S9] Polis exports (CSV: summary, comments, votes, participant votes; anonymous integer IDs; schema in beta): https://compdemocracy.org/export/ ; open data exports including `vtaiwan.uberx`, CC BY 4.0: https://github.com/compdemocracy/openData
- [S10] IPCC calibrated language: Mastrandrea et al. 2010, Guidance Note for Lead Authors of the IPCC Fifth Assessment Report on Consistent Treatment of Uncertainties, https://www.ipcc.ch/site/assets/uploads/2017/08/AR5_Uncertainty_Guidance_Note.pdf (fetch refused today; the terms are given from the note as commonly quoted and must be re-read before use on the site).

## Built (2026-12-10): static first slice

Read-only parts only: no public sending, no form endpoint, no inbox, no live Pol.is.

- Data: `site/qa/qa/<slug>.yml` (9 AI-draft questions) and `site/qa/faq/osos.yml` (5 entries); a `qa` project in graph.yml. Validation in `tools/idea_map.py` (kinds, link types asks-about, duplicate-of, became, discusses, statuses, short-answer limits, privacy patterns). API: `api/qa.json`, `api/faq.json`; osos/Q-001 is shown as a question answered by osos/D-001.
- Question IDs are slugs in the `qa` scope (qa/how-is-osos-reviewed), not numbers. This is an open author decision (5.1), not settled.
- Everything is `ai-draft` with `checked_by` empty; who may check is open. FAQ entries say "AI draft, awaiting author"; the check allows an unapproved entry only with that label and rejects an approval over an unchecked answer.
- The AI prompt of the seed run is not saved (`prompt: "pending: ..."`).
- Reader: `/en/questions/`, `/en/questions/<slug>/`, `/en/faq/`, `/en/ask/`, "Common questions" on item pages, Pagefind kinds question and faq. `tools/qa_sources.py` checks source URLs and quotes.
- Not built: ask form, triage, drafter, MCP tools, Atom feeds, Pol.is import, Farsi.
