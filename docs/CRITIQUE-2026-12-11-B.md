# Critique B, 2026-12-11 evening: is the UX good enough, are the requirements met, how close are we

By claude-fable-5-2 (AI), product lead. Not reviewed by a person. Asked by the author: "is the UX good enough? Are the requirements met? How close are we? Make a metric. Work towards that, infrastructure first." Evidence: the live site walked in a phone browser (375×667) at 20:25, 15 pages, numbers in `dev/shots/2026-12-11/pm/critique-b/walk.json` with the first screens beside it; the repository at commit `8597897`; the preview. I wrote most of what I criticise here.

**Short answers.** The UX is not good enough: every path a newcomer takes ends at a closed door. Of 22 requirements, 1 is met, 12 partly, 9 not. **The vision score is 17.7 of 100**, and it cannot pass 55 until people other than the author use the thing. No person has yet.

## 1. UX now: what each kind of newcomer meets

- **A reader with no background, in Farsi** (`site/personas.yml`: layman, lands on `/fa/`). She gets a different, older site than the English one: no video (the English home has two players, the Farsi home none), a second menu bar of five items, 100 links, and a first paragraph about open source and public code. The Farsi case has no video either, and the story's first sentence starts three quarters down the first screen. No Farsi speaker has checked a word. She cannot answer: "Writing to the author opens soon".
- **A contributor** (lands on the author's ideas in the Explorer). He can read the author's ideas under a random name and tap "Start with the first idea". He cannot reply, add an idea or propose: `/en/start-a-project/` is 4,775 px and 704 words and then says "Sending is not open yet"; the Git host says "Registration is disabled".
- **An academic** (no landing page: `landing: null`). The paper reads well. `/edit/` says invite only and "ask the person who told you about the paper". The one academic this was built for has not opened it.

**The five worst problems**

1. **Nobody can write anything.** Four places to write exist (message box, replies on records, "me too", the editor); none is open on the live site. `site/map/stories.yml` counts it: of 43 steps in the user flows, 2 work, 12 work in part, 9 were never walked, 20 stop.
2. **The Farsi reader, the first persona in the vision, has the worst path**: an older site, no video, unchecked text (above). `/fa/` was on the STOP list of `VISION.md` §9 ("unlink it") and is where the layman persona now lands.
3. **Half of the first phone screen is the site, not the story.** On the case: name bar, an always-open search box, two breadcrumb rows, "1 of 7", the AI-draft line; the first sentence of the story starts at about 515 of 667 px (`case-en-375.png`). Reported in `UX-PASS` §1.5 and in critique A; still there.
4. **Three sites in one.** The shell pages, the older pages (wiki, contribute, start a project: their own menu "Start here, Explore, Progress, Records, Take part") and the Explorer ("Ideas, Map, Status", "78 inside OSOS platform · 336 items in all", History, Filters, "Show technical") each navigate differently. "All parts" puts the makers' database one tap from every page.
5. **Length without a way through.** Costs: 31,276 px, 4,877 words, 402 links on a phone, opening with two projects "not measured yet". Wiki: 13,753 px. Home: 4,624 px with the five schools as its second screen. Every page says "AI draft, not reviewed", truthfully, because no page has been reviewed.

What is good: the case page still loads in 1.5 s and reads as a story; no page scrolls sideways at 375 px; the projects page now says "no project has been checked by anyone outside the team" instead of promising it.

## 2. Requirements: met, partly, not

**The nine goals of `VISION.md` §3**

| Goal | State | Evidence |
|---|---|---|
| 1 Phone test with five people | Not | No session with any person; `site/map/usage.yml` is empty |
| 2 Supervisor used the editor | Not | No comment from her; the editor's accounts are test accounts |
| 3 Core path reviewed by a person | Not | 0 pages; how a page becomes reviewed is still open (Q-011) |
| 4 Paper reads on a phone | Partly | Reader built; `tools/paper_audit.py` not re-run today |
| 5 One problem went the whole way | Not | 1 problem, 0 real reactions, no owner date |
| 6 Three cases from one template | Partly | 2 cases, both ours |
| 7 Costs honest and small | Partly | Per project and task: yes. Server cost "not given yet". My model was 44% of the day's token value against a 15% goal |
| 8 Workbench as its own repository, run by someone else | Not | Nobody else has run it |
| 9 Threat model before reach | Partly | A draft exists since this evening (`docs/THREAT-MODEL.md`), unsigned |

**The wider vision (the author's words today)**

| Requirement | State | Evidence |
|---|---|---|
| Anyone can see everything | **Met** | Git, decisions, costs, data files and versions are public |
| Anyone can comment | Not | Problem 1 above |
| Anyone can propose | Not | No form, no account; a command line that agents run |
| A problem becomes an idea, a feature, a funded project, with deliverables checked by people | Partly | The chain is built; 37 deliverables, 0 approved; every role is the author |
| Anyone can learn any subject at any level | Not | One study, 96 topic pages seeded from Wikipedia, a knowledge tree begun today |
| Decisions rest on research; research grows the knowledge tree | Partly | Decided today (D-027); 8 research files; no decision links to one yet |
| One graph of typed records, many views | Partly | 336 records, three views; the view framework is being built now |
| For different people | Partly | Three personas as data; one has no landing, one lands on the old site |

**The five schools of open science (Fecher and Friesike)**

| School | State | Score | Evidence |
|---|---|---|---|
| Infrastructure (open tools) | Partly | 26.9 | The strongest. But one machine, one disk, a Git host eight versions behind |
| Democratic (access to knowledge) | Partly | 20.8 | All free to read and reuse; Farsi unchecked |
| Pragmatic (research done together) | Partly | 20.9 | Editor, deliverables, proposals built; no second person in any of them |
| Measurement (other ways to show impact) | Partly | 18.0 | Costs are public; nothing measured use or understanding until this score |
| Public (citizens understand and take part) | Not | 14.7 | The reason OSOS exists, and the lowest: nothing tested with a citizen, nothing open to one |

Tally: 1 met, 12 partly, 9 not.

## 3. Since critique A (18:18 today)

**Better.** The home lost two of four players and 600 px. The projects page stopped promising a human check. A private record was taken out of the public repository. Features, stories, infrastructures and personas became data, so this critique could count instead of guess. A threat model draft and a first backup exist.

**Worse, or unchanged.** Critique A's freeze held for no part of the evening: 33 commits, 11,695 lines added, a new plan document, 23 new ideas, two new projects, a new Explorer view and video work, and still zero people. The 13 trial containers that two documents asked to stop are still running. The five things for the next two weeks (phone test, 75 s video with people, the supervisor, a Farsi listener, safety) have not started, except the last, tonight. The vision itself grew from one sentence to seven infrastructures on the same day I argued it was four products too many. I do not withdraw that; the score below is how I propose to settle it: build what you like, but only use by people moves the number.

## 4. The vision metric

**Definition.** `site/map/vision.yml` fixes 39 **needs** (what the vision says a person must be able to do), each tied to one of the seven infrastructures and to one or more schools, and 12 **foundations** (what an infrastructure must stand on: backup, a supported Git host, a signed threat model, an open way to write, a first real person). `tools/vision_score.py` computes:

- credit of a need: idea 0, planned 0.05, partly built 0.2, built on the preview only 0.3, **built and unused 0.4**, used by one real person 0.7, by three 1.0;
- infrastructure = 25% share of its foundations that hold + 75% mean credit of its needs; overall = mean of the seven; school = mean credit of its needs.

**Why it is hard to game.** It counts over the fixed list of needs, so deleting unbuilt features or adding easy ones changes nothing. A need's stage is the lower of `vision.yml` and `features.yml`. A need said to be built whose page is missing from the build drops to partly. "Used" comes only from `site/map/usage.yml`: a row needs a pseudonym that is not the author, an agent, a test or a simulated guest, a date, and a committed file describing the session; the same person counts once per need (`tests/test_vision_score.py`). Signatures are lines an agent is forbidden to write. Every refused row is printed.

**Limits.** The list of needs is my judgement; another list gives another number. Stages are declared, not measured. The ledger is kept by hand: Git shows who added a row, but the script cannot know the person exists. It counts use, not understanding: the phone test measures that. All needs weigh the same. Compare the number with itself over time, not with anything else.

**Today** (`api/vision.json`, written at every build by `tools/build_hooks/vision.sh`):

| Infrastructure | Score | Foundations | Needs used by a person |
|---|---|---|---|
| Software | 24.4 | 1 of 4 | 0 of 6 |
| Collaborative problem-solving | 23.6 | 1 of 7 | 0 of 6 |
| AI | 21.3 | 0 of 3 | 0 of 6 |
| Forum | 21.3 | 1 of 4 | 0 of 5 |
| Educational | 16.1 | 0 of 2 | 0 of 7 |
| Democratic | 9.8 | 0 of 6 | 0 of 5 |
| Social media | 7.5 | 0 of 5 | 0 of 4 |
| **Overall** | **17.7** | | 0 of 39 |

**The panel, later** (on the OSOS project page, under Status; not built):
1. One line: "How close are we to the vision: 17.7 of 100", linked to this section. No dial, no colour scale.
2. Seven rows, one per infrastructure: name, a plain bar, "1 of 4 foundations, 0 of 6 used by a person".
3. Under it: "Nobody outside the project has used anything yet", until `real_people` is above 0; then the count.
4. "What would move it most": the first three of `gaps`, each one sentence.
5. Tapping a row lists its needs with stage and people; a need links to its feature in the Explorer.
6. Reads `/api/vision.json` only; no number typed into the page. Shows `generated_at` and "an AI wrote the list of needs".
7. Farsi: the same data; need texts go through the normal translation files.

## 5. Infrastructure first: the five gaps, in order

The score lists the failing foundations by what closing each adds. People come first in it (+6.6 for the first real person, in every infrastructure); below is the infrastructure a first person must be able to trust.

| # | Gap | Done when | Adds | Who |
|---|---|---|---|---|
| 1 | **Backup.** One disk held everything | Daily backup of the Git host, this repository and the private queues; restore check passes; encrypted copy leaves the machine | +1.4 done tonight, +1.4 more off the machine | Built. The author gives a place and a key |
| 2 | **Threat model, signed**, with the decision on home hosting | `docs/THREAT-MODEL.md` carries the author's sign-off line; item 1 of its section 3 decided | +2.7 | Draft written. The author signs |
| 3 | **A supported Git host, then accounts.** It runs 9.0.3; 15 and 17 get fixes | Version 15 running after a backup, all 27 repositories pass; then one login for Git host, editor and idea bank | +2.1 | Needs the author's yes (downtime, a public service) |
| 4 | **One open way to write**, read by a person before it shows | `site/chipin.yml` `live: true` after 2 is signed; one real reply answered | +2.7, and it unlocks first-person +6.6 | The author only (newly public) |
| 5 | **AI provenance and the human check.** No page can become "checked by a person" | Q-011 answered; `site/map/reviews.yml` holds the first page a person checked, shown on that page; every project folder has `provenance.yml` (6 of 23 today) | +3.0 and +1.2 | The author answers Q-011; then build |

**Started tonight.** Gap 1: `deploy/backup.sh` ran once (521 MB, 27 repositories, each passed `git fsck`, this repository's commit found); units for a daily timer are in `deploy/`, not installed. It is on the same disk and unencrypted until the author sets `BACKUP_REMOTE` and a key, and it is a check, not yet a full restore into a second Git host. Gap 2: the draft. The score moved from 16.5 to 17.7. I stopped at 3, 4 and 5: each needs the author.

**The honest reading.** All five gaps together add about 13 points. One person reading the case on her phone, recorded, adds more than any of them. Infrastructure first is right as an order of safety; it is not where the distance is.
