# OSOS UX design

By claude-fable-5-2 (AI), design owner, 2026-12-12. Not reviewed by a person. Companions: `docs/SYSTEM-DESIGN.md`,
`docs/BUILD-SPEC-2026-12-12.md`. Research: `site/projects/osos-ideas/research/navigating-and-contributing-ideas.yml` and
`browsing-connected-ideas.yml`. Shots of today's preview: `dev/shots/2026-12-12/design/` (375 and 1366).

## 1. What is wrong today (walked on the preview, 2026-12-12)
**The author's ideas are not on his profile.**
1. The profile draws 7 of the 93 records he raised (50 ideas, 19 questions, 17 things tried, 6 decisions, 1 problem). The other 86 sit
   behind a dashed card that opens a chooser with a drop-down, not the ideas (`03-profile`, `04-everything-raised`).
2. From the profile, the ninth idea of an area is five taps away: Everything, Ideas, area, More, idea.
3. There are two profiles: `/en/people/maintainer/` ("OSOS maintainer", a table, 21 ideas) and the Explorer one ("Jolly Ocelot", 50). Neither links to the other, and nothing leads to either: `/explore/` opens the old map ("336 items"); the home page and the header have no People or Ideas entry.
4. His design work is not his in the data: 55 features, 34 stories, 7 flows and 21 of 27 decisions have no person, and his 103 asks about the platform are kept out of the graph.
5. The data named in the brief is not the gap: all 50 ideas have `by` and an area. The gap is the view, and the links upward (cause 7).

**The design of OSOS is hard to follow.**
6. Three navigation bars with different words (site header; Start here, Explore, Progress, Records, Take part; Ideas, Map, Status). The tab "Ideas" opens People.
7. The chain cannot be walked because the links do not exist: 0 of 50 ideas link to the goal, an infrastructure or a need; 3 link to a way; 22 have no feature; 0 of 55 features link to a need; 0 of 27 decisions link upward. The principles are prose in `docs/DESIGN.md`.
8. Eight groupings compete: areas, infrastructures, feature groups, themes, schools, ways, topics, kinds of user. A drop-down of twelve entries drawn from four of them sits on every view.
9. 47 of 52 links between ideas say "Related". Fourteen platform ideas are a flat set, eight at a time. The platform's own pages are long documents: the OSOS project page is 8,689 px at 375, the decision list 9,868 px.

**Contributing is hard.**
10. On the live site nobody can write: `open_writing: {live: false}`. No screen fixes that; three steps do (`docs/SYSTEM-DESIGN.md` section 10).
11. On the preview the only way in is at the foot of a record, 2,400 px down at 375. Profile, area and view have no "add". After sending, nothing: no page for the contributor, no place to see one's own ideas, no approved contribution on record yet.
12. There is no road from idea to proposal to decision: the proposal is a Markdown file to copy, `/en/contribute/` says "when contribution opens", "Challenged: nothing on record" on every idea, and feature request, design proposal and funding proposal cannot be told apart.

## 2. One navigation model
1. **Four doors, one header, everywhere:** People (who), Platform (OSOS itself), Projects (the research), Knowledge (the tree); plus Search and one **Add** button.
2. **One grammar on every screen: place, group, record.** A place shows at most nine groups; a group shows all its records; a record shows its neighbours. Tapping moves you; the trail on top shows the way back. Any record is at most three taps from its door.
3. **One record page for every kind,** ending in the same "Your turn" bar. Links are read in both directions and grouped by what they mean: Why (up), What came of it (down), Linked.

Header at 1366: `OSOS | People | Platform | Projects | Knowledge | [search] | + Add | فارسی | ◐`. At 375: top row `OSOS · search · ◐ · language`; bottom bar, fixed: `People · Platform · + · Projects · Knowledge` (five targets, 44 px high). The same bar on MyST pages and in the app. Labels never change with the page.

Group rule (this is how it scales): a group shows every record as a card, up to 24. Above 24 it splits by the next facet in this order: area or infrastructure, stage, year. No "More" page, no numbered list, no drop-down filter.

## 3. The profile: a person's home
Route `#/people/<id>`. One page, top to bottom; no tabs.

```
375                                        1366
[JO] Jolly Ocelot   pen name               [JO] Jolly Ocelot  ·  vision sentence          [+ Add to this]
Vision sentence (2 lines)                  50 ideas · 103 asks · 19 questions · 17 tried · 6 decisions
50 ideas · 103 asks · 19 questions ...     PUT FIRST   [card][card][card][card][card][card][card]
PUT FIRST  > 7 cards, sideways scroll      IDEAS BY AREA                  [By area | Over time]
IDEAS BY AREA      [By area | Over time]   +-Platform 10-+ +-Participation 10+ +-Science 7--+
+--------------------------------------+   | ##==------- | | #===------     | | #==----    |
| The platform                   10    |   | title       | | title          | | title      |
| [##built ==under way --proposed]     |   | title       | | title          | | title      |
| Title of idea one                    |   | title  +7   | | title  +8      | | title +3   |
| Title of idea two                    |   | ~ Partic. 6 | | ~ Platform 6   | | ~ Educ. 3  |
| Title of idea three          +7 more |   +-------------+ +----------------+ +------------+
| ~ linked with Participation 6        |   (8 tiles, 3 columns)
+--------------------------------------+   ASKED OF THE PLATFORM   8 theme tiles, same shape, bar = met / partly / not yet
ASKED OF THE PLATFORM  (8 theme tiles)     ALSO RAISED   Questions 19 · Things tried 17 · Decisions 6 · Problems 1
ALSO RAISED (4 tiles), then WORK           WORK   2 projects · commits · hours · costs (from people.json)
```

- **Tile** = one group: name, count, a three-part bar (built, under way, proposed; widths by count; each part has a word on focus and in the text below for screen readers), the first three titles (the person's "put first" records lead), "+n more", and one line "linked with <area> n" for the area it shares most links with. The whole tile is one link.
- **Group screen** `#/people/<id>/area/<area>`: every idea of the tile as a card, in **thread order**: an idea that came from or needs another sits under it, indented, joined by a line in the link's colour; the word on the line says which ("Came from", "Needs"). An idea linked into another area ends with a chip "→ Participation: <title>". One column at 375, three columns of threads at 1366. This is how the ideas connect, shown without a graph of everything.
- **Over time** (the one switch): the same cards on a line by the date first said, 2023 to today, year marks on the left, colour by area. It shows the 2023 origin and what grew from it ("Came from" lines).
- **Asked of the platform**: the 103 asks by 8 themes. Words on the bar: Met, Partly, Not yet, Built differently. A request card links to the features and records that answer it. This is where the design of OSOS hangs on the person who asked for it.
- Counts are words, never record numbers. Ids (I-012) show only on the full page and in Git.
- Another person's profile is the same page. A seat ("A digital-democracy expert") is a profile with no tiles and one button, "Take this seat". `#/people` shows people as cards with the same counts line, seats after them.

## 4. Platform: OSOS itself
Route `#/osos`. A ladder of six rungs; each rung answers one question. It is drawn as six wide bars (375: stacked; 1366: stacked, with the three example titles to the right), joined by a line down the left with the question on it.

| Rung | Question | Records | Groups on tap 2 |
|---|---|---|---|
| Vision | Why does OSOS exist? | The goal, 5 things open science asks for, 39 needs | The 5 asks |
| Principles | What rules does it keep? | 9 principles | none: the 9 cards |
| Design decisions | What was decided, and why? | 27 decisions | By principle |
| Features | What does it do today? | 55 features | By infrastructure (7), with the stage bar |
| Ideas | What is proposed? | Ideas with an infrastructure (47 of 50) | By infrastructure |
| Proposals | What does someone offer to do? | Proposals, by state | Draft, Last call, Decided, Looking for funding |

- **Three taps:** Platform (the ladder), a rung (its groups), a group (its records); the record is the third tap. From a rung with no groups it is two.
- Each rung bar shows: name, the question, a count in words ("55 features, 22 built"), the stage bar, three titles.
- **One tap up or down from any record.** The record page gets two rows above "Linked": **Why** (the rung above: the principle a decision keeps, the need a feature meets, the way an idea serves) and **What came of it** (the rung below: features of a decision, proposals and features of an idea). A record with an empty Why row says "Not linked to a reason yet" and offers "Suggest one"; the gap is visible.
- The life of an idea runs up the ladder (idea, proposal, decision, feature); the ladder is read top down, the track on a card left to right (section 6). Ideas with no infrastructure (trial zones, a propaganda course) are not on the ladder. They live on the profile and under Projects or Knowledge.

## 5. The record page (exists; four changes)
Keep the centre card, the neighbours, the "Said, Challenged, Changed" lines and the strip. Change:
1. Neighbours in three named rows: Why, What came of it, Linked (at most 9 cards each; more follow the group rule).
2. The track shows the road of section 6, with the date of the last call when there is one.
3. "Your turn" is a bar fixed to the bottom at 375 (above the door bar) and a panel at the right at 1366: `Comment · Build on this · Propose a change`.
4. "Next:" goes. It guessed where the reader wants to go.

## 6. Contributing
**Add** opens one sheet with five choices; on a record the first three are pre-filled with that record.

| Choice | Asks | Becomes |
|---|---|---|
| Comment | Text; optional "this is wrong / something is missing / I agree" | A line on the record's strip |
| An idea | Title; one sentence (140); area (8 chips); "builds on" (search, optional) | An idea, stage Proposed, on your page |
| A feature for OSOS | "As a ..., I want ..., so that ..." ; kind of user (3 chips); infrastructure (7 chips) | An idea on the Ideas rung, linked to a story |
| A design proposal | On a decision, feature or flow: what to change, why, what it replaces | A proposal that answers that record |
| A proposal for funding | From an idea: the six plain questions of the template, deliverables with a measure and a date, a cost | A proposal, state Draft, then Looking for funding |

- Before an idea or feature is sent, the sheet lists up to five records with similar words: "Is it one of these? Add your voice instead." One tap sends an "I agree" comment there.
- After sending: the item shows at once on your page (`#/me`) as "Waiting for review", with Undo. The sheet says who reads it and that it is public once approved. On the first send it shows your pen name ("You are Quiet Heron 4821 here"), one line on what it is, and "Copy my key".

**The road from idea to decision** (one track on idea and proposal cards):

`Idea → Talk → Proposal → Last call → Decided → Built`

| State | Enters when | Who | Shown |
|---|---|---|---|
| Idea | It is approved from the queue or written by its author | Anyone | "Proposed by <name>" |
| Talk | It has one approved comment or link from another person | Anyone | The count of voices in words: "2 people" |
| Proposal | Someone writes a proposal that answers it | Anyone; several may | Card of each proposal |
| Last call | The decider sets a date, 10 days ahead | The decider | "Last call until 22 Dec: speak now" |
| Decided | A decision record: Accepted, Declined or Postponed, with reasons and what was considered and not chosen | The maintainer, until governance is written; the card says so | The outcome and the first reason |
| Built | An accepted proposal has a feature or a project that is built | Whoever delivers | Link to the feature or project |

Declined and postponed stay on the map with their reasons. Accepted is not built: the track keeps them apart. No votes and no thresholds.

## 7. The flows, end to end
| Who | Steps | Ends with |
|---|---|---|
| The author | Bottom bar People, own card, sees 8 area tiles and 8 ask tiles, taps Participation, reads the threads, taps an idea, Why row shows the way it serves | Every idea within 3 taps; a missing link shows as a gap |
| The author, deciding | Platform, Proposals, Last call, a proposal, reads the strip, tells the AI or edits the decision file | A decision card with reasons on the proposal and on the idea |
| An expert, from a link | Opens an idea, reads card and strip, taps Comment in the bottom bar, sends, sees pen name and "Waiting", opens `#/me` | A page of their own; after approval the idea moves to Talk |
| An expert, with an idea | + Add, An idea, types, sees similar ideas, picks "builds on", sends | The idea on their page; after approval, on the area tile and in the thread under the idea it builds on |
| A reader with no background (Farsi, phone) | Home, video, Platform in the bottom bar, Vision, one ask, a need in plain words | Understands what the platform is for; may tap "I agree" |
| A supervisor | A project page, a record, "this is wrong" with a source | The line under Challenged; the record shows it is contested |
| Someone with money or time | Platform, Proposals, Looking for funding, a proposal, its deliverables and cost | The existing "I can do this" offer |

## 8. Screens
| Id | Screen | Route | State |
|---|---|---|---|
| S2 | People | `#/people` | Change |
| S3 | Profile | `#/people/<id>` | New layout |
| S4 | Group (threads) | `#/people/<id>/area/<a>`, `.../theme/<t>`, `#/osos/<rung>/<group>` | New; one component |
| S5 | Over time | `#/people/<id>/time` | New |
| S6 | Record | `#/r/<id>` | Four changes |
| S7 | Platform ladder | `#/osos` | New |
| S8 | Rung | `#/osos/<rung>` | New; tiles as on the profile |
| S9 | Add sheet and its five forms | `#/add`, `#/add/<kind>?on=<id>` | New; replaces the comment row |
| S10 | My page | `#/me` | New; a profile from the pen name |
| S11 | Home, Projects, Knowledge tree, Search | `/en/`, `/en/projects/`, `#/v/knowledge`, header | Exist; get the header |

Old routes (`#/ideas`, `#/views`, `#/v/ideas/...`, `#/map`) redirect to the nearest new screen. Every screen works with a keyboard, has one `h1`, and reads in order without the picture.

## 9. What I would not build now, and why
- **A graph of all ideas.** Rejected twice by the author and by the research; threads inside a group show the connections.
- **Votes and thresholds.** With one real person a count is noise and one browser can fake it. "n people" in words is enough until there are ten.
- **Payment, and turning the 103 asks into ideas.** A funding proposal ends in a record and an offer; money needs a fiscal host first. The asks overlap the 50 ideas; they are shown as asks, linked to what answers them, because merging by hand would lose which is which.
- **More views.** Each new view was a new list. The model above has four doors and one group component.
