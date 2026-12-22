# Collaborating on records: one model for ideas, problems, questions and projects

By claude-fable-5-2 (AI), designer, 2026-12-20. **AI draft, not reviewed by a person.** Nothing here is built by
this document. Builds on `fork-and-pr.md`, `collaboration-layer.md`, `items-at-scale-v2.md`, `following.md`.

## 0. The model in one paragraph

A record is a short paper. The paper loop applies unchanged: **propose a change with a reason → a maintainer
decides, part by part, with a reason → a new version, with credit.** Nobody edits a record's text directly, not
even its first author after the first week. Everything else here (links, merges, splits, joining) is the same
act with a different body: a proposal, a reason, a decision, a line in History. One proposal page, one set of
status words (Sent, waiting · Returned to you · Accepted · Accepted in part · Not accepted: reason · Held for a
first look · Taken back), one inbox ("For you").

## 1. Changing the text

A record has few parts: title, summary, body, needs. A proposal changes one or more parts and carries a reason
of at least one sentence. The maintainer accepts per part. Each acceptance makes a numbered version; History
shows who proposed, who accepted, and the reason. Credit: the record lists "Written by" (first author) and
"Improved by" (everyone with an accepted proposal). A proposal not accepted stays readable with its reason.

```
+--------------------------------------------------------------+
| PROBLEM · Open science › Peer review          v7 · 3 Dec     |
| Reviews of null results take twice as long                   |
| Maintained by Mira · written by Linden · improved by 4       |
| [Propose a change] [Follow] [Make a variant]      ... More   |
|--------------------------------------------------------------|
| Summary ...                                                  |
| Needs: data from two journals                                |
|--------------------------------------------------------------|
| Addressed by 3 ideas · Worked on by 1 project · 2 questions  |
| Discussion (12) · Open proposals (2) · History (7)           |
+--------------------------------------------------------------+
```

Discussion is DISCUSS's thread. A proposal is not a comment: it changes text and needs a decision.

## 2. Maintainers, and records nobody maintains

- The first author is the maintainer. They may name up to two more. A project's maintainers are its leads.
- A maintainer cannot accept their own proposal when a second maintainer exists; when alone they may, and
  History says "accepted by the proposer".
- **Unmaintained** is a visible state, set by a rule, not a person: an open proposal waited 30 days, or the
  maintainer said "I step back". The page says "No maintainer. Adopt this record".
- **Adoption:** anyone with one accepted proposal anywhere may ask. The request is public for 7 days; the old
  maintainer can answer; no objection means it passes. A steward decides a contested case. The first author's
  credit never moves.
- While unmaintained, proposals still arrive and queue. Small ones (typo, dead link) may be accepted by any
  adopter-eligible person from a topic queue. Wording that changes meaning waits for an adopter.

Push-back: at a million records most will be unmaintained. That is normal, and the page must say so plainly
instead of pretending someone is listening. A proposal box that nobody answers is worse than none.

## 3. Linking records

Links are typed and have a direction: idea **addresses** problem · project **works on** problem or idea ·
question **asked about** paper, problem or idea · paper **reports on** project · record **built on** record
(set by copying, section 5).

A link is a proposal to the *target's* maintainer, with evidence: one sentence saying why, plus where to
look (a paragraph, a result, a version). Until decided it shows only on the source, as "says it addresses…".
Accepted links show on both sides. A link can be withdrawn by either side with a reason; History keeps it.

```
Link this idea to a problem
 Problem  [ search title or paste address        ]
 Relation (o) addresses  ( ) partly addresses
 Why      [ one sentence, required               ]
 Where    [ paragraph / result / version         ]
                                  [Send to maintainer]
```

Push-back: free linking is the cheapest spam on the site (attach your record to every popular problem). So:
no link without evidence, the target decides, and one account may hold five undecided links at a time.

## 4. Merging duplicates and splitting

**Merge** is a proposal naming the record that stays. Both maintainers must accept (or a steward, if one side
is unmaintained). On merge: the kept record gains "Also asked as" with the other title; the other address
redirects for good; both histories are kept and readable; authors and improvers of both are credited;
followers, links and discussion move over, marked "from the merged record". The existing rule holds: **no
similarity score ever merges two people's work.** SCALE-LIVE's duplicate guard suggests before creation;
merge repairs after.

**Split** is proposed by anyone, done by the maintainer: name two to five parts, say which sentences go
where. The original stays as a parent ("Split into 3 problems") and is closed to new links; children carry
"Part of". Links are not guessed: the maintainer assigns each, undecided ones stay on the parent.

```
Reviews are slow and unfair          SPLIT INTO
  |- Reviews of null results take twice as long     (4 ideas)
  |- Reviewers are not credited                     (2 ideas)
  '- Review time is not published                   (1 project)
```

## 5. Variants and projects ("built on")

Two buttons, as on papers, never one:

- **Propose a change** comes back to this record.
- **Make a variant** goes its own way: a new idea with its own maintainer and "Built on 'X', version 4" for
  good. **Start a project from this** is the same act with a project as the result, and adds "works on".

FORK-TREE draws the family and compares. This design only fixes the rule: a variant must say in one sentence
what differs, shown under its title. A variant with no stated difference is a duplicate and is refused.

## 6. Joining a project

Roles: **Lead** (maintains the page, accepts people and proposals) · **Member** (takes tasks, edits
workspace drafts) · **Helper** (did one task; credited, no rights). Tasks are small records on the project:
what, done-when, taken by. Anyone may take an open task marked "open to all"; finishing one makes a Helper.

"Ask to join" needs one sentence on what the person will do, or a task they took. The lead answers with a
reason. No answer in 14 days shows as "No answer yet" on the project, not as a refusal. This extends
`say/join_requests.py`.

```
Tasks (3 open)                      People
[ ] Collect review dates   open     Mira     lead
[x] Clean journal list     Linden   Linden   member
[ ] Translate summary      open     2 helpers
                                    [Ask to join]
```

## 7. Following and "since you last looked"

Follow exists (`following.md`). Added: each followed record remembers the version you last opened. The
record shows one strip, and "For you" groups by record, not by event:

```
Since you last looked (v4 → v7, 16 days)
 · Summary rewritten (Linden, accepted by Mira)   [see changes]
 · 1 idea now addresses this · merged with "Slow null reviews"
 · 2 proposals waiting                            [Mark as seen]
```

No email, no counts of unread, no streaks.

## 8. At a million

- **Record page:** the sketch in section 1. Counts with links, never full lists; three examples per link
  type; the rest behind a counted route.
- **Topic page:** SCALE-LIVE's list, plus one line per row for the first open need, and a "Needs a
  maintainer" tab. Parents of splits list children; merged records are absent.
- **Person page:** maintained records, accepted proposals, tasks done, each a counted list. No totals
  leaderboard, no follower count.
- **Ranking:** no likes. Default order mixes: recent accepted change, an open need, accepted links with
  evidence, a maintainer who answers. One fifth of each first page is reserved for records under 14 days old
  that passed a first look, rotated, so new work is seen. Every list shows "Sorted by: …" in words.
- **First-week limits** (OPEN-SIGNUP's numbers win): three new records, five proposals, five links, one
  merge or adoption request open at a time; first record, first proposal and first link held for a first
  look. Limits end with the first accepted proposal.
- **Moderation load:** maintainers moderate their own records; unmaintained ones fall to a topic queue any
  trusted person can work; stewards see only contested merges, adoptions and reports. Proposals untouched
  for 90 days on an unmaintained record close as "Not decided", reopenable. If the steward queue passes a
  set size, new-account limits tighten by themselves.

## 9. On by default, or behind a switch

| On | Behind a switch, off in the repository |
|---|---|
| Read History, credit, links, "Split into", redirects | `record_proposals` (propose and decide) |
| Follow (as today) | `record_links` · `record_merge` · `record_adopt` |
| "Since you last looked" for signed-in followers | `project_join` (tasks, roles) |
| | reserved slots in ranking |

## 10. What I push back on

1. **"Collaborate on everything" at once is overload.** A record page with six actions is a control panel.
   Three buttons show (Propose a change, Follow, Make a variant); link, merge, split and adopt sit under More.
2. **Live co-editing of records: no.** Records are short. Presence and cursors belong to papers and
   project drafts (WRITE-COLLAB). On a record, proposals are enough and keep credit clear.
3. **Millions of records is not the goal.** Millions of unlinked, unmaintained ideas is a landfill. Merge,
   split and "Needs a maintainer" matter more than the creation form; build them before raising limits.
4. **No popularity anywhere.** It rewards early and loud, and it is what spam optimises for.

## 11. Build plan (Codex; none touches the four running tasks)

**RECORD-EDIT.** Parts of a record as proposable units; proposal with reason; per-part decision; numbered
versions; History tab; "Written by / Improved by". Reuses the paper proposal page and status words. Does not
touch `/edit/` (WRITE-COLLAB), threads (DISCUSS) or copies (FORK-TREE). Switch `record_proposals`.

**RECORD-MAINTAIN.** Maintainer list per record, step back, the unmaintained rule, adoption request with its
7-day window, the topic queue for small fixes, first-week limits read from OPEN-SIGNUP, the 90-day close,
steward queue size. No search or list rendering (SCALE-LIVE gets one field: `maintained`).

**RECORD-LINK.** Typed, directed links as proposals to the target, with required evidence; both-sides display
after acceptance; withdrawal; counted link routes on the record page. Excludes "built on", which FORK-TREE
owns; reads it only.

**RECORD-MERGE.** Merge proposal with two-sided consent, permanent redirect, "Also asked as", moved followers
and links, joined credit; split into children with "Part of" and manual link assignment. Runs after creation;
SCALE-LIVE's guard runs before. Needs RECORD-EDIT and RECORD-LINK.

**PROJECT-JOIN.** Roles, task records, take and finish a task, ask to join with a reason, "No answer yet".
Extends `say/join_requests.py`. No editor rights changes inside `/edit/`; it hands WRITE-COLLAB a member list.

**RECORD-WATCH.** Last-seen version per follow, the "Since you last looked" strip, grouping in "For you", and
the ranking signals (recent accepted change, open need, evidenced links, answering maintainer, reserved new
slots) exported as fields for SCALE-LIVE to sort by. Renders no lists itself.

Order: RECORD-EDIT → RECORD-MAINTAIN and RECORD-LINK together → RECORD-MERGE → PROJECT-JOIN and RECORD-WATCH.

## 12. Questions for the author (defaults picked; work goes on)

1. May the first author edit freely in the first week? *Default:* yes, then proposals only.
2. Who are stewards at the start? *Default:* you, until three trusted people exist.
3. Reserved slots for new records: one fifth? *Default:* yes, behind a switch.
