# Problems that can scale: levels, a tree, and a list that stays readable

Author, 2026-12-22 (in plain English): "A personal teacher for everyone, in every language and culture is not a
problem of its own. It is part of the problem of open science: science is not open. Open means accessible and
understandable to everyone, regardless of language, culture or level of knowledge. The WLF tweets not being labelled
is a specific problem of the WLF paper. We need proper categorization and UX for problems, so they can scale."

Today the seven problem files mix three different things: a problem of open science (research behind paywalls),
problems in the world that research studies (propaganda), and a solution written as a problem (a personal teacher).
The one project problem (WLF tweets not labelled, `wlf-propaganda/P-001`) lives in `site/map/graph.yml` and is not on
the problems page at all. With seven records this is untidy; with ten thousand it is unusable.

## 1. Three levels

| Level | What it is | Who adds them | Where it shows | Example |
|---|---|---|---|---|
| **Open science** | Why science is not yet open to everyone. Fixed, few, the reason OSOS exists | the maintainer only | top of `/problems/` | Science is hard to understand for most people |
| **In the world** | A problem in society or a field that research works on | anyone, held for a first look | `/problems/`, grouped by area | Propaganda; I can't tell what is true about Iran online |
| **In a project** | Something that blocks one project or paper | the project's people | the project page ("What this needs"), and in search with Level = In a project | The WLF tweets are not labelled |

New field `level: open-science | world | project`. A project problem also has `project:` and, when it blocks a paper,
`blocks:` (the paper slug). Every problem except the open-science ones has a `parent` (the wider problem it is part
of), so everything hangs from one tree. A project problem may also name `serves:` (the world problem its project
works on: WLF tweets not labelled → Propaganda), so the chain reads upward without making the project problem a
child of the world problem.

## 2. The open-science problems are the vision, read backwards

The vision is *science that everyone can learn, check and carry further*. Each verb that fails is one open-science
problem. Four records, fixed:

| Id | Title | Narrower problems already on file |
|---|---|---|
| `science-out-of-reach` | Research is locked away from many of the people who need it | (the current `research-behind-paywalls`, renamed in place: its id stays as an alias) |
| `science-hard-to-understand` | **Science is hard to understand for most people**: by language, by culture, by level of knowledge | new: three children, one per barrier |
| `science-hard-to-check` | Much of science cannot be checked | `results-that-do-not-replicate`, `results-that-are-never-published` |
| `ideas-get-lost` | Ideas are lost when the people who brought them stop | none yet |

`science-hard-to-understand` is the author's point. Its three children name the barriers:

- *Science is mostly written in a few languages* (language).
- *Science is explained in ways that fit one culture* (culture: examples, stories, ways of teaching).
- *Science is written for people who already know it* (knowledge level: jargon, assumed background).

The facts on file move with their meaning: the share of people without education in a language they understand goes
to the language child; tutoring results (Bloom, VanLehn, Nickow et al.) are evidence *for an idea*, so they go with the
idea below. No fact is rewritten; each keeps its source and `checked: false`.

## 3. Ideas hang under problems, not beside them

**A personal teacher for everyone, in every language and culture** becomes an idea (`I-` record in
`site/map/graph.yml` with its wording in `site/map/ideas.yml`), answering `science-hard-to-understand` and its three
children. Station 4 of the problem page ("Proposals") lists ideas that answer the problem or any narrower one, each
with its state. The old address `/en/problems/personal-learning-at-scale/` redirects to the idea.

Other existing ideas that answer the same problem get the same link (plain versions and learning material on the
wiki, documentaries that grow, the tree of science through time). An idea can answer more than one problem.

## 4. The problems page at scale

```
Problems
Why science is not open yet                                    (open-science level, always 4 cards)
 [Out of reach]  [Hard to understand]  [Hard to check]  [Ideas get lost]
   3 narrower · 5 ideas · 2 projects    ...

Problems research works on                         Search problems [           ]  Area ▾  State ▾
 Society and democracy (12)          Propaganda: a bug in democracy · I can't tell what is true... · all 12 →
 Education (4)                       ...
 Health (0)                          ...

Problems inside projects are on each project's page. Search them with Level: In a project.
```

- Open-science cards first, always four, never paged. Each card: title, one line, counts of narrower problems, ideas
  answering it, and projects working on it.
- World problems grouped by area (`site/map/areas.yml`), each area showing its three newest-active and "all N". Above
  about 20 in an area the area link opens the million-record browser (SCALE-LIVE) filtered to that area.
- The SCALE-LIVE browser gets two facets: **Level** and **Part of** (any ancestor), so "everything under Hard to
  understand" is one link.
- A problem page shows the chain at the top (Open science › Hard to understand › Written for people who already know
  it), its narrower problems (searchable when more than 20), ideas answering it, and projects working on it.
- A project page shows its project problems under "What this needs", each with the world problem it serves.

## 5. Raising a problem, so the tree stays clean

The raise form asks, in this order: the problem in one sentence (with the existing title lookup showing up to three
similar problems: "Is it one of these?"), **what is it part of?** (a picker of existing problems, required, starting
from the four open-science problems and areas), and whether it belongs to a project. An idea written as a problem
("we need X") gets one hint: "This sounds like an idea. Which problem does it answer?" A person checks every new
problem at first look and can move it in the tree; moves are recorded.

## 6. What I push back on

- Do not make the open-science problems a tag cloud of "barriers". Four fixed problems that map to the vision are
  something a reader can hold in their head; facets are for the long tail.
- Do not list project problems on the main page. At scale they are the majority and they read as tasks. They belong to
  their projects and to search.
- Keep one parent per problem. A second wider problem goes in `related`. Multiple parents make counts and the chain
  ambiguous.

## 7. Build

1. PROBLEM-LEVELS-01 (data): `level`, `project`, `blocks`, `serves` in the schema and `tools/problems.py --check`;
   the four open-science records; the three barrier children; re-parent the existing files; the personal teacher as an
   idea with a redirect; WLF P-001 shown as a project problem. Facts move, not rewritten. English and Farsi titles for
   new records are AI drafts, marked so.
2. PROBLEM-LEVELS-02 (UX): an unlinked, noindex preview `/en/problems-preview/` beside the live list, built from the
   same data, at 375 and 1366, light and dark, so the author can compare before it replaces `/en/problems/`.
3. PROBLEM-LEVELS-03: Level and Part of facets in the SCALE-LIVE browser; the raise form's "part of" picker.
