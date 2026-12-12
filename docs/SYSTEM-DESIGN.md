# OSOS system design

By claude-fable-5-2 (AI), design owner, 2026-12-12. Not reviewed by a person. Companion: `docs/UX-DESIGN.md` (what people see) and
`docs/BUILD-SPEC-2026-12-12.md` (tickets). Where this file and `docs/DESIGN.md` differ, this file is newer. Checked against the
repository and the preview on 2026-12-12; "today" means that day.

## 1. One sentence

OSOS is one graph of typed records kept in Git, read through one static site and one small app, and written through one
moderated door.

## 2. Layers

| Layer | What it is | Today |
|---|---|---|
| 5 Surfaces | Pages (MyST: basics, wiki, papers, project pages), the Explorer app (people, ideas, the platform's own design, the knowledge tree), the editor, the Git host | Three navigation bars; two profiles for one person; two graph files |
| 4 Read models | JSON written at build time under `/api/` | `graph-views.json` (491 records, 1,757 links), `graph.json` (old map, 336 items), `people.json`, `vision.json`, `tree.json` |
| 3 Record graph | YAML and Markdown in Git: `site/map/*.yml`, `site/people/*.yml`, `site/decisions.md`, `site/projects/*/` | One graph in fact, read by two tools |
| 2 Write door | `say/server.py`: a private queue outside Git, then a person approves, then a commit | Open on the preview, closed on the live site |
| 1 Ground | Git (Forgejo 15), Docker, Caddy, the build (`build-sites.sh`), the privacy gate (`publish.sh`), backups | Backup daily, restore tested, not off the machine, not encrypted |

Rule: a layer reads only the layer below it. A surface never reads YAML; a tool never writes HTML that another tool parses.

## 3. Services

| Service | Where | Job | State |
|---|---|---|---|
| Static site | Caddy, live; `127.0.0.1:8094` preview | Serves the build | Keep |
| Git host (Forgejo) | `/git`, `127.0.0.1:3001` | Every file and its history; later, accounts | Keep |
| Say service | `127.0.0.1:8140` live (closed), `:8141` preview | Takes comments, ideas, features, topics, offers; holds them for review | Keep; add kind `proposal` |
| Editor | `127.0.0.1:8130`, invite only | Shared writing of papers | Keep, outside this pass |
| MCP and API | `/api/*.json`, `mcp/server.py` | Programs read the same records | Keep |
| Dev dashboard | `127.0.0.1:8090` | The author approves what waits in the queue | Keep, private |

No new service is needed for anything in `docs/UX-DESIGN.md`.

## 4. The one record graph

A **record** is `{id, kind, title, sentence, stage, by, made_by, date, file}`. A **link** is `[from, type, to]`. Kinds, link
words, stages and views are data in `site/map/views.yml`; no id or kind is named in code (`docs/DESIGN.md` section 2a).

What changes in the model:

| Change | Why |
|---|---|
| New kind `principle` (9 records, `site/map/principles.yml`, from `docs/DESIGN.md` sections 2 and 2a) | The rung between the vision and the decisions does not exist as data |
| New kind `request`, label "Asked for" (the 103 rows of `site/map/requirements-author.yml`, each `by` the author, linked to the features and records it names) | The author's asks about the platform are his ideas about its design; today they are kept out of the graph on purpose |
| New area `funding`; ideas carry `infrastructures`, `serves`, `came_from` | 0 of 50 ideas reach the goal, an infrastructure or a need; 47 of 52 idea-to-idea links say only "Related" |
| Decisions carry `principle` | 0 of 27 decisions link upward |
| Needs link to features by the current ids | `site/map/vision.yml` names features as F8; the tool makes 0 links from 39 needs |
| A proposal carries `state`, `answers`, `last_call_until`, `rejected_ideas`; a decision carries `outcome`, `reasons` | The path from idea to decision has no data |
| Every record carries `made_by` (a person's public name, or `AI: <model>`) apart from `by` (whose idea it is) | An idea said by the author and written down by an AI is both |

Two groupings only, everywhere: **areas** (8) sort a person's ideas on any subject; **infrastructures** (7) sort what belongs
to the platform. Feature groups, themes, schools and ways stay as fields and as links; they are not ways in.

Ids are never reused. A person's public id is the pseudonym slug. A reader's contribution gets its id from the queue.

## 5. Read path

```
Git (YAML, Markdown) --tools/ideas.py--> api/graph-views.json --> Explorer (one fetch, cached) --> screen
                     --MyST, po4a------> /en/..., /fa/... pages  --> one header on every page (tools/inject_topbar.py)
```

- One graph file. `api/graph.json`, `tools/idea_map.py` and the Map tab retire once the Explorer covers them (ticket T12).
- `api/people.json` folds into the person record (projects, commits, hours, costs), so there is one profile.
- Size today 339 KB. Rule: when the file passes 1 MB, split it by kind (`graph-views.<kind>.json`) behind the same loader. Not before.
- Every record on a screen links to its file in Git and to its history. That is the audit trail; no second one is built.

## 6. Write path

```
reader --POST /say {project: open, part, kind, title, text, link, pen}--> private queue (outside Git, chmod 600)
       --a person approves (dashboard or tools/open_queue.py)--> site/map/contributions.yml --commit--> build --> graph
```

- One door for every kind: comment, idea, feature, topic, offer, and new: proposal. No second form service.
- The sender sees their own item at once ("Waiting for review") from `GET /say?mine=PEN`; everyone else sees it after approval.
- Nothing a reader writes reaches a public page before a person has read it. This stays until governance is written.
- The author's own writing goes through Git as now (by hand or through an AI told to); the author is not sent through the queue.
- Decisions are written by the person who decides, as a record with reasons. An AI may draft one; it is marked and counts as
  proposed until a person confirms it.
- Limits stay: 2,000 characters, five messages a minute, queue of 500, a hidden field for robots.

## 7. Identity

| Level | Who | How | Can |
|---|---|---|---|
| 0 | Reader | Nothing | Read everything |
| 1 | Pen name | A random token kept in the browser; the public name is derived from it ("Quiet Heron 4821") | Comment, add an idea or feature, write a proposal; has a page |
| 2 | Invited | A personal link (`tools/chipin.py`) | Reply on records, use the editor |
| 3 | Account | Forgejo account, one name across site, editor and Git | Own a project, approve, decide. Planned, not in this pass |

- A pen name has no login secret and cannot be recovered on another device. The page says so in one line and offers "Copy my key".
- Level 1 moves to level 3 by pasting the key once after sign-up; the contributions keep their name.
- Real names are never stored. `site/people/<id>.yml` holds the public name and what the person chose to show.
- One person, one profile: the Explorer profile. `/en/people/<id>/` redirects to it.

## 8. Languages

- Pages: gettext and po4a, as now (`locales/fa`). Unchanged.
- Explorer interface: its words move out of the code into `explorer/src/strings/en.json`; `fa.json` is an AI translation, marked
  as not checked by a native speaker. The app sets `dir="rtl"` and mirrors the layout; link lines and the ladder do not depend on left or right.
- Record words: `tools/ideas.py` writes `api/graph-views.fa.json` from a catalogue `locales/fa/LC_MESSAGES/map.po` (title and
  sentence per record). A record with no translation shows the English with a small "English" mark; it is never hidden.
- What a reader writes stays in the language it was written in and carries that language.

## 9. AI provenance

- Every record says who thought of it (`by`) and who wrote it down (`made_by`). The card shows "AI draft" until a person has checked it
  (`reviewed_by_person`).
- An AI never appears as a person: no profile, no seat, no pen name, and it is not counted as a contributor (`not_people` in `site/map/vision.yml`).
- A contribution approved from the queue is by its pen name; the approving person is recorded in the commit, not on the card.
- The "How this came about" strip stays the place for the words behind a record; what is not public is shown as locked, not left out.
- Research topics keep `verdict` and `read` per source; a design decision links to the topic it rests on.

## 10. Backups and safety

- Today: `deploy/backup.sh` daily by timer; 27 repositories; the newest backup unpacked and checked with `git fsck`; on the same
  machine and not encrypted.
- Before writing opens on the live site, three things must be true: (1) the backup leaves the machine, encrypted, and includes the
  private queue and the invites; (2) `docs/THREAT-MODEL.md` is signed by the author; (3) `site/code-of-conduct.md` is linked from
  the form. These are the author's and operations' steps; no screen in this pass removes the need for them.
- The queue is private data: outside Git, inside the backup, emptied on approval or refusal.
- The privacy gate stays on every publish. New public files in this pass (`principles.yml`, requests in the graph) hold our wording
  only, never the author's quotes.

## 11. Keep, merge, retire

| | What | Note |
|---|---|---|
| Keep | Git and Forgejo; MyST pages for long text; the Explorer app; the say service; gettext; the build and the gate; the record card with its discussion strip | The card and the strip work at 375 and 1366 and are the base of every screen |
| Keep | The knowledge tree view and the project finder (`/en/projects/`) | Reached from the same header |
| Merge | `/en/people/<id>/` into the Explorer profile | Two pages, two names ("OSOS maintainer", "Jolly Ocelot"), two counts (21 ideas, 50) |
| Merge | Site header, MyST navigation and Explorer tabs into one header | Three bars with different words today |
| Merge | `api/graph.json` and `api/people.json` into `api/graph-views.json` | One read model |
| Merge | `site/map/requirements-author.yml` into the graph as requests | Data only; the file stays where it is |
| Merge | `/en/contribute/` and `docs/proposal-template.md` into the Add flow | The page keeps the credit rules and points to Add |
| Retire | The Map tab as a way in, the "All views" chooser with its twelve-item filter, the dashed "Everything raised" card | Each is a detour between a person and their ideas |
| Retire | `/en/decisions/` as a place to browse (9,868 px at 375) | Record pages stay; browsing moves to the platform map |
| Not now | Votes, thresholds, payments, accounts, notifications, a forum | Each needs real people first; see `docs/UX-DESIGN.md` section 9 |

## 12. Risks

- **One writer.** Every record is by one person. The design is tested only when a second person adds something. Nothing here changes that; the switch does.
- **Hand-made links.** The ladder rests on links typed by hand or by AI. A check fails the build when an idea has no `serves`, a
  decision has no `principle`, or a feature has no infrastructure, so gaps are seen and not hidden.
- **Moderation by one person.** Fine for tens of messages. Past that, the answer is trusted pen names, not automatic publishing.
