# One data model and one API for the records

By claude-fable-5-2 (AI), system designer, 2026-12-16. **AI draft, not reviewed by a person.** Nothing is built by this file.
It answers the author (2026-12-16): the records are changed by hand; that only works locally; so the data structure needs a design
first, then an API.

Read for this: the data files and checks named in section 1 (shapes and rule counts taken by script today), `say/server.py`,
`tools/open_queue.py`, `editor/server.py`, `tools/api.py`, `mcp/server.py`, `docs/DESIGN-2026-12-16-REVIEWERS.md` (5, 8),
`docs/DESIGN-2026-12-12-CONTRIBUTE.md` (9), D-006, D-013, D-014, D-016, D-023, D-038, D-041, D-042, I-053. Tool pages fetched today
are in section 5. Not done: nothing was run or measured (no timing of Git with many files, no trial of a validator on our data).
Sizes: **S** up to half a day, **M** one to two days, **L** more.

## 0. The answer on one page

- **Git stays the source. A database is only an index** that can be thrown away and rebuilt from any commit (SQLite). No versioned
  database (TerminusDB, Dolt): they would keep a second history that the Git host cannot show.
- **One schema** (`schema/record.schema.json`, JSON Schema 2020-12) for every kind, plus one table of rules that a schema cannot
  say (`schema/rules.yml`: which link may run from which kind to which). Today about 300 rules sit in nine tools.
- **One record core** (a library) that every writer goes through: check, write the file, commit with the person's name and the
  record's id in the commit message. A command-line tool wraps it first, HTTP second. The same checker guards pushes to the Git host.
- **Write first, but private.** The first user is the coordinator AI on this machine. A public query API waits: the generated JSON
  files serve today's 127 records well.
- **First step:** ticket A1 and A2: write the schema from the rules that exist and run it over today's files, moving no data.
- Nothing here opens writing on the live site. D-038 stands; the API enforces it instead of loosening it.

## 1. Inventory: what exists (2026-12-16)

### 1.1 Record kinds and where they are stored

| Kind | Count | Stored in | Written by |
|---|---|---|---|
| question, problem, issue, idea, decision | 127 in the graph (126 in scope `osos`) | text in `site/decisions.md` (2,607 lines); id, kind, status, title again in `site/map/graph.yml` `records:`; plain title, sentence, area, infrastructures, came-from again in `site/map/ideas.yml` (58) | coordinator AI, by hand, in three files per record |
| exploration | 17 | `graph.yml` `explorations:` and `site/explorations.md` | AI by hand, two files |
| project | 25 | `graph.yml` `projects:`; family, lead and groups in `site/map/projects-view.yml`; repository paths in `projects/repos.yml`; reasons for links in `projects/connected.yml`; groups in `projects/topics.yml` | AI by hand, five files; `tools/new_project.py` |
| topic, work, claim, bug, case study | 106, 53, 53, 1, 2 | `graph.yml`; more claims in `site/projects/*/research/*.yml` (26 files) | AI by hand |
| goal, way | 1, 10 | `graph.yml` | AI by hand |
| proposal | 4 | `graph.yml` `proposals:` and `site/proposals/*.yml` with rendered `.md` pages | AI by hand; `open_queue.py approve` |
| principle, area, infrastructure, place | 13, 5, 7, 1 | `site/map/principles.yml`, `areas.yml`, `infrastructures.yml`, `places.yml` | AI by hand |
| feature, story, flow, role, author request | 55, 34, 7, 7, 103 | `site/map/features.yml`, `stories.yml`, `requirements-author.yml` | AI by hand |
| person, persona | 1, 3 | `site/people/*.yml`, `data/profile.yml`, `site/personas.yml` | AI by hand; `tools/chipin.py` |
| discussion (58, with dated steps) | 58 | `site/map/discussions.yml` (3,842 lines) | `tools/discussions.py` from the instructions log |
| reader contribution (comment, idea, edit, challenge and 10 more kinds) | 0 published | waits in a private queue outside Git; on approval `site/map/contributions.yml`. **That file does not exist yet: nothing a reader wrote has ever been published** | `say/server.py`, then `tools/open_queue.py` |
| Q and A question, answer, claim | 9 questions | `site/qa/qa/*.yml`, one file each | AI by hand |
| video, deliverable, problem page | 13, 22 files, 1 | `site/projects/*/videos.yml`, `deliverables.yml`, `site/problems/*.yml` | AI by hand |
| comment and suggestion on a text | private | editor sidecar `threads/*.jsonl` outside public Git | `editor/server.py` (invite session) |
| issue, pull request | on the Git host | Forgejo 15.0.13 | people with an account |

`site/map/views.yml` names 23 kinds for the Explorer and maps each to the lists above; it is the nearest thing to a model today.

### 1.2 Link types

`tools/idea_map.py` allows 21: depends-on, supports, part-of, addresses, answers, supersedes, relates-to, broader, about, cites,
affects, contradicts, case-of, implements, tested, led-to, asks-about, duplicate-of, became, discusses, serves.
`views.yml` words 22, of which 10 are not in that list (meets, for, delivers, steps, by, works-on, in-area, prerequisite, branch,
from-project): `tools/ideas.py` makes them from fields.

Links are stored in six ways: (1) `graph.yml` `links:` rows, 593 of them (about 243, relates-to 217, serves 86, depends-on 20,
addresses 17, others 10; 221 carry `by: ai`, the rest carry nothing); (2) `project_links:` (26); (3) fields on a row
(`broader`, `about`, `cited_by`, `part_of`, `addresses`, `nested_in`, `tested`, `led_to`, `supports`, `contradicts`, `affects`,
`case_of`); (4) `ideas.yml` (`infrastructures`, `came_from`), kept there "because tools/idea_map.py allows part-of and led-to only
for other kinds"; (5) `principles.yml` (`decisions:`, `implementations:`); (6) the "Links" and "Depends on" lines in
`decisions.md`, which the header of `graph.yml` asks to "keep in step" by hand. No link has a date or an id.

### 1.3 The rules, counted

Counted as error messages in the code: **about 300 rules in nine files.**

| File | Rules | Examples |
|---|---|---|
| `tools/idea_map.py` | 180 | id and kind agree; scope is a project; status in one list of ten words for all four kinds; `decisions.md` and `graph.yml` say the same; no dangling link; no link to itself; `about` must point to a topic; a topic is not about a topic; `addresses` runs from a solution to a problem; at most two broader topics, no cycle; a work needs a DOI or URL; an AI draft answer may not rate certainty; no e-mail or phone number in a Q and A file |
| `tools/check_views_data.py` | 66 | status words per file (each file brings its own list); every infrastructure has a feature and a story; "partial" needs a note; files named in `where` exist |
| `tools/ideas.py` | 23 | an idea needs an area and a sentence of at most 140 characters; an idea needs a `serves` link; every decision is listed under exactly one principle; a lead is a record |
| `tools/problems.py` | 19 | stages, owner, outcomes of a problem page |
| `tools/deliverables.py`, `discussions.py`, `proposals.py`, `people.py`, `video_pages.py` | 7, 3, 2, 1, 1 | a step that is not public carries no words; cost in the graph equals the proposal's record |

Besides these: `say/server.py` has its own lists (14 kinds, 7 answer states, 6 report codes, lengths), `tools/api.py` has the privacy
filter (no address, path, e-mail, foreign URL or private word), and the editor checks none of the above. Status words are defined
in at least seven places (`idea_map.py` five lists, `ideas.yml` `states`, `views.yml` `stages` with 30 words mapped to 13 stages,
`features.yml`, `stories.yml`, `requirements-author.yml`, the free text in a `decisions.md` heading such as "accepted for the next
build; not yet implemented"). Nothing checks who wrote a change.

## 2. The data model

### 2.1 Ids that scale

An id is `<scope>/<local>`: `osos/I-048`, `topic/open-science`, `work/merton1973`, `person/maintainer`. This is what the files
already do (D-016), and `idea_map.py` already reserves the shared scopes (`topic`, `work`, `claim`, ...) so no project can take them.
A project is `project/<slug>`; the bare slug stays accepted while old files are read.

- There is no global number (D-014). The number in `I-048` is a counter of one scope, given by the one writer of that scope's
  repository when the record is accepted. A million ideas in thousands of scopes means small numbers everywhere.
- The schema does not require a number. A record made offline or in a fork may carry any unique local name (`I-k7m3q9xa`); the
  duplicate check catches a clash at merge. A scope with many writers at once can switch to random names with no change of schema.
- A fork is a new scope, so its ids differ; a record taken from elsewhere says so with a `became` or `duplicate-of` link.
- Ids never change and are never reused. A record that changes kind is a new record linked with `became`.

### 2.2 One file per record

`site/notes/<scope>/<local>.md`: fields at the top, the text below, as the reviewer design proposes, with the scope added to the
path. When a project has its own writers the folder moves to that project's repository (D-006), which is also what keeps any one
repository far from a million files. The path is made by one function in the core; no tool builds it itself.

Not everything becomes a file now. Features, stories, flows and author requests (199 rows of the platform's own bookkeeping) stay
as tables; the same loader reads them into the same shape, so they obey the same schema without being moved.

### 2.3 The schema

It will live at `schema/record.schema.json`, be served at `/api/schema/record.schema.json`, and be the only place a field or a
status word is defined. `schema/rules.yml` holds what needs more than one record: the link table (type, kinds it may start from,
kinds it may end at), required links per kind (an idea serves a way or goal; a decision is under one principle), and uniqueness.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://ososcience.duckdns.org/api/schema/record.schema.json",
  "title": "OSOS record",
  "type": "object",
  "required": ["id", "kind", "scope", "title", "date", "lang", "provenance"],
  "additionalProperties": false,
  "properties": {
    "id": {"$ref": "#/$defs/id"},
    "kind": {"enum": ["question", "problem", "issue", "idea", "decision", "exploration", "project", "proposal", "topic", "work",
      "claim", "bug", "case-study", "goal", "way", "principle", "area", "infrastructure", "place", "feature", "story", "flow",
      "request", "person", "persona", "deliverable", "video", "discussion", "comment"]},
    "scope": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]{0,62}$"},
    "title": {"type": "string", "minLength": 1, "maxLength": 200},
    "sentence": {"type": "string", "maxLength": 140},
    "text": {"type": "string", "description": "Markdown; in the file it is the body, not a field"},
    "status": {"type": "string"},
    "status_note": {"type": "string", "maxLength": 200},
    "audience": {"enum": ["general", "feature", "technical"]},
    "area": {"enum": ["education", "science", "platform", "digital-democracy", "computational-propaganda"]},
    "tags": {"type": "array", "items": {"type": "string", "pattern": "^[a-z0-9-]{1,40}$"}, "uniqueItems": true},
    "visibility": {"enum": ["public", "unlisted"], "default": "public"},
    "date": {"$ref": "#/$defs/day", "description": "when it was first recorded here"},
    "lang": {"type": "string", "pattern": "^[a-z]{2,3}$", "description": "language the text was written in"},
    "translations": {"type": "object", "propertyNames": {"pattern": "^[a-z]{2,3}$"}, "additionalProperties": {
      "type": "object", "required": ["state"], "additionalProperties": false, "properties": {
        "state": {"enum": ["machine", "checked", "stale"]}, "by": {"type": "string"}, "on": {"$ref": "#/$defs/day"},
        "of": {"type": "string", "description": "hash of the source text this translation was made from"}}}},
    "people": {"type": "array", "items": {"type": "object", "required": ["who", "role"], "additionalProperties": false,
      "properties": {"who": {"$ref": "#/$defs/id"}, "on": {"$ref": "#/$defs/day"}, "note": {"type": "string"},
        "role": {"enum": ["first-proposed", "first-recorded", "keeps", "contributed", "checked"]}}}},
    "provenance": {"type": "object", "required": ["by"], "additionalProperties": false, "properties": {
      "by": {"enum": ["person", "ai"]}, "model": {"type": "string"}, "prompt": {"type": "string"},
      "checked_by": {"$ref": "#/$defs/id"}, "checked_on": {"$ref": "#/$defs/day"}},
      "if": {"properties": {"by": {"const": "ai"}}}, "then": {"required": ["model"]}},
    "links": {"type": "array", "items": {"$ref": "#/$defs/link"}},
    "history": {"type": "array", "items": {"type": "object", "required": ["on", "event"], "additionalProperties": false,
      "properties": {"on": {"$ref": "#/$defs/day"}, "event": {"type": "string"}, "status": {"type": "string"}}}},
    "extra": {"type": "object", "description": "fields only one kind has (doi, year, measure, cost ...); each kind's list is in rules.yml"}
  },
  "allOf": [
    {"if": {"properties": {"kind": {"const": "question"}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["open", "drafted", "answered", "contested", "duplicate", "moved", "retired", "superseded"]}}}},
    {"if": {"properties": {"kind": {"enum": ["problem", "issue"]}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["open", "resolved", "retired", "superseded"]}}}},
    {"if": {"properties": {"kind": {"const": "idea"}}}, "then": {"required": ["status", "sentence"], "properties": {"status": {"enum": ["proposed", "accepted", "planned", "resolved", "retired", "superseded"]}}}},
    {"if": {"properties": {"kind": {"const": "decision"}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["proposed", "accepted", "planned", "retired", "superseded"]}}}},
    {"if": {"properties": {"kind": {"enum": ["project", "proposal"]}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["idea", "proposal", "active", "paused", "done"]}}}},
    {"if": {"properties": {"kind": {"const": "way"}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["untested", "testing", "supported", "not-supported"]}}}},
    {"if": {"properties": {"kind": {"const": "exploration"}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["in-progress", "kept", "changed", "dropped"]}}}},
    {"if": {"properties": {"kind": {"enum": ["feature", "story"]}}}, "then": {"required": ["status"], "properties": {"status": {"enum": ["built", "partial", "planned"]}}}}
  ],
  "$defs": {
    "id": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]{0,62}/[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"},
    "day": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}(T\\d{2}:\\d{2}:\\d{2})?$"},
    "link": {"type": "object", "required": ["type", "to"], "additionalProperties": false, "properties": {
      "type": {"enum": ["depends-on", "supports", "part-of", "addresses", "answers", "supersedes", "relates-to", "broader", "about",
        "cites", "affects", "contradicts", "case-of", "implements", "tested", "led-to", "asks-about", "duplicate-of", "became",
        "discusses", "serves"]},
      "to": {"$ref": "#/$defs/id"}, "on": {"$ref": "#/$defs/day"}, "note": {"type": "string", "maxLength": 300},
      "by": {"enum": ["person", "ai"]}, "checked_by": {"$ref": "#/$defs/id"}}}
  }
}
```

Notes on the fields:

- **People, not owners (I-053).** There is no `author` or `owner` field. `people` links persons with a role: first to propose, so
  far as is known; first to record it here; keeps it (answers for it now); contributed; checked. "First" can be shared or corrected.
- **Provenance is set by the server**, from who is signed in, not by the client. An AI worker cannot write `by: person` or fill
  `checked_by`. A record becomes checked only through the review call of a person (section 3).
- **Status.** One word from the kind's list, plus a free `status_note` for what today sits in the heading. The per-kind lists
  above are tighter than today's single list of ten words; today's data fits them (counted: idea proposed 48 and resolved 8,
  question open 20 and answered 1, decision accepted 15, proposed 14 and planned 13, problem and issue open 4 and resolved 4).
- **Links are records of their own.** A link is identified by its three parts (from, type, to), so it needs no number. It has its
  own date, maker and check. It is stored in the file of the record it starts from, so adding a link is one small commit to one
  file; "linked here" comes from the index. `[[osos/I-003]]` inside the text is read as a `relates-to` link and is not stored twice.
  The ten link words that only `views.yml` knows are derived views of fields and stay derived.
- **Categories.** The five areas stay data (`areas.yml`). A record's area is derived from its `about` topics as now; `area` in the
  file is only the override that `ideas.yml` holds today.
- **Languages.** `lang` is the language written in. Each translation has a state and the hash of the source text it was made from;
  when the source changes, the server sets `stale`. The Farsi text stays in the `.po` files until the pages move (section 4, F2);
  after that it is `I-048.fa.md` beside the source.
- **Version history is Git's.** `updated` is not a field: it is the last commit that touched the file. `history` holds only what
  Git cannot know: events before the record was in Git, and the dated status changes with their reason, as `decisions.md` lists them.
- **Comments** are records of kind `comment` with a `discusses` link, same schema. They are stored together per target
  (`I-048.talk.yml`), not one file each, because they will be the most numerous kind.

### 2.4 Git is the record; the database is an index

Every accepted change is one commit: author = the person's public name or pen name with a no-reply address, committer = "OSOS
records", message = one plain sentence, and trailers `Record: osos/I-048`, `Change: create | edit | status | link | unlink |
translate | check`, `Made-by: person | ai <model>`, and `Suggested-by:` or `Checked-by:` where they apply. The history page of a
record is `git log` of its file; the Git host shows the same thing with no work from us.

**Recommendation: Git is the source; SQLite is an index built from it.** The index holds records, links (both directions), people
and full text, and names the commit it was built from. Deleting it loses nothing.

Why: D-006 and the author's first complaint ("revisions are not transparent") are answered by Git and by nothing else we run;
the build tools, the editor, the Git host, forks and the backup already work on files; a person with Git skills, or with Obsidian,
can still contribute without us; and a wrong index can be rebuilt, while a wrong source cannot.

The cost, plainly: a write is slow (a commit and a push, one at a time per repository; fine for hundreds a day, not for thousands
a minute); Git is poor with very many small files in one repository, so scale depends on D-006 (records live in their project's
repository) and on folders split by prefix beyond a few thousand records per scope (not measured); there is no transaction across
two repositories, so a link lives on one side only; searching and "linked here" need the index, and the index can lag by seconds.
If the source were a database instead, writes and queries would be easy and all of the above would vanish, but history would live
where neither the Git host nor a fork can see it, and every existing tool would need rewriting before anything shipped.

## 3. The API

### 3.1 Shape: one core, three doors

The **record core** is a library: load, validate (schema, then `rules.yml`, then the privacy filter of `tools/api.py`), write the
file, commit, update the index. Doors onto it: (1) a command line for the coordinator AI and the author; (2) HTTP, mounted beside
the editor and using its invite sessions; (3) the Git host: `main` is protected, pushes come as pull requests, and the same
validator runs on them. `say/server.py` stays the public door for readers without an account (pen names, queue, limits) and calls
the core when the reviewer approves. Three small services stay three; they stop having three sets of rules.

### 3.2 Resources and operations

| Operation | Call | Notes |
|---|---|---|
| Read | `GET /api/records/{scope}/{local}`; `?lang=fa`; `?at=<commit>` | returns the record, its links out and in, its `version` (the commit of its file) |
| List | `GET /api/records?kind=&scope=&status=&area=&about=&person=&after=` | pages by cursor, never by page number |
| Search | `GET /api/search?q=` | titles, sentences, text, tags; both languages |
| History | `GET /api/records/{id}/history` | commits with name, date, change, link to the Git host |
| Create | `POST /api/records` | the server gives the id; a reader's create is a proposal (below) |
| Change | `PATCH /api/records/{id}` with `base: <version>` | if the record changed since `base`: 409 and both texts, as `open_queue.py merge` does today |
| Status | `POST /api/records/{id}/status` | adds the `history` line; a reason is required |
| Link, unlink | `PUT` and `DELETE /api/links/{from}/{type}/{to}` | checked against the link table |
| Comment | `POST /api/records/{id}/comments` | |
| Propose | any of create, change, link, comment by someone who may not publish | goes to the private queue, not to Git; `GET /api/proposals?mine=` shows the sender its state (exists as `/say?mine=`) |
| Review | `POST /api/proposals/{id}/accept | return | decline` | accept makes the commit, with `Suggested-by:`; decline needs a reason code; the words of a declined proposal are deleted |
| Check | `POST /api/records/{id}/check` | a person states she has checked an AI draft; sets `checked_by` |
| Schema | `GET /api/schema/record.schema.json`, `/api/schema/rules.yml` | forms and other tools read the rules from here |

There is no delete. A record is retired by status and leaves the current views, as now.

### 3.3 Who may do what

| | Read public | Propose, comment (reviewed before public) | Publish in a project | Accept, decline | Decide (status of a decision), check AI drafts | Schema and rules |
|---|---|---|---|---|---|---|
| Anonymous reader | yes | only when D-038's switch for that kind is on; pen name | no | no | no | no |
| Invited reviewer | yes, and the drafts she is invited to | yes | no | no | may check, shown as hers | no |
| Co-author of a project | yes | yes | yes, in that scope | proposals on that scope | may check; decides nothing platform-wide | no |
| Author (steward) | yes | yes | yes | yes | yes | yes, by commit |
| AI worker | yes | yes | yes, always `Made-by: ai`, never checked | only when the author told it to, recorded in the commit | no: cannot set a decision to accepted, cannot check | proposes |

The coordinator AI gets a token like anyone else and loses nothing it needs, but three habits become rules: it cannot mark its own
work as reviewed, it cannot record a decision as accepted without the author's words quoted in `history`, and a commit that
touches `site/notes/` without a `Record:` trailer fails the build check. That last check is how hand editing is noticed.

### 3.4 Limits and privacy

- **Limits** (kept from the services that have them, in memory only): readers 5 writes a minute per address, 30 a day per pen
  name, 120 an hour in all, queue of 500, then slow mode; signed-in people 60 writes a minute; reads 60 a minute per address.
  New: an AI worker may create 30 records an hour, and none in a scope while more than a set number of its records there are
  unchecked (proposed: 50). See X3.
- **No addresses**: none written, none logged, by the API or the proxy in front of it; the address is used for the limit in
  memory only, as `say/server.py` does. No access log.
- **Pen names**: the public name comes from the reader's key; the key's hash stays in the private queue and never enters Git. The
  commit carries the pen name and a no-reply address.
- **Time**: a commit records the second. For a pen name the commit is made at approval, and its author date is set to the day
  only, so the hour of writing never becomes public (the queue already keeps day-only dates).
- **The privacy filter runs on every write**: no e-mail, phone number, local path or private word can be committed by any door.
- Private things stay out of this store: the queue, editor threads on drafts, invite files. The API shows a person her own only.

### 3.5 Read first or write first?

Write first, in private. Reading already works: `tools/api.py` and `tools/ideas.py` generate the JSON the Explorer and the MCP
server read, and at 127 records a whole-graph file is the fastest thing there is. What fails today is writing: three files per
record kept in step by hand, by an AI, with no trace of which rule applied. So the order is schema, then the core with a command
line for the one writer who writes most, then the queue's approvals through the core, then HTTP for invited people. The query API
over the index comes when a generated file passes about 2 MB or 5,000 records, or when the first outside tool asks.

## 4. Migration: each step ships alone, every page and check keeps working

Rule for every step: the old files stay, either as the source or as generated copies, until the last tool that reads them is
moved; a generated copy must equal the file it replaces (byte for byte for `decisions.md`; equal after parsing for YAML, whose
comments and layout are hand-made). Old checks keep running beside the new one until both agree on a full build.

| # | Ticket | Size | After it |
|---|---|---|---|
| A1 | Write `schema/record.schema.json` and `schema/rules.yml` from the constants in `idea_map.py`, `ideas.py`, `check_views_data.py`, `say/server.py`; list every existing rule with where it went (schema, rules, or dropped with a reason) | M | The rules are in one readable place; nothing uses them yet |
| A2 | One loader that reads today's files into the common shape, and `records check` that validates it; runs in the build beside the old checks | M | Every disagreement between the files is listed; no data moved |
| A3 | The old tools read status words and the link table from `rules.yml` instead of their own constants | S | One list of words |
| B1 | Split `decisions.md` into `site/notes/osos/*.md`; generate `decisions.md`; build fails unless it equals the old file (reviewer design, section 5) | M | Notes are the source of the text |
| B2 | Generate `graph.yml` `records:` and record links, and `ideas.yml`, from the notes; parsed-equal check | M | One file per record instead of three |
| B3 | `principles.yml` `decisions:`, proposals and explorations the same way | S each | |
| C1 | The record core and its command line: create, change, status, link, unlink, check; commit with trailers; the `Record:` trailer check | M | The coordinator AI stops editing YAML; its rule is written into its instructions |
| C2 | `open_queue.py approve`, `merge`, `answer` call the core | S | Reader contributions obey the same rules |
| D1 | SQLite index built from Git, with a test that it gives the same graph as `graph-views.json` | M | Search and "linked here" without loading everything |
| E1 | HTTP door beside the editor, invite sessions: read drafts, comment, propose, and for co-authors publish | M | Reviewer tickets R12 and R13 build on this instead of on their own writer |
| E2 | Validator on pull requests at the Git host; protect `main` | S | The Git door obeys the rules |
| F1 | Read and search endpoints from the index; Explorer and MCP move when the files get large | M | |
| F2 | Translations per record with the stale flag; Farsi leaves the `.po` file for records | L | |
| F3 | Records move to their project's repository; folders by prefix; random local names where needed | L | |

**First:** A1 and A2. They move nothing, cannot break a page, and show how far today's files already disagree, which decides how
hard B is. Then B1, C1. **Can wait:** D1 until a page is slow or a search is asked for; F1 to F3; any database server; accounts;
moving features, stories and requests into files; anything public (D-038).
A1 to C2 are about eight to twelve working days. E1 should not start before B1, or the reviewer notes would be built on the old files.

## 5. Existing tools (pages fetched 2026-12-16)

| Tool | What its own pages say | Use |
|---|---|---|
| Forgejo API (we run 15.0.13; the public API file read was 17.0.0) | `POST /repos/{owner}/{repo}/contents`: "Modify multiple files in a repository"; create, update and delete one file; "Create a pull request", merge, reviews; issues. Tokens with scopes (`write:repository`, `write:issue`); "The API allows admin users to sudo API requests as another user" | **Use, for the Git door and later for writing from another machine.** On this machine the core commits with plain Git, which is simpler and works when the host is down. Not a replacement for the core: it validates nothing of ours and needs an account |
| JSON Schema, draft 2020-12 | "The current version is 2020-12" | **Use** as the schema language |
| `jsonschema` for Python, 4.26.0 | full support for drafts 3 to 2020-12; `iter_errors` reports all errors lazily; format checks are off unless asked for | **Use.** One new dependency beside PyYAML. Dates are checked by pattern for that reason |
| SQLite FTS5 | "an SQLite virtual table module that provides full-text search"; the default tokenizer handles Unicode; "The trigram tokenizer extends FTS5 to support substring matching in general" | **Use** for the index; ships with Python. Farsi search quality is not tested |
| Datasette 0.65.7 | "An open source multi-tool for exploring and publishing data", with a JSON API and full-text search; Apache 2.0 | **Maybe**, for F1: a read API over the index without writing one. Try before building |
| Decap CMS | "an open source content management system for your Git workflow"; a React app over the Git host's API; drafts become a branch and a pull request, merged on publish; this workflow needs its `forgejo` backend; MIT | **No.** It is an editing screen, not an API; every writer needs a Git host account; our kinds, links and queue are not in it. Its draft-as-pull-request pattern is what CONTRIBUTE 9.2 step 1 already plans |
| TerminusDB 12.0.7 | "a Knowledge Graph Database with Version Control"; JSON documents with optional schema; branch, merge, diff, time travel; Apache 2.0; run with Docker | **No.** The closest fit on paper, and the reason to say no clearly: its history is its own, not Git's, so the Git host, forks and the editor would not see it; one more server on a home machine |
| Dolt | "a SQL database you can fork, clone, branch, merge, push and pull just like a Git repository"; "Git versions files, Dolt versions tables"; `dolt_blame` shows "what revision and author last modified each row"; Apache 2.0 | **No**, same reason; and our records are documents with text, not rows |

Not read today: Gitea's or GitLab's APIs, Tina, Git-based wikis (Gollum), ActivityPub for links between sites.

## 6. Where I disagree

| # | With | What | My view |
|---|---|---|---|
| X1 | The author | "An API", heard as a web service | The thing that is missing is one place for the rules and one way to write. That is a library with a command line first; HTTP is its second door. Building the web service first would give a public surface before there is anything safe to put behind it |
| X2 | The author | "Nobody can insert into the graph by hand" | Readers cannot, and should not. But a person who knows Git must still be able to change a file and open a pull request; that is the openness D-006 promised. So the API must not be the only door. One validator, several doors |
| X3 | The author and the coordinator | The API makes writing cheap for the AI too | Today 62 of 127 records are proposed, and the page that holds them is marked as not reviewed by a person; a faster way to add records makes that worse. Hence the cap on unchecked AI records per scope. Fifty is a guess; the principle is that the AI's speed is limited by the person's reading |
| X4 | The author | Design for a million ideas | Only two things need deciding for that now: ids without a global number, and records in their project's repository. Both are in. Everything else (splitting folders, many servers, links between sites) should wait for a second writer; with 127 records and no published reader contribution, more would be guessing |
| X5 | The reviewer design, 5 | `site/notes/I-048.md`, flat | The scope belongs in the path (`site/notes/osos/I-048.md`), or the second project's `I-001` collides |
| X6 | The reviewer design, 5 | `by: maintainer` | Against I-053. Use `people` with roles; "by" reads as ownership |
| X7 | The reviewer design, 5 | Links as one field per type holding `"[[software]]"`; `aliases` repeating the title; `category` stored; `state` | Links as a list with maker and date (221 links are AI guesses today and the file must keep saying so). `aliases` and wiki-style link fields belong in an export made for Obsidian, not in the source: Obsidian is the optional way in, and its limits (no nested fields) should not shape the record. Area stays derived, with an override. The word is `status`, as in `graph.yml` |
| X8 | The reviewer design, 5 | "All 126 records move ... one store" | Agreed for the four record kinds. Not for features, stories and requests: read them through the same loader and leave them as tables |
| X9 | CONTRIBUTE 9 | `contributions.yml` as the one public store of what readers wrote | It is named in four tools and does not exist. Do not create it: an approved comment or idea should become a record like any other (C2), so there is no second store to migrate later |
| X10 | Myself | The per-kind status lists | They are stricter than the code today and drafted from counts, not from use. A1 must show the author the lists before they bind |

## 7. What I did not do

No code, no schema file, no trial run. The rule counts are counts of error messages, so a rule with two messages counts twice
and a rule enforced without a message is missed. The per-kind `extra` fields are not listed. Costs of Git at scale are from
general knowledge, not measured here. The Farsi search and the day-only commit date need a test before anyone relies on them.

## 8. Built: the records API, read side (2026-12-16, AI draft, not reviewed by a person)

`tools/osos_records/api.py`, tests in `tests/test_records_api.py`. Read: `GET /api/v1/health`, `/kinds`, `/records?kind=&scope=&subject=&q=&limit=&offset=`,
`/records/<scope>/<id>` (record plus links out and in). The index is SQLite in memory, built from the files of Git `HEAD` (`git archive`, so
uncommitted drafts never show) and rebuilt when HEAD moves. Privacy: a project with `blind: true` in `site/map/graph.yml` (or in the editor's
`blind_roots` and not revealed) shows no person's name: people attached only to blind projects are withheld, others lose the blind projects, names are scrubbed
from texts, link authors are dropped; notes pass `tools/api.py` `is_public`. No CORS header, no access log, one global token bucket of 600 requests a minute (no address kept, even in memory).
Write, design only: `POST /api/v1/records` and `/records/<scope>/<id>/set|link|status` call `core.new/set/link/status` and return the diff and commit
message with `written: false`; they need `Authorization: Bearer <invite token>` of an author (read-only check of `editor/users.local.json`), and `dry_run: false`
is refused (403). Always made as an AI. Real writing stays off until the author decides.

Deploy, not applied: `deploy/osos-records-api.service` (systemd user unit, port 8150, not installed or enabled) and `deploy/records-api.caddy` (the
`/api/v1/` route to paste into `deploy/site.Caddyfile`). To start: install the unit, add the snippet, reload Caddy.

