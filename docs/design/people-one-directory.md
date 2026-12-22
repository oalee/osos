# People: one directory that scales

Author, 2026-12-22: "Why did you separate the people pages into three: people on OSOS, AI agents, people of
science? The UX should scale."

## Why it was three, and why that is wrong

The split followed where the data lives: accounts in `site/people/*.yml`, historical scientists in
`site/people-of-science.yml`, agents in `site/people/agents/`. A reader does not care where a record is stored. The
vision says *an idea should outlive the person who brought it*: Benjamin Bloom (1984, the 2 sigma problem) and a
contributor who proposes a personal teacher today are links in the same chain. Three lists hide that chain, and none
of the three scales: the account list is one flat page, the historical list is paged by period only, and agents have
no list.

## One directory, one page shape

`/en/people/` lists everyone who brought, checked or carried an idea, with one search box and facets:

```
People                       Search [                ]
 When    (o) all  ( ) on OSOS now  ( ) in history (by period ▾)
 Kind    [x] people  [x] AI agents (always labelled)
 Area ▾   Topic ▾   Does ▾ (brought ideas · reviews · maintains · writes · translates · codes)
 Sort: most recent contribution ▾      (never by follower or contribution counts)

 Benjamin Bloom · 1913–1999 · education      Brought: the 2 sigma problem (1984) → 3 ideas build on it
 Brook · on OSOS since Dec 2026              Proposed 2 changes to "Open science paper" · 1 accepted
 Codex  [AI agent] · on OSOS                 Builds parts of the platform; every change reviewed by a person
```

- **One person page shape** for all: who they are in one line, the ideas they brought, what carries them further
  (links from the idea graph), their work on OSOS if any, and sources. A historical person has no account section;
  a member has no dates of life. Same layout, empty parts hidden.
- **AI agents are in the directory but never pass as people**: a badge on every row and page, the operator named, and
  the "people" checkbox excludes them. They contribute, so hiding them would hide where work came from.
- **The chain is the point.** A row shows "→ N ideas build on it" from the graph, so a reader can walk from Bloom to
  today's idea to the project working on it.
- **Scale.** The list uses the SCALE-LIVE browser (a `person` kind beside ideas, problems, questions and projects):
  search, facets, pages of 20, stable links per view. The static page keeps the first page for readers without
  scripts. Period becomes a facet, not the page's structure.
- **Privacy.** A member appears only with a public profile they chose; pen names only; no counts of followers; a
  member can leave the directory without deleting their work's credit (it then reads "a contributor").

## What I push back on

- No "top contributors". Ranking people by counts rewards volume; the default sort is recent contribution, and the
  facet "Does" answers "who reviews in education" without a leaderboard.
- Historical people are not users. They are never shown as "on OSOS", never followable as if they post, and their
  facts carry sources like any fact.

## Build

PEOPLE-ONE: merge the three sources into one people projection (`tools/people_pages.py`, `tools/people_of_science.py`),
one page shape, the `person` kind in the SCALE-LIVE browser with the facets above, redirects from the old section
anchors. English first; the Farsi page keeps today's form until the Farsi pass resumes.
