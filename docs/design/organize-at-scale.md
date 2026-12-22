# Organizing problems, ideas, questions and projects so they can scale

Author, 2026-12-22 (in plain English): "I asked you before to build problems, ideas and the rest in a way that can
scale. The problem I brought up (a personal teacher filed as a problem, when it is an idea answering the problem that
science is not understandable to everyone) is itself a scaling problem. Do it properly."

The author is right. With seven records one person can see that a solution was filed as a problem. With a million,
from thousands of contributors, misfiled items are the normal case: solutions written as problems, project tasks
written as world problems, the same problem raised forty times in different words, a problem filed under the wrong
wider problem. A system that scales is not one that lists a million items fast (SCALE-LIVE already does that). It
is one where **every item has a place, a wrong place is cheap to see and cheap to fix, and nobody has to read
everything to keep it tidy.**

This builds on `collaborate-on-records.md` (proposals, maintainers, links, merge, split, ranking) and
`items-at-scale-v3.md` (browsing a million). It replaces the problem-only framing of `problem-levels.md`, which
stays as the first worked case.

## 1. Every item answers three questions

| Question | Field | Values |
|---|---|---|
| **What kind is it?** | `kind` | problem (something wrong), idea (a way to fix it), question (something not yet known), project (people doing the work), paper (what they found) |
| **How wide is it?** | `level` | open science (why science is not open: fixed, four), in the world (a field or society), in a project (inside one project or paper) |
| **Where does it hang?** | `parent` + typed links | one wider item of the same kind, plus links across kinds |

One parent per item, of the same kind, makes a tree per kind with readable counts and one breadcrumb. Everything
across kinds is a typed link, all from `collaborate-on-records.md` §3: idea **addresses** problem; project **works on**
problem or idea; question **asked about** problem, idea or paper; paper **reports on** project; project problem
**serves** world problem.

## 2. One spine: the four open-science problems

The vision is *science that everyone can learn, check and carry further*. Read backwards, it gives four fixed
problems, the roots everything else can reach by following parents and links:

1. Science is out of reach (paywalls, sanctions, cost).
2. **Science is hard to understand for most people**, by language, culture and level of knowledge.
3. Much of science cannot be checked (unpublished results, replication).
4. Ideas are lost when the people who brought them stop.

World problems (propaganda, taking part between elections) are what research works on. They do not hang under the
four; their projects and papers do, through how they are done (an open project on propaganda is *checkable*, its
explainer is *understandable*). Project problems (WLF tweets not labelled) hang under their project and **serve** a
world problem. Ideas hang under the problems they address: *a personal teacher for everyone, in every language and
culture* addresses problem 2.

At scale the four roots are the stable top a reader can hold in their head; areas and topics (`site/map/areas.yml`
and the topic tree with its `broader` links) are the facets for the long tail. Areas are a filter, never a parent.

## 3. Catching misfiled items at intake

Every "new problem / idea / question" form asks, before the text:

1. **One sentence**, with the existing title lookup: up to three similar items of *any* kind ("Is it one of these?").
   A match offers *Add to it* (a proposal on that item) instead of a new item.
2. **Kind check, in words**: "Is this something wrong, a way to fix something, something nobody knows yet, or work
   you are doing?" A sentence that starts like a solution ("We need…", "A platform for…", "An AI that…") filed as a
   problem gets one hint: "This sounds like an idea. Which problem does it address?" The person decides; the hint
   never blocks.
3. **What is it part of?** A picker (required for everything except the four roots), starting from the four
   open-science problems, the areas and the person's own projects, with search.
4. **Level** follows from the choice: picking a project makes it a project item.

A first look (already required for new accounts' first items) checks kind, level and parent, not only safety.

## 4. Fixing misfiled items after the fact

Three acts, each the same proposal loop (a reason, the maintainer decides, History keeps it, the old address
redirects for good):

| Act | Example | Who decides |
|---|---|---|
| **Move**: change the parent | "I can't tell what is true about Iran online" under Propaganda | the maintainers of the item and of the new parent |
| **Retype**: change the kind | "A personal teacher for everyone" from problem to idea addressing *Hard to understand* | the item's maintainer; a steward if unmaintained |
| **Relevel**: change the level | a project task filed as a world problem, moved into its project | the item's maintainer and the project lead |

Retype keeps everything that fits the new kind (title, text, followers, discussion, credit) and turns what does not
into links: a problem's facts that argue *for* the idea stay as the idea's evidence; its children, if any, stay
problems and get a link. Merge and split (`collaborate-on-records.md` §4) are the other two repairs.

## 5. Nobody reads everything: work flows to the right people

- **Maintainers per branch.** A maintainer of a wider item sees moves, retypes and new children under it in "For
  you". Review scales by branch, not by one global queue.
- **Tidy-up queue per area**, worked by trusted people: items with no parent, no links after 30 days, more than 20
  children with no grouping (suggest a split), the same sentence as another item (suggest a merge), a problem whose
  text reads as an idea (suggest a retype). Each row is a suggestion with its reason; a person makes the proposal.
- **AI may suggest, never act.** Suggestions are labelled "AI suggestion, not checked by a person", go into the same
  queue, and count toward no limit. No similarity score ever merges, moves or retypes anything (the rule already in
  `collaborate-on-records.md`).
- **Counts roll up.** Every item shows counts of what hangs under it and links to it (narrower problems, ideas
  addressing it, projects working on it, open questions), never full lists past 20.

## 6. Browsing

```
Problems                                  Search [          ]  Kind ▾  Level ▾  Part of ▾  Area ▾  State ▾
Why science is not open yet
 [Out of reach]   [Hard to understand]   [Hard to check]   [Ideas get lost]
  3 narrower       3 narrower · 6 ideas    2 narrower         0 · 1 idea
  2 projects       2 projects               1 project
Problems research works on, by area
 Computational propaganda (2) · Digital democracy (1) · Education (0) ...
Problems inside projects are on each project's page.
```

The same frame serves Ideas (grouped by the problem they address, then area), Questions (by what they ask about)
and Projects (by what they work on). The SCALE-LIVE browser gains three facets: **Kind**, **Level** and **Part of**
(any ancestor), so "every idea addressing anything under *Hard to understand*" is one link. An item page shows its
breadcrumb, its rolled-up counts and three examples per link type, with "all N" behind a counted route.

## 7. What I push back on

- No free tags. Tags multiply into synonyms at scale; the topic tree with reviewed `broader` links is the vocabulary.
- No second parent. A second wider item goes in `related`. Two parents make counts and breadcrumbs lie.
- Do not let the hint block. A wrong kind is fixed by retype later; a blocked contributor is lost.
- Do not migrate everything by hand. Run the tidy-up checks over the existing graph (169 records, 31 without a topic
  today) and let people work the queue, starting with the author's own items.

## 8. Build

| Task | What | After |
|---|---|---|
| PROBLEM-LEVELS (running) | problems: levels, the four roots, barrier children, persona teacher to idea, WLF P-001 as project problem, preview page | |
| ORG-01 | `kind`/`level`/`parent` checks for ideas, questions and projects in `tools/ideas.py` and the graph; parents for existing ideas and questions; report of items with no place | PROBLEM-LEVELS |
| ORG-02 | Move, Retype and Relevel as record proposals beside merge/split (editor/record_*), with redirects and History | |
| ORG-03 | Intake: similar items of any kind, the kind check, required "part of" picker | ORG-02 |
| ORG-04 | Tidy-up queue per area with its five checks, AI suggestions labelled | ORG-01 |
| ORG-05 | SCALE-LIVE facets Kind, Level, Part of; rolled-up counts | ORG-01 |

All behind `record_proposals` and the existing intake switches; English first, Farsi paused.
