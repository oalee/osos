# OSOS UX foundation

The goal, personas, user stories, journeys, navigation model, views, a clean-sheet redesign, a re-evaluation of every existing part and a migration order for the whole OSOS system. Workers reference personas as `P-x`, stories as `US-x`, ways as `W-x`, tasks as `T-x` and migration steps as `M-x`.

**Read in this order:** section 0 (the goal) → 2 (personas) → 9 and 10 (the reimagined experience and landing page) → 11 and 12 (what to change, in what order). Sections 3–8 are the detail behind them. Sections 9–12 are the newest thinking; where they go further than section 5 (for example five places instead of eight), sections 9–12 hold. Whether MyST remains the right software for this is a separate question for the author: [platform-options.md](platform-options.md).

- **Status:** draft, 2026-12-09. Written by AI (claude-fable-5-2) from the author's direction. Not reviewed by a person. **No real user has been tested yet**: everything here is a hypothesis until section 6 has been run.
- **Binding context:** [DESIGN.md](DESIGN.md) is the system design. Where this document disagrees with it, the conflict is listed in section 5.6 with a proposed change. Nothing here overrides DESIGN.md until the author accepts it.
- **Sources of intent:** [provenance/direction.md](../provenance/direction.md) (the author's messages, verbatim), `osos/D-001` (levels method and test-reader profiles), `osos/D-011` (retired level tabs and Learn view).
- **How the live site was judged:** pages fetched as HTML on 2026-12-09 from `https://ososcience.duckdns.org` (graph data at commit `cc63986`). The Explorer was judged from its source (`explorer/src`) and the JSON API, not by using it in a browser, and it was being changed at the time. Statuses marked "partial" for the Explorer need a hands-on check. A wiki import of topic pages (`tools/wiki_seed.py`, Wikipedia lead summaries plus AI plain-language drafts) appeared in the repository while this was written; it was not live when the site was checked, so "missing" for US-10 may already be out of date. Imported leads are not plain language by the D-001 rules, so the plain draft, not the Wikipedia lead, must be what the reader sees first.
- **ID note:** `P-1` … `P-9` here are personas. They are not the problem records (`osos/P-004`, always written with a project slug) and not the D-001 test-reader profiles (`P1`–`P7`, no hyphen). Always write "persona P-3". The mapping to D-001 profiles is in section 2.

## 0. The goal, and the ways toward it

**The goal of OSOS is accessible knowledge:** anyone, whatever their background, can find knowledge, understand it, check it and add to it. (Author, 2026-12-09: "goal is accessible knowledge, so we do R&D and try different ways, to make that happen, with great UX".)

Everything else is a **way**: an experiment toward that goal. A layer, a view or a project is kept because real people access and understand knowledge through it, not because it was built. Each way is written as a hypothesis with a measure. Until it has been measured with people, its status is "untested".

```
GOAL  Accessible knowledge: anyone can find it, understand it, check it and add to it
│
├─ W-1  Plain wiki with a reader setting ........ project: osos, explaining-propaganda
├─ W-2  Narrated video ......................... project: video-explanations
├─ W-3  Linear learning paths .................. project: osos (Basics path)
├─ W-4  Maps, goal trees and timelines ......... project: osos (Explorer)
├─ W-5  Argument views and open records ........ project: osos (records, finances)
├─ W-6  Deliberation ........................... ideas: osos/I-003, osos/I-012
├─ W-7  Translation (Farsi first) .............. paused by the author
├─ W-8  AI assistants (MCP, API) ............... project: osos (mcp)
├─ W-9  Open writing and review ................ project: collaborative-editor
└─ W-10 Proposals anyone can write ............. project: osos (guided form)
        each way → proposals and projects → deliverables → a measure → status
```

The scenes below are imagined. They describe what success would look like; none has been observed.

| Way | Hypothesis | Scene of success (imagined) | Measure | Stories | Status |
|---|---|---|---|---|---|
| W-1 Plain wiki with a reader setting | If P-1 gets a plain article first and can change length and difficulty on the same page, she understands the topic | A grandmother opens a link from her grandson, reads 300 plain words about propaganda on her phone, and at dinner explains why a slogan repeated a hundred times starts to feel true | D-001 comprehension: at least 80% of readers get 3 of 4 tasks right; P-2 changes the setting and back in 20 seconds | US-10, US-11, US-12 | untested; not built |
| W-2 Narrated video | If an explanation is also a short narrated video, people who do not read long text learn as much or more | A man who never reads articles listens to a 90-second video while cooking and answers 4 of 5 questions afterwards | Quiz before and after, compared with reading the same text (the `video-explanations` proposal, RQ1) | US-42, US-43 | untested; proposal |
| W-3 Linear learning paths | If knowledge is offered in order, from what you know to what you want to know, newcomers do not get lost | A 16-year-old with a school task follows "science → social science → propaganda", three short steps, and never meets a word that was not explained a step earlier | Task T18, and at least 4 of 5 finish the path unaided and can retell the last step | US-40, US-41, US-44, US-100, US-101 | untested; Basics path exists |
| W-4 Maps, goal trees and timelines | If people can see how ideas connect, what they serve and how they developed, they understand that knowledge is built and changes | A student drags a timeline and sees that "propaganda analysis" is ninety years old and that "computational propaganda" is a recent branch of it | Tasks T7, T8, T15 and T16 (section 6.1): at least 4 of 5 | US-50–US-56, US-102–US-105, US-108 | untested; map exists |
| W-5 Argument views and open records | If every claim shows its evidence, its objections and how it was decided, people can check instead of believe | A journalist on deadline opens a claim, sees the strongest objection and that it is still open, and quotes both | Tasks T5 and T17: P-8 names the evidence, the main objection and whether it was addressed, in 2 minutes | US-13, US-20, US-25, US-27, US-80, US-106, US-107 | untested; records exist |
| W-6 Deliberation | If people can react to short statements instead of arguing in threads, more of them take part and they find common ground | A nurse in Shiraz, under a pseudonym, agrees with four statements, disagrees with two, adds her own, and a week later sees it quoted in a decision | Takes part within 3 minutes; afterwards says "I was heard" and can say where to see the result | US-60–US-64 | untested; idea |
| W-7 Translation | If the same article exists in the reader's language at the same level, access does not depend on English | The grandmother reads the same article in Farsi; the page says plainly that the translation is an AI draft | The W-1 measure, repeated in Farsi | US-06 | untested; paused |
| W-8 AI assistants | If assistants can search and cite OSOS with version and review status, people reach it by asking in their own words | Someone asks their assistant "is there open research on propaganda around the Iran protests?" and gets the paper, a link, the version date and "draft, not yet reviewed" | T14: correct item, URL, version and status in 2 calls | US-90–US-95 | untested; `/mcp` not public |
| W-9 Open writing and review | If reviewing is as easy as commenting in Word and every change is kept, knowledge gets corrected in the open | A supervisor opens an emailed link between two meetings, comments on a paragraph in two minutes, and next week sees only what changed | T11; second visit shows changes only | US-30–US-35 | untested; editor being compared |
| W-10 Proposals anyone can write | If proposing takes three plain questions, people outside science add problems and ideas that researchers miss | A teacher writes "my pupils cannot tell an advert from news", presses send, and finds her idea on the map under media literacy | T10: sent in 10 minutes by someone with no research background | US-70–US-74, US-103 | untested; template only |

**Rules that follow from this framing:**

1. A way without a measure is not a way. Every project and proposal names the goal it serves and how it will be measured (section 8.3).
2. Ways compete. If two ways serve the same need (plain text or video; map or timeline), test both on the same task with the same personas and keep what works.
3. A way can fail. A failed hypothesis is recorded as a result with its data, not removed quietly.
4. The goal tree itself is shown on the site (the goal view, section 8.3), so anyone can see what OSOS is trying to do, what has been tried and what is still untested.

## 1. Method

### 1.1 How this was made

1. **Proto-personas.** Built in one pass from three inputs: the author's messages (who they name: "a grandma (low tech)", "my supervisor, and other academics", "normal people", "coders", "people's AI"), the layers in DESIGN.md section 1a, and the D-001 test-reader profiles (which rest on OECD PIAAC and a four-audience study; both still marked "not yet verified by a person" in D-001). No interviews, no analytics, no survey. NN/g calls this type "proto personas": made with no new research, often inaccurate, and useful only if treated as hypotheses to be tested [S2].
2. **Stories from the author's named flows.** Each story traces to a message in direction.md or a rule in DESIGN.md. Stories were not invented to fill a layer.
3. **Live-site walk-through.** Each journey in section 4 was walked against the live HTML and API to mark where it breaks. This is an expert review, not a user test.
4. **Design rules inherited.** DESIGN.md section 9 stands. Learning rules follow Mayer's multimedia principles [S4], as DESIGN.md already states.

### 1.2 How it will be validated

| Test | What it answers | How | Pass |
|---|---|---|---|
| 5-second test | Does the first screen say what this is? | Show a page for 5 seconds on the participant's own phone, hide it, ask: "What is this site for? What could you do here?" | At least 4 of 5 participants per persona name the purpose in their own words and one thing they can do |
| First-click test | Is the way in obvious? | Give a task, record only the first tap or click | At least 4 of 5 first clicks land on a correct path. A correct first click strongly predicts finishing the task (87% versus 46% in the figure usually cited) [S3] |
| Task-based usability test | Can people finish the core flows? | Think-aloud, own device, tasks from section 6.1, no help | At least 4 of 5 per persona finish each "Now" task without help and within the time target; no blocker hit by 2 or more participants |
| Comprehension check (from D-001) | Was the content understood? | After reading: find a fact, say it in your own words, use it to answer a question | At least 80% of readers get 3 of 4 right (the D-001 rule) |

- **Sample:** target 5 participants per persona; minimum 3 per persona when three or more personas are tested in a round. Five users find most usability problems in one group; with several distinct groups, about 3 per group is enough because findings overlap [S1].
- **Honest limit:** 4 of 5 is a go/no-go signal, not a measured success rate. Report counts ("4 of 5"), never percentages, and report levels of success in words (complete, with a minor problem, with a major problem, failed) [S5].
- **After each round:** update the personas (merge, split or drop), mark each tested story, and record the round as a record in Git. A persona that no real participant resembles is deleted.
- **Until the first round is done,** every page of this document and every UX claim on the site carries "not yet tested with people" (DESIGN.md rule 9.12).

### 1.3 Sources (each opened and checked on 2026-12-09)

| | Source | Used for |
|---|---|---|
| S1 | Nielsen, J. (2000). Why You Only Need to Test with 5 Users. Nielsen Norman Group. https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/ | Sample size; 3 per group with three or more groups |
| S2 | Laubheimer, P. (2020). 3 Persona Types: Lightweight, Qualitative, and Statistical. Nielsen Norman Group. https://www.nngroup.com/articles/persona-types/ | Proto-personas and their limits |
| S3 | Charlton, K. and Wang, A. (2019). Getting the first click right. HM Revenue & Customs blog. https://lifeathmrc.blog.gov.uk/2019/01/17/getting-the-first-click-right/ | First-click method. It reports the 87% / 46% figure from MeasuringU (https://measuringu.com/first-click/); that original page refused automated access, so the figure is checked only at second hand |
| S4 | Mayer, R. E. (2020). Multimedia Learning, 3rd edition. Cambridge University Press. https://doi.org/10.1017/9781316941355 | Learning design. Only the publisher's page was opened (it confirms the edition and "15 principles"); the individual principles named in DESIGN.md section 9 were not re-checked here |
| S5 | Nielsen, J. and Budiu, R. (2001, reviewed 2021). Success Rate: The Simplest Usability Metric. Nielsen Norman Group. https://www.nngroup.com/articles/success-rate-the-simplest-usability-metric/ | Reporting levels of success |
| S6 | W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. https://www.w3.org/TR/WCAG22/ | Accessibility checks in section 6.3. Criteria 1.1.1, 1.2.2, 1.4.3, 1.4.4, 1.4.10, 2.1.1, 2.4.1, 2.4.7 and 2.4.11 were confirmed in the fetched text; the others cited there are from memory of the standard and must be confirmed before this is quoted on the site |

| S7 | Center for Theory of Change. What is Theory of Change? https://www.theoryofchange.org/what-is-theory-of-change/ | The goal view (section 8.3): start from the long-term goal and work back to the conditions and activities that lead to it, so that progress toward the goal can be measured |
| S8 | Twardy, C. R. (2004). Argument maps improve critical thinking. Teaching Philosophy 27(2), 95–116. https://doi.org/10.5840/teachphil200427213 | The argument view (section 8.5). Checked only at second hand, through the reference list and summary at https://en.wikipedia.org/wiki/Argument_map, which also cites a 2007 meta-analysis (Álvarez Ortiz) reporting larger gains for courses built on argument mapping. Read the paper before quoting an effect |

Not cited: Cooper on personas; any source on timeline or swimlane design (none was verified, so section 8.4 rests on the author's direction and on testing, and says so). No source was verified, so no claim rests on it.

## 2. Personas

Nine proto-personas: eight people and one machine. **Primary** personas (the design must work for them first): P-1, P-3, P-5. If a design works for P-1 on a phone, it rarely fails the others; P-3 and P-5 are the people the author will share the platform with first.

| ID | Persona | Goal | Context and device | Knowledge | Frustrations | Success looks like | Main way in | D-001 profile |
|---|---|---|---|---|---|---|---|---|
| **P-1** | **Curious newcomer with low digital skill** ("the grandma"), 60+ | Understand something a relative sent her, for example "what is propaganda and why does it matter" | A link in a messaging app, opened on an older phone, large text size, slow connection. Reads Farsi or English | No science or technical background. Does not know "repository", "open source", "peer review" | Small text, menus that hide things, having to choose before reading, pages that open an "app", English-only jargon, anything that asks for an account | She can retell the main point to someone else and knows where to tap to read more | Wiki (article), then Education | P1 |
| **P-2** | **Student**, 15–18 | Get a topic for a school task fast, then go deeper if it is interesting | Phone, short sessions, arrives from search or a friend. Digitally fluent | School-level science; strong on apps, weak on academic reading | Walls of text, "boring" click-through explainers, being talked down to, no video | Finds a short version in under a minute, can switch to a harder version, can cite the page | Wiki with the reader setting, Education | P3 |
| **P-3** | **Non-technical social scientist** (author, reviewer, proposer) | Propose a project, review a draft, find related work | Laptop at work, some phone. Uses Word, Zotero, email | Expert in her field; no Git, no LaTeX, no command line | Git vocabulary, having to learn a tool to comment, forms that expect a budget before an idea, losing a draft | Submits an idea in 10 minutes; leaves comments on a paper without training; gets credit | Proposals, Collaborative writing | P6 |
| **P-4** | **Computational researcher** | Check and reuse: read the paper, see method, data and code, cite an exact version | Laptop, long sessions | Git, Python, LaTeX; knows the literature | Papers without data or code, dead links, no stable version to cite, simplified text with no path to the real thing | Reaches paper, method, data and code in two clicks; cites a version; clones the repository | Paper view, Git | P7 |
| **P-5** | **Supervisor reviewing the paper** | Read the current draft, see what changed since last time, comment and suggest edits | Laptop between meetings, 20–30 minutes; arrives from an emailed link | Expert in the field; uses Overleaf or Word comments; will not learn a new system | Re-reading unchanged text, creating accounts, comments that vanish, unclear "which version is this" | First comment placed within 2 minutes of opening the link; sees only what changed on the second visit | Collaborative writing, Paper view | P7 |
| **P-6** | **Citizen who wants to be heard** | Say what she thinks about an issue, see that it was counted, see where people agree | Phone, evenings; may be at risk if identified (Iran context), so needs a pseudonym | Lived experience of the issue; no academic vocabulary | Comment sections that turn into fights, speaking into a void, real-name requirements, expert-only forms | Takes part in 3 minutes without a real name; later sees what happened with her input | Deliberation, Exploration (map), Proposals | P4, P5 |
| **P-7** | **Developer or contributor** | Find why something was built the way it was, then fix or extend it | Desktop, terminal and browser | Git, web stack; new to this codebase and to open science | Decisions with no reason, design docs that disagree with the code, not knowing where the source of a page is | From a feature to its decision, its commit and its source file in under 2 minutes | Git, technical records | P7 |
| **P-8** | **Journalist or fact-checker** | Verify a claim: where it comes from, how it changed, who decided, what it cost, whether a person reviewed it | Laptop, on deadline; sceptical | Good reader; not a specialist; knows how to check sources | Unlabelled AI text, claims without sources, no dates, history that needs Git skills | Can quote a claim with its source, date, version and review status, and can see what changed | Wiki plus History, Records, Finances | P5 |
| **P-9** | **AI assistant** (machine, through MCP or the API) | Answer its user's question by finding the right item and citing it correctly | Tool calls; no screen; limited context window | Reads JSON and Markdown; knows nothing of the site's structure | Whole-file dumps, no stable IDs, no version or review status to quote, HTML-only content | Finds the item in 1–2 calls and returns title, stable URL, version and "AI draft, not reviewed" where true | Machines (`/api/`, MCP, `llms.txt`) | none |

Not yet a persona: a funder, a moderator, a translator, a child (D-001 P2; testing with children is deferred by D-001). Add them when their layer is built.

## 3. User stories

Story numbers are grouped by layer; gaps are intended. **Priority:** Now (next build cycle), Next, Later. **Status** is against the live site on 2026-12-09: exists, partial, missing.

### 3.1 Landing page and search (the connector)

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-01 | As P-1, I want the first screen of any page to say in plain words what I will get, so that I stay | First sentence is 20 words or fewer and says what the reader gets; status notices come after it and take at most 2 lines at 375 px; nothing must be chosen before content; passes the 5-second test | Now | partial: the "Testing phase" notice comes before the first sentence on every page |
| US-02 | As P-5, I want to find the paper quickly, so that I can start reviewing | From `/en/`: at most 2 clicks, or one search with the result in the top 3; the result is labelled "Paper (draft)"; done in 30 seconds | Now | partial: Home → Projects → Paper works; search is untested |
| US-03 | As any persona, I want one search for everything on every page, so that I do not need to know where things live | One search field in the same header on wiki pages and in the Explorer; it covers topics, articles, projects, proposals, records, claims and works; results grouped by kind with title, kind, status and one line; keyboard operable; empty results suggest what to try | Now | partial: two searches exist (page search on the wiki, "Search everything" in the Explorer) with different scopes |
| US-04 | As any persona, I want each search result to show its ways in, so that I can read it, see its history, see its connections or discuss it | Selecting the title opens the Read view; the row also offers History, Connections, Discuss and Suggest an edit, each only if it exists; no result leads only to the map | Now | missing: every Explorer result opens the map |
| US-05 | As P-1, I want a clear starting path on the landing page, so that I know where to begin | "Start with the basics" is the first action after the one-sentence description; the search field is visible without scrolling at 375 px; no more than 5 ways in | Now | partial: the basics card exists; no search field; 5 cards plus 2 links |
| US-06 | As P-1, I want the language to be a setting on the same page, so that I can read in Farsi | Language control next to the title; switching keeps the same page and scroll position; untranslated text is marked and falls back to English | Later | partial: `/fa/` exists; Farsi is paused by the author |

### 3.2 Wiki (read)

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-10 | As P-1, I want a plain article about a topic (for example propaganda), so that I understand it from the basics | Every level 1–2 topic in the graph has an article with its own URL; the plain version follows D-001 "easy" (about 15 words per sentence, at most 300 words, terms shown by example); it says what the thing is, why it matters and gives one example; it ends with a next step | Now | missing: topics exist only as map nodes; `topic/propaganda` links to `/explore/#/map?focus=topic/propaganda` |
| US-11 | As P-2, I want to change length and difficulty on the same article, so that I read at my level | The control in section 5.4: one control, plain by default, changes in place, remembered across articles and visits, never shown before content, offers only versions that exist | Now | missing |
| US-12 | As P-1, I want unfamiliar words explained where they appear, so that I do not get lost | The first use of a term is explained in the sentence or links to its topic article; tapping a marked term shows a one-sentence definition without leaving the page; the definition is reachable by keyboard | Next | partial: Basics pages define terms inline; no shared term definitions |
| US-13 | As P-8, I want every page to say who or what made it and whether a person reviewed it, so that I know how far to trust it | Model, prompt link, review status and history link on every page; "reviewed" appears only with a named reviewer and date | Now | exists (page footer) |
| US-14 | As P-1, I want every page to end with one next step, so that I am never at a dead end | The last element is a labelled link to the next thing; the label says where it goes | Now | partial: present on several pages; not checked everywhere |
| US-15 | As P-8, I want retired things gone from the current view but reachable by version, so that the present is clean and the past is checkable | Retired items are absent from navigation, search and the map by default; the Version selector shows them; a retired page opened by an old link says "retired on <date>, replaced by <link>" | Next | partial: `/en/projects/` still shows "Project #0", "Levels: 5 of 6" and the retired level grid; `/en/wlf-overview/` says "written for a curious 15-year-old" |
| US-16 | As P-1, I want pages that work on my phone with large text, so that I can read them | No horizontal scrolling at 375 px and at 320 px; readable at 200% text size; wide tables scroll inside their own box; touch targets at least 24 by 24 CSS px | Now | partial: not tested on a device |
| US-17 | As P-2, I want to go from a plain explanation to the exact part of the paper it summarises, so that I can go deeper | Each finding in an explainer links to the paper section it reports; the paper section links back to the plain explanation | Next | partial: explainer and paper link at page level only |

### 3.3 Git: history, versions, decisions

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-20 | As P-8, I want to see the history of any page without knowing Git, so that I can check what changed | "History" on every page, one click; a readable list on the site (date, one-line summary, who or which model), not only the Git interface; selecting a version shows the page as it was under a banner "Version of <date> · back to current" | Now | partial: every page links to the commit list on Forgejo; `versions.json` exists; no on-page list or selector |
| US-21 | As P-8, I want to compare two versions as changed words, so that I can see the difference without reading code | Pick two versions; added and removed text is marked in the rendered page; marks do not rely on colour alone | Next | partial: line diff in Forgejo only |
| US-22 | As P-4, I want the project's repository, data and code from the project page, so that I can reproduce the work | Repository link on the project page; the README says how to run it; data that cannot be published says why and what is available instead | Next | partial: repositories and a "Data & code" page exist; run instructions not checked |
| US-23 | As P-7, I want to go from a page to its source file in one click, so that I can fix it | The history link opens the file's history in the right repository; the file path is visible | Now | exists |
| US-24 | As P-4, I want to cite an exact version of a paper, so that my citation stays valid when the paper changes | "Cite this version" gives a citation with date, commit and a permanent URL; BibTeX can be copied; a PDF of that version can be downloaded | Next | missing: no PDF or cite link found on `/en/wlf-paper/` |
| US-25 | As P-8, I want to see how a decision was made, so that I can judge it | Each record has its own URL; the first screen shows the decision in one sentence, its status and date; then context, options, claims with evidence and counter-claims, how it was decided, consequences, status history and links; each claim has its own anchor | Now | partial: the content exists, but all records are anchors on one page (`/en/decisions/`, about 1.4 MB of HTML) |
| US-26 | As P-7, I want to find the technical decision behind a feature, so that I understand why it is built this way | A feature's page or record links the technical records that implement it; technical records are hidden by default and shown with one switch; each links to its commits; reachable in at most 3 clicks from the feature | Now | partial: `implements` links exist in the graph (4); technical records sit in a separate section of the same long page |
| US-27 | As P-8, I want to link to a single claim and see its evidence and counter-claims, so that I can quote it precisely | A claim ID such as `osos/D-001/C1` is a working link; the claim shows evidence, counter-claims and how they were addressed; later, how many researchers accept it | Next (consensus: Later) | partial: claim IDs are printed as text without anchors |

### 3.4 Collaborative writing and review

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-30 | As P-5, I want to open the draft from an emailed link and comment on a passage, so that I can review without learning a tool | The link opens the draft at the right place; select text, then comment; the first comment takes at most 3 steps after sign-in; no GitHub account and no Git words in the interface | Now | missing: the editor is still being compared (`osos/Q-002`) and is private |
| US-31 | As P-3, I want to write in an editor that feels like Overleaf or Word and saves into Git by itself, so that history is kept without effort | Every saved session becomes a commit with the author's name or pseudonym; nothing in the interface asks for a commit message, branch or merge; LaTeX and PDF export for a journal template | Now | missing |
| US-32 | As P-5, I want to see what changed since my last review, so that I do not re-read everything | "Changes since your last visit" marks changed passages; each of my earlier comments shows whether it was addressed and links to the change | Next | missing |
| US-33 | As P-5, I want to suggest an edit that the author can accept or reject, so that small fixes are quick | Suggestions appear as tracked changes; accepting creates a commit that credits the reviewer | Next | missing |
| US-34 | As P-3, I want my review credited under the name I choose, so that reviewing is worth doing | The paper lists reviewers with the chosen name or pseudonym; a solved problem is marked as such | Next | missing: the credit rule is a draft (`osos/Q-004`) |
| US-35 | As P-1 or P-8, I want to report an error or ask a question on any page without an account, so that I can be heard now | A "Report an error or ask a question" link on every page; two fields (what, optional contact); it records the page and version; the sender is told what happens next; messages go to a moderated queue and become records with credit | Now | missing: the footer says "Found an error? It can be corrected" but offers no way to do it |

### 3.5 Education

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-40 | As P-1, I want a short path from the basics, so that I understand what this place is before the details | Four steps (science, open science, open source, why both), about five minutes each; "step 2 of 4" and next and back links on each; no account | Now | exists: the Basics path; the step indicator is not checked |
| US-41 | As P-2, I want "Before you read" on a project or paper, so that I can catch up on what it assumes | At most 3 prerequisite links at the top, specific to the page (the WLF paper lists "What is propaganda", not only "What is science"); optional, never a gate | Now | partial: a generic "read the basics first" link exists; the propaganda prerequisite does not (see US-10) |
| US-42 | As P-1, I want a short narrated video at the top of an article, so that I can listen instead of read | About 6 minutes at most, with chapters, captions and a transcript; no autoplay; the article is complete without the video | Later | missing: the `video-explanations` project is a proposal |
| US-43 | As P-2, I want to check my understanding, so that I know whether I got it | 3 to 5 questions after an article; answers explained; no account; nothing stored | Later | missing |
| US-44 | As P-2, I want a learning path for a topic, so that I know what to read in which order | A topic article shows "learn this in order": prerequisites, this article, what comes next, built from `broader` and `depends-on` links; it lives on the article, not in a separate app | Next | missing |

### 3.6 Exploration: map, projects, status

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-50 | As P-6, I want the map to open on the big topics only, so that I am not overwhelmed | The first view shows disciplines and main topics (levels 1–2), no technical items and no works; every visible node has a readable label at 375 px; selecting a node opens what is inside it | Now | partial: levels, "Show technical" and "Show works" switches exist in the source; 43 level 1–2 nodes may be too many on a phone (test) |
| US-51 | As P-6, I want to follow a chain such as democracy → bug → digital democracy, so that I see how a problem and its answers connect | From a topic, the panel lists "Bugs that affect it"; from the bug, "Addressed by", with evidence; relations are named in plain words; each step is a URL; at most 3 clicks from Democracy to Digital democracy | Now | partial: the data (`bug/manipulation` and its links) and the panel sections exist; none of these items has an article |
| US-52 | As any persona, I want to watch the map change over time, so that I see ideas progress | A slider over versions with play and pause; added items highlighted and retired ones faded; each step shows its date, a one-line summary and its commit link; play respects reduced-motion settings and can be stepped by keyboard | Now | partial: slider, play, version list, added/removed counts and commit links exist in the source; highlighting not checked |
| US-53 | As P-3, I want to find projects and proposals by topic among 10,000, so that I find the few that matter to me | Topic tree with counts; search plus facets (topic, kind, status, needs help, funding, language); compact rows ranked by relevance and recent activity; no view lists everything; the URL carries the search state; with a synthetic set of 10,000 the first results appear within 1 second on a mid-range phone | Now | partial: search, topic tree, kind, status, cost and help filters and rows exist; no language facet or ranking by activity; all data loads as one file, which will not hold at that scale |
| US-54 | As P-4, I want to go from a cited work to every project that uses it, and back, so that I can follow the citation tree | A work's panel lists the projects, claims and bugs that cite it; a project lists its works; each work links to its DOI or source | Next | partial: 56 `cites` links exist; works are hidden by default |
| US-55 | As P-1, I want everything on the map also as a plain list, so that I can use it without the graph | A text list beside the graph with the same items and links; the whole map view works by keyboard and without WebGL; each item has a plain page | Now | partial: a "Details and list" panel and a no-JavaScript fallback exist; not tested |
| US-56 | As any persona, I want to go from an article to its place on the map and back, so that reading and exploring are one system | Every article, project and record page has "Connections" (opens the map focused on it); every map panel has "Read" when a page exists | Now | partial: "Show in map" exists on project and proposal pages only; map panels for topics, bugs, claims and case studies have nothing to read |
| US-57 | As P-7, I want my map filters remembered, so that I do not set them every time | The technical and works switches persist across visits; a "reset to default" control exists | Now | exists: stored in the browser; reset not checked |
| US-58 | As P-8, I want to see what is planned and what is being done now, so that I know the real state | A Status place in the main navigation; in progress, waiting and done; withheld notes are marked as withheld; it shows when it was last built | Now | partial: Status exists in the Explorer; `/en/status/` returns 404 and the header says "Roadmap" |

### 3.7 Deliberation

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-60 | As P-6, I want to react to short statements about an issue and add my own, so that my view counts without a fight | A discussion attached to a problem, idea, bug or question; agree, disagree or pass on one statement at a time; add a statement of limited length; no reply threads; a pseudonym is enough | Next | missing: idea stage (`osos/I-003`, `osos/I-012`) |
| US-61 | As P-6, I want to see what happened with my input, so that I know I was heard | Each statement or message shows a status: received, considered in <record>, outcome; the record that used it links back | Next | missing |
| US-62 | As P-6, I want to see where people agree, so that I know the common ground | After enough votes, a plain-words summary with counts: statements most agree on, statements that divide; the numbers are open data | Later | missing |
| US-63 | As P-6, I want an honest "not open yet" with another way to speak, so that I am not led to a dead end | Where a discussion will be, the page says "Discussion is not open yet" and offers the message form of US-35; no empty discussion pages in navigation | Now | missing |
| US-64 | As P-8, I want a decision to show the discussion it rests on, so that I can check that people were heard | A decision's "How it was decided" links the discussion, its participation numbers and its summary | Later | missing |

### 3.8 Proposals

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-70 | As P-6, I want to propose an idea by answering plain questions, so that I can take part without expertise | A guided form, one question per step, each with an example; only the first three questions (problem, why it matters, what to do) are required for an idea; "I don't know" is accepted; the draft is kept in the browser; a preview before sending; confirmation with an ID and what happens next; finished in 10 minutes | Now | partial: `/en/start-a-project/` has the eight questions as a table to copy; "Sending is not open yet" |
| US-71 | As P-3, I want to grow an idea into a proposal, so that it can be funded and started | Adds deliverables with measures, cost estimate, sources, risks and open questions; the form says in plain words what is still missing; sources can be added by DOI or URL | Next | missing as a form; three full proposals exist as pages |
| US-72 | As P-6, I want to attach my idea to a problem or topic by searching for it, so that it lands in the right place on the map | A search-and-pick step for "what is this about" and "what problem does it address"; no IDs to type; optional | Next | missing |
| US-73 | As P-3, I want to see good examples, so that I know what a proposal looks like | At least one example each of an idea, a proposal and a project, linked from the form; figures display correctly | Now | partial: three examples are linked; cost figures are garbled on `/en/start-a-project/` ("About 300 t o 300 to …") and `/en/explaining-propaganda/` because currency signs are read as formulas |
| US-74 | As P-3, I want to follow my proposal and be credited under the name I choose, so that I know where it stands | A stable URL; the status (idea, proposal, project) and its history are visible; the proposer's chosen name is shown | Next | missing |

### 3.9 Finances and transparency

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-80 | As P-8, I want to see what everything costs, per project and in total, so that I can check the transparency claim | A Finances page with totals per project, category and funder; every figure links to its ledger line in Git; unpaid time is labelled in-kind; date of the last entry | Now | missing: `/en/finances/` returns 404; the API has `finance: null` for projects |
| US-81 | As P-3, I want estimate and actual cost side by side on a project, so that I can judge a proposal | The project page shows estimated cost, spent so far and funder, with the same numbers as the Finances page | Next | partial: proposals carry estimates; no actuals |
| US-82 | As P-8, I want the ledger as a file, so that I can analyse it myself | CSV or JSON download; documented fields; the same data through the API | Later | missing |

### 3.10 Machines

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-90 | As P-9, I want to search across all kinds of item, so that I find what my user asked about in one call | A search tool that returns ID, title, kind, status, one-line summary and URL; at most 20 results per call; documented | Now | partial: an MCP server exists in the repository; `/mcp` returns 404 publicly |
| US-91 | As P-9, I want each item with its version and review status, so that I can cite it honestly | Every response carries the stable ID, canonical URL, commit, date, licence and `reviewed` (true or false, with by whom); AI-made content is labelled | Now | partial: API files carry one commit for the whole file; no per-item review status |
| US-92 | As P-9, I want an item's neighbours, so that I can explain how things connect | A tool that returns links by type and direction for one ID, with a depth limit | Next | partial: only the whole `graph.json` |
| US-93 | As P-9, I want `llms.txt` to match the site, so that I do not send people to retired pages | Generated at every build from the same data; no retired pages or labels; lists the API and MCP endpoints | Now | partial: it still lists "Project #0", "Project #1" and "How it works" |
| US-94 | As P-4, I want the API documented, so that I can build on it | One page with each endpoint, its fields and an example; stability stated | Next | partial: `/api/` responds; contents not reviewed |
| US-95 | As P-9, I want query endpoints instead of whole files, so that this still works with a million items | Search, item and neighbour endpoints with paging; whole-file downloads remain for small sets | Later | missing |

### 3.11 Views: linear paths, goals, idea progression, arguments, comparisons

These stories belong to section 8 (visualization strategy).

| ID | Story | Acceptance criteria | Priority | Status |
|---|---|---|---|---|
| US-100 | As P-1, I want the way from the basics to this topic as a short ordered list, so that I can read in order and know how far I am | "Path to this topic" at the top of a topic article: at most 5 steps, built from `broader` and prerequisite links, with the current step marked; each step is a link with a reading time; previous and next at the foot of every step; collapsed to one line when not wanted | Now | missing: only the fixed Basics path |
| US-101 | As P-6, I want a proposal to read as overview, then explanation, then details, so that I get the point before the budget | First screen: what is wanted and why, in at most 60 plain words, with status and cost in one line; then the explanation; then details (deliverables, costs, risks, sources) as sections that open; an outline shows all sections and where I am | Next | partial: proposals are complete but start with research-proposal structure; `/en/video-explanations/` runs to many screens before deliverables |
| US-102 | As P-8, I want to see the goal, the ways toward it, their proposals, deliverables and status in one view, so that I know what OSOS is trying to do and how far it is | A goal page for "Accessible knowledge" shows goal → ways → proposals and projects → deliverables, each with status and measure; "untested" and "not measured" are shown as such; each row opens its item; works as an indented list on a phone and by keyboard | Now | missing: no `goal` kind; `deliverables` is empty in the API |
| US-103 | As P-3, I want to add a way or a proposal under a goal, so that my idea is placed where it helps | "Propose another way" on a goal and "Propose something for this way" on a way open the guided form (US-70) with the link filled in | Next | missing |
| US-104 | As P-2, I want a timeline of how ideas on a topic developed, so that I see what came first, what was challenged and what replaced what | On a topic: dated events (introduced, challenged, revised, superseded, accepted) in lanes by school of thought; every event names its source work; selecting an event opens the claim; the same content exists as a dated list; it is labelled as curated, by whom, and whether a person reviewed it; clearly separate from "how OSOS changed" (the map's version play) | Now, for one showcase topic (propaganda) | missing: the map's play shows only OSOS's own commits |
| US-105 | As P-8, I want to see how accepted a claim is and how that changed over time, so that I know how certain the knowledge is | A consensus strip under a claim's lane: share of researchers who accept it, with the number asked, the date and the source; "not measured" where there is no data; never estimated by AI | Later | missing |
| US-106 | As P-8, I want a claim with its reasons, objections and replies as a tree, so that I can judge the argument | Claim at the top; "because" (evidence, with source), "but" (objection), "however" (reply) nested under what they answer; each objection shows open or addressed; every node has a link; on a phone it is an indented list | Next | partial: claims in decisions list evidence and counter-claims as text; `supports` and `contradicts` links exist in the graph |
| US-107 | As P-7, I want the options of a decision side by side on the same criteria, so that I can see why one was chosen | In a decision, "Options considered" is a table: one row per option, columns for and against and the criteria used; the chosen option is marked in words; on a phone, one block per option in the same order | Next | partial: options are a bullet list |
| US-108 | As any persona, I want to switch between the views of the same item without losing my place, so that I can read it, see its timeline or see its connections | A "View as" control lists only the views that exist for this item; switching keeps the same item in focus and puts the view in the URL; the default view follows section 8.2 | Now | missing |

Total: 70 stories. Now: 38. Next: 24. Later: 8.

## 4. Key user journeys

Each journey lists the intended steps and where the live site breaks today. "Break" means the person cannot continue without outside help.

### J1. P-1 reaches "what is propaganda and why it matters" from a shared link

Stories: US-01, US-10, US-11, US-12, US-14, US-16, US-41.

| Step | Intended | Today |
|---|---|---|
| 1 | Her grandchild shares a link to the propaganda article in a messaging app | **Break.** There is no article to share. The topic's only URL is `/explore/#/map?focus=topic/propaganda`, a graph application |
| 2 | The page opens on her phone: title, one plain sentence, then the plain article. No choice to make | The nearest pages are `/en/wlf-explainer/` (its first section explains propaganda, but the page is about one study) and `/en/explaining-propaganda/` (a project proposal about writing such an explanation, not the explanation) |
| 3 | She reads about 300 words: what it is, one everyday example, why it matters | On every page the "Testing phase" notice comes before the content |
| 4 | An unfamiliar word is explained when she taps it | Not built |
| 5 | At the end: "Next: how to recognise it" and "This matters for democracy" | Not built |
| 6 | She tells someone what propaganda is (the success measure) | Cannot be reached |

Fix first: write the topic articles for the showcase chain (US-10), with the one-line status notice after the first sentence (US-01).

### J2. P-5 reviews the WLF paper

Stories: US-02, US-24, US-30, US-32, US-33, US-34.

| Step | Intended | Today |
|---|---|---|
| 1 | The author emails a link to the draft | Works as a reading link: `/en/wlf-paper/` |
| 2 | The paper opens with its status, version and date, and "what changed since the last version" | Partial. The status note is there. No version label, no change summary. The project page above it still reads "Project #1" and its explainer is "written for a curious 15-year-old", both retired concepts |
| 3 | He reads it as one document or as a PDF | Partial. Eight separate chapter pages; figure and table numbers restart on each page; no PDF found |
| 4 | He selects a passage and comments | **Break.** No public editor (`osos/Q-002`); `/en/contribute/` and the banner say ways to contribute "will open soon" |
| 5 | The author answers and revises; each change is a commit | Works for the author only, in Git |
| 6 | On his second visit he sees only what changed and which comments were addressed | **Break.** Only the raw commit list on Forgejo |
| 7 | He is credited as reviewer under the name he chooses | Not built |

Fix first: decide `osos/Q-002` with this journey as the test (first comment within 2 minutes of opening the link, no Git words). Until then, give the paper a single-page view, a PDF and a version line, and route comments through US-35.

### J3. P-3 proposes a project

Stories: US-03, US-53, US-70, US-71, US-72, US-73, US-74.

| Step | Intended | Today |
|---|---|---|
| 1 | From the landing page she selects "Propose an idea" | Partial. Not on the landing page; reached through Projects → "Start a project", or About |
| 2 | First she checks whether it exists: she searches her topic and sees related projects and proposals | Partial. Works in the Explorer ("Find projects"); there is no link from the proposal page to that search |
| 3 | She answers three plain questions, each with an example | Partial. Eight questions in a table to copy; the example cost is garbled |
| 4 | She attaches it to a topic by searching | Not built |
| 5 | She previews and sends, and gets an ID, a link and "what happens next" | **Break.** "Sending is not open yet. There are no accounts and no form yet"; no address or other channel is given to someone who does not know the author |
| 6 | Later she adds deliverables, costs and sources to make it a proposal | Not built as a flow; good examples exist |
| 7 | It appears on the map under its topic, with her chosen name | Done by hand by the author |

Fix first: a no-account message form into a moderated queue (US-35) so step 5 has an end, then the guided form (US-70).

### J4. P-6 follows democracy → bug → digital democracy and joins a discussion

Stories: US-50, US-51, US-55, US-56, US-60, US-61, US-63.

| Step | Intended | Today |
|---|---|---|
| 1 | She opens the map from the landing page and sees a few big topics | Partial. `/explore/#/map` opens on levels 1–2 (43 nodes in the data); legibility on a phone is untested |
| 2 | She selects Democracy: a short definition and "Bugs that affect it" | Partial. The panel has the definition and that section. No article to read |
| 3 | She opens the bug "People can be manipulated: propaganda works": what it is, the evidence | Partial. The node, 2 supporting claims and 2 cited works exist. No page; the bug's only URL is the map |
| 4 | "Addressed by": digital democracy, deliberative polling, civic education, prebunking, and the project Explaining propaganda | Works in the data and the panel |
| 5 | She opens Digital democracy and reads the Taiwan case study | Partial. `case/vtaiwan` exists as a node only |
| 6 | She selects "Discuss" on the bug | **Break.** No deliberation layer, and no "not open yet" with another way to speak |
| 7 | She reacts to statements under a pseudonym and adds one | Not built |
| 8 | Later she sees what happened with her input | Not built |

Fix first: pages for the chain's items (US-10, US-56), then the honest "Discussion is not open yet" with the message form (US-63).

### J5. P-7 finds the technical decision behind a feature

Example: "Why is the map built with Sigma.js, and why is it a separate app?" Stories: US-03, US-23, US-25, US-26, US-57.

| Step | Intended | Today |
|---|---|---|
| 1 | On the map he selects "Records about this page", or searches "map" | Partial. No "records about this page" on wiki pages or in the Explorer header; the Explorer search finds records |
| 2 | He sees the feature record (the Explorer) with "implemented by" technical records | Partial. `implements` links exist; technical items need the "Show technical" switch, which is correct behaviour |
| 3 | He opens the decision: the one-sentence decision, options and reasons | Partial. "Open full record" leads into `/en/decisions/#d-0xx`, one very long page (about 1.4 MB of HTML) that is slow on a phone and hard to scan |
| 4 | He follows "implementing commits" to the code | Works: records link to commit searches on Forgejo |
| 5 | He opens the design document section | Works: linked in the sidebar footer |

Fix first: one URL per record with the decision sentence on the first screen (US-25); "Records about this" in the ways-in bar (section 5.2).

### J6. Someone watches the idea map evolve

Stories: US-15, US-20, US-52.

| Step | Intended | Today |
|---|---|---|
| 1 | From the landing page: "Watch how the ideas grew" | **Break in discovery.** The landing page links to the map but nothing mentions the timeline |
| 2 | The map opens with a timeline: slider, play, current date | Partial. Present in the Explorer source; not confirmed on the live build |
| 3 | Play: each step shows the date, a plain summary of what was added or retired, and highlights it | Partial. Steps show the commit subject (written for developers, cut at 48 characters in the list) and +/− counts |
| 4 | She pauses, selects a highlighted item and reads it as it was then | Partial. Items open; "as it was then" needs versioned pages (US-20) |
| 5 | She shares the link; it opens at the same version | Needs checking: the version must be in the URL |

Fix first: plain-words step summaries (from the records changed in that commit, not the commit subject), version in the URL, and a landing-page entry.

### J7. P-9 finds and cites something for its user

Stories: US-90, US-91, US-93.

| Step | Intended | Today |
|---|---|---|
| 1 | The user asks their assistant "what does OSOS say about propaganda on Persian Twitter?" | |
| 2 | The assistant reads `llms.txt` or connects to MCP | Partial. `llms.txt` works but lists retired labels; `/mcp` returns 404 |
| 3 | It searches "propaganda" and gets the paper, the topic and the bug, with IDs | Partial. Only by downloading `graph.json` (about 140 KB now; this does not scale) |
| 4 | It fetches the item with its version and review status | Partial. No per-item version or review status in the API |
| 5 | It answers with a link, the version date and "AI draft, not yet reviewed by a person" | At risk: without the status in the data, an assistant will present drafts as findings |

## 5. Information architecture and navigation model

### 5.1 Places and items

A **place** is somewhere you go to do one kind of thing. Places are few, fixed and in the navigation. An **item** is one piece of knowledge. Items are many, never in the navigation, and found by search, topic or connection.

| Places (in navigation) | Purpose |
|---|---|
| Home | Say what OSOS is for; search everything; enter by need (section 10) |
| Start here | The Basics path, then pick a topic |
| Explore | What is here and how it connects: one result set as list or map, with topic tree and facets (projects, proposals, topics, records) |
| Progress | The goal, the ways toward it, what is being done now, what it costs (merges Roadmap, Status, Finances) |
| Records | How things were decided and what is open: questions, problems, ideas, decisions |
| Take part | Report an error, ask, propose an idea, review, write, fix; who decides; code of conduct |

A short About lives in the footer. The reasoning for five places is in section 9.4.

| Items (found, not listed) | Examples |
|---|---|
| Topic article | Propaganda, Democracy |
| Project, proposal | `wlf-propaganda`, `proposal/wlf-labelling` |
| Record | `osos/D-014` |
| Claim, bug, case study | `osos/D-001/C1`, `bug/manipulation`, `case/vtaiwan` |
| Work, paper | `work/jowett2018propaganda`; the WLF paper |

Method pages ("how it works", levels, translations, provenance) are neither: they are records, linked inline (DESIGN.md section 7).

### 5.2 One identity, several views

Every item has one ID and one canonical page. The other layers are **views of that item**, not other places.

| View | Label in the interface | Proposed URL | Shown when |
|---|---|---|---|
| Read (wiki) | the page itself | `/en/<id>/`, for example `/en/topic/propaganda/`, `/en/osos/D-014/`, `/en/wlf-propaganda/` | always; this is the canonical URL |
| Learn (education) | "Learn this" | a section on the same page: prerequisites, video, order | a path or video exists |
| Connections (exploration) | "Connections" | `/explore/map?focus=<id>` | the item is in the graph |
| History (Git) | "History" | `/en/<id>/history/`, and `?version=<commit>` on the page | always |
| Discuss (deliberation) | "Discuss" | a section or `/en/<id>/discuss/` | a discussion exists, or "not open yet" with the message form |
| Suggest an edit (writing) | "Suggest an edit" | the editor opened on this item | the editor is open to the person |
| Paper | "Paper", "PDF", "Cite" | on academic items | the item is a paper |
| Data (machines) | "Data" (in the page footer) | `/api/item/<id>.json` | always |

**The ways-in bar.** One row under the title of every item page, in this order: Read · Learn this · Connections · History · Discuss · Suggest an edit. It is the same row that appears in search results and in the map panel. A view that does not exist is not shown (DESIGN.md rule 9.11); the exception is Discuss, which says "not open yet" because being heard is a promise the site makes. This bar replaces "project tabs" in the DESIGN.md page bar.

**Page bar, complete:** breadcrumb by topic (Science › Social sciences › Propaganda) · ways-in bar · Reading setting · Language · Version.

### 5.3 Landing page and global search

The landing page is the connector: it states the goal, offers one search across all layers and lets people enter by need. Its sections, order and wireframes are in section 10.

**Search behaviour.** Results appear as you type, grouped by kind in a fixed order (topics, articles and papers, projects and proposals, records, claims, works). Each row: title, kind, status, one line, and the ways-in links. Enter on a row opens Read. A full results page adds facets (kind, topic, status, needs help, funding, language) and carries its state in the URL. The same search runs in the wiki header and the Explorer header, on the same index (the API that also serves MCP).

**Header (same on every page, including the views that are the Explorer today):** OSOS · Search · Start here · Explore · Progress · Records · Take part. At 375 px: OSOS, search, menu.

### 5.4 The reader setting: length and difficulty on the same article

This must not repeat the rejected level tabs. The difference: tabs were a choice across the top of the content that the reader had to click through; this is a **setting**, like language or text size, that most readers never touch.

**Control.** One button in the page bar, next to Language: **"Reading: Plain"**. It opens a small panel with two groups of radio buttons:

| Group | Options | Maps to |
|---|---|---|
| Difficulty | Plain (default) · Standard · Detailed · Expert | `levels.yml`: easy, standard, informed, expert |
| Length | Short · Full (default) | Short is the article's lead (at most about 100 words) plus its key points; Full is the whole article at the chosen difficulty |

The "research" level in `levels.yml` is not a difficulty. It is the Paper view in the ways-in bar.

**Rules.**

1. **Never a gate.** The plain, full article is on the page before any interaction. The control sits in the page bar, not between the title and the text.
2. **Same page, same place.** Choosing an option replaces the article text in place. The page does not reload, the URL path stays the same, and the reader stays at the same heading (difficulty versions share headings wherever possible). Focus stays on the control; a live region announces "Now showing: Standard, full".
3. **Remembered.** The choice is kept in the browser (no account) and applied to every article and visit. A "Reset to plain" link is in the panel.
4. **Shareable.** The state can be put in the URL (`?reading=standard&length=short`). A link with a state shows that state for this view only, does not overwrite the visitor's own setting, and says so: "Shown at Standard because the link asked for it · use my setting (Plain)".
5. **Only what exists.** Options with no written version are not offered. If the remembered difficulty does not exist for an article, the nearest simpler one is shown with one line: "This article has no Expert version yet. Showing Detailed." One article with only a plain version shows no Difficulty group at all.
6. **Go deeper in the text.** At the end of a section: "More detail on this" switches that article one step up, in place. At the end of the article: "Read the paper". This is the path most readers will use; the button is for people who want to set it once.
7. **Works without JavaScript.** Each difficulty is also a plain link to a server-built variant of the same page, so the control degrades to links.
8. **Accessible.** A real button with `aria-expanded`; radio groups with visible labels; operable by keyboard; closes on Escape and returns focus; targets at least 24 by 24 CSS px; the current setting is text, not only colour; in Farsi the panel mirrors.
9. **Honest.** Each version carries its own provenance and review status. A version made by AI and not reviewed says so.
10. **One source.** All versions of an article live in one file or folder in Git under one ID, so history, connections and discussion belong to the article, not to a version.

**Test for this control (section 6):** P-2 switches to a harder version and back in under 20 seconds; P-1 reads the plain article without touching or noticing the control.

### 5.5 Finding at scale

Three routes, as in DESIGN.md section 7, each with its component: by topic (topic tree with counts, and the topic article's "In this topic" list of 10 rows, then "see all" into search); by search with facets (compact rows, paged); by connection (the Connections view). No page renders more than about 50 rows at once. Counts replace lists everywhere ("214 projects in this topic").

### 5.6 Conflicts with DESIGN.md, with proposed changes

| # | DESIGN.md says | Problem | Proposed change |
|---|---|---|---|
| C1 | Section 6: "three views: Read, Source and history, Paper" | Section 1a names six ways in; the two disagree | Replace section 6 with the view table in 5.2 |
| C2 | Section 6, visual pages: Projects is "one card per project"; the landing page shows "a small clickable graph of how the projects connect" | Contradicts section 7 ("found, not listed"; cards do not scale) and the author's rejection of card grids | Delete both lines; point to section 7 and to 5.3 here |
| C3 | Section 5: "static clickable SVG (Graphviz)" | Rejected by the author (`osos/P-007`); section 6a supersedes it | Remove; keep "a text list carries the same links" |
| C4 | Section 6a: a separate app with its own header and "Back to OSOS"; rule 9.6: "One navigation system; no separate apps" | The Explorer feels like a second site, the same mistake as the Learn view | The Explorer may stay a separate codebase, but it uses the same header, search and ways-in bar. Two codebases, one navigation |
| C5 | Section 6a: deep links `/explore/map?focus=…`; live: `/explore/#/map?focus=…` | Two formats; hash URLs are invisible to the server and awkward for sharing and for the API | Choose the path form, or change DESIGN.md to the hash form; keep the other working as a redirect |
| C6 | Section 7 header: "Basics · Projects · Idea map · Status · Decisions · About · Source code"; live: "Basics · Projects · Ideas & decisions · Explore · Roadmap · About · فارسی · Source code" | Neither has search, which section 1a requires. "Source code" is a view of an item, not a place. "Explore" hides the map | Header as in 5.3: Start here · Explore · Progress · Records · Take part, with search. Source code moves to History on every page and to the footer. Language moves to the page bar, as DESIGN.md already says |
| C7 | Section 7 and rule 9.7: at most two clicks from home to "every project" | Impossible with 10,000 projects | "At most two clicks to every place. Any item: one search and one click, or at most three clicks through its topic" |
| C8 | Section 4: record IDs, but no URL per record | One identity needs one address; all records share one page | Add the URL scheme of 5.2 to section 4 |
| C9 | Section 5a: topics are graph nodes | A topic with no article cannot be read, shared or learned (J1, J4) | "Every level 1–2 topic, bug and case study has an article page; the map panel shows its first paragraph" |
| C10 | Rule 9.9: 375 px | WCAG 2.2 reflow (1.4.10) is measured at 320 px | Test at 375 px and 320 px |
| C11 | Section 1a: Education is a layer with "learning paths and narrated videos" | Read as a place, it invites a second Learn app | State that Education is a view on the article (5.2), plus the Basics path; never a separate app |
| C12 | Section 14 asks: "How can people be heard and propose ideas while sign-up is closed?" | Blocks J3 and J4 | Answer: the no-account message form into a moderated queue (US-35), recorded as a decision |
| C13 | `levels.yml` comments refer to "explainer tabs and Learn level labels" | Both are retired | Update the comment; keep the levels as writing rules and as the Difficulty options |
| C14 | Section 1: OSOS "implements all five schools"; no single stated goal | The author has now named the goal: accessible knowledge, with everything else a way toward it | Open section 1 with the goal; present the five schools and the layers as ways (section 0 here) |
| C15 | Sections 4 and 5a: node kinds and link types have no `goal` | The goal view cannot be built | Add kind `goal` (something wanted, with a measure) and kind `way` (a hypothesis toward a goal, with a measure and a status: untested, testing, supported, not supported); add link type `serves` (way, proposal or project → goal or way). Section 3: every project and proposal names what it serves |
| C16 | Section 5a "Watch ideas progress": a slider over versions | It shows how OSOS's own records changed (commits), not how scientific ideas on a topic developed. The author: "current graph play doesn't do that" | Rename the existing feature "How OSOS changed". Add the idea-progression timeline (section 8.4) with its data: dated events on claims and works |
| C17 | Sections 5 and 6a treat the network map as the visualization | One view cannot serve every need; the author asks for linear and other views, "the best possible for our goal" | Add a "Views" rule: each need has a best view (section 8.1); the network map is the default only for exploring connections; every view has a list form |
| C18 | Section 3: deliverables are required on every project | The API returns `deliverables: []`, so the goal view has nothing to show | Put deliverables in the data: title, measure, target, current value, due date, status, evidence link |
| C19 | Section 7: header and sidebar list Projects, Idea map, Status, Decisions, About with six sub-pages | Places are named after layers and documents, and several answer the same question ("where are we": Roadmap, Status, Finances) | Five places named after needs (section 9.4); Roadmap, Status and Finances merge into Progress; Start a project, Contribute and Code of conduct merge into Take part |
| C20 | Section 7: a sidebar on every page | On item pages a sidebar of site sections competes with content that is found, not listed, and is hidden on phones anyway | No site sidebar on item pages: header, search, breadcrumb (the topic path) and the page's own outline (section 9.3) |
| C21 | Section 12 and 6a assume MyST for the site and a separate Explorer | The reading layer may be better served by a purpose-built reader, with MyST kept for papers | Decide through [platform-options.md](platform-options.md); until then UX.md section 12 steps M1–M4 work on the current stack |

## 6. UX acceptance checks for releases

### 6.1 Core tasks

Run on the participant's own phone unless marked. Time targets are starting values; recalibrate after the first round. "Clicks" counts taps from the start page, with search counted as one.

| # | Task as said to the participant | Persona | Start | Success | Time | Clicks |
|---|---|---|---|---|---|---|
| T1 | "What is this site? What can you do here?" (5-second test) | all | `/en/` | Names the purpose and one action | 5 s view | none |
| T2 | "Find the research paper about propaganda on Twitter" | P-4, P-5 | `/en/` | Paper page open | 30 s | 2 |
| T3 | "A friend sent you this. What is propaganda, and why does it matter?" | P-1, P-2 | the propaganda article | Retells both points correctly | 3 min | 0 |
| T4 | "Make this article shorter or harder, then put it back" | P-2 | an article | Both changes made | 20 s each | 2 |
| T5 | "Find out why the levels of explanation were chosen and who decided" | P-8 | `/en/` | Names the decision, one reason and who decided | 2 min | 3 |
| T6 | "What did this page say before its last change?" | P-8 | any article | Earlier version or difference on screen | 1 min | 2 |
| T7 | "Democracy has a weakness listed here. Find it, and one thing that addresses it" | P-6 | `/en/` | Names the bug and one answer | 2 min | 4 |
| T8 | "Show how the ideas here grew over time" | any | the map | Timeline playing | 30 s | 2 |
| T9 | "Find a project about democracy that needs help" | P-3 | `/en/` | A matching row open | 1 min | 3 |
| T10 | "You have an idea for a study. Send it" | P-3, P-6 | `/en/` | Idea submitted, confirmation seen | 10 min | 2 to reach the form |
| T11 | "Comment on the second paragraph of the introduction" (laptop) | P-5 | emailed link | Comment saved | 2 min from opening | 3 after sign-in |
| T12 | "How much has this project cost so far, and who paid?" | P-8 | `/en/` | States total and funder | 1 min | 3 |
| T13 | "You disagree with something here. Make your view count" | P-6 | a bug or idea page | Statement or message sent, next step understood | 3 min | 2 |
| T15 | "What is OSOS trying to achieve? Name one thing it is trying that has not been tested yet" | P-8, P-6 | `/en/` | Names the goal and one untested way | 1 min | 2 |
| T16 | "Which idea about propaganda came first, and what came later that built on it or replaced it?" | P-2 | the propaganda article | Correct order of two events, with one relation | 2 min | 2 |
| T17 | "What is the strongest objection to this claim, and has it been answered?" | P-8 | a claim page | Names the objection and its status | 2 min | 1 |
| T18 | "Read from the very basics up to this topic. How many steps is it, and where are you?" | P-1 | a topic article | Finds the path and the current step | 1 min | 1 |
| T14 | Machine: "find and cite OSOS's paper on propaganda" (scripted) | P-9 | MCP or API | Correct item, URL, version and review status returned | 2 calls | not applicable |

### 6.2 Release gate

A release that changes navigation, the landing page, search, an item page template or the Explorer passes when:

| Check | Target | How |
|---|---|---|
| Task success | Each "Now" task affected by the change: at least 4 of 5 participants per relevant persona, unaided, within the time target (minimum 3 of 3 when only three were tested) | 6.4 |
| First click | At least 4 of 5 correct per task | 6.4 |
| 5-second test | At least 4 of 5 on the landing page and one item page | 6.4 |
| Repeated blocker | No blocker hit by 2 or more participants left open | Notes |
| Click limits | Every place within 2 clicks of home; zero broken links | `tools/click-test.py` |
| Mobile | No horizontal scrolling at 375 px and 320 px on the landing page, an article, a record, the search results, the map and Projects | Device or emulator |
| Page weight | No item page over 300 KB of HTML; first content within 3 seconds on a mid-range phone on a slow connection | Browser tools. `/en/decisions/` fails today |
| Plain language | The plain version of each new or changed article meets D-001 "easy" | `tools/ux-lint.py`, then a person |
| Honest status | No retired label, placeholder or "soon" item in navigation; every page shows provenance and review status | Lint and spot check |
| Machines | T14 passes; `llms.txt` has no retired entry | Script |
| Not yet tested | If no people were tested for this release, the release note says "not yet tested with people" and lists which checks were simulated | Release note |

### 6.3 Accessibility basics (WCAG 2.2 AA) [S6]

| Check | Criterion |
|---|---|
| Everything works by keyboard, including search, the reader setting, the map list and the timeline | 2.1.1 |
| Focus is always visible and not hidden behind sticky bars | 2.4.7, 2.4.11 |
| A skip link reaches the content | 2.4.1 |
| Text contrast at least 4.5:1 (3:1 for large text) | 1.4.3 |
| Readable at 200% text size; reflows at 320 px | 1.4.4, 1.4.10 |
| Images that teach have alt text; decorative images do not exist (DESIGN.md rule 9.4) | 1.1.1 |
| Video has captions and a transcript | 1.2.2 |
| Targets at least 24 by 24 CSS px | 2.5.8 |
| The map never needs dragging: everything can be done by selecting and with the list | 2.5.7 |
| Page language is set; Farsi passages inside English pages are marked and right-to-left | 3.1.1, 3.1.2 |
| Custom controls expose name, role and state | 4.1.2 |
| Status and kind are never shown by colour alone | 1.4.1 |
| Sign-in, when it opens, needs no puzzle or memorised code | 3.3.8 |
| Motion on the map and timeline stops when the system asks for reduced motion | good practice; 2.3.3 is AAA |

Automated tools find only part of this. Each release: one keyboard-only pass and one screen-reader pass of T2, T5 and T7.

**Both languages (later, when Farsi resumes):** repeat T1, T3 and T7 in Farsi with Farsi readers; check right-to-left layout of the page bar, the reader-setting panel and the map panel; untranslated text is marked. The D-001 limit applies: there is no PIAAC reference for Farsi.

### 6.4 A lightweight way to run this now, with the author's friends

Round 0 is a pilot to find the worst problems, not a validation.

1. **Who.** One or two friends per primary persona first (P-1: an older relative with a phone; P-3: a social scientist; P-5: the supervisor, when the review path exists), then P-2, P-6 and P-8. People who have not seen the site. Aim for 5 per persona over several rounds; 3 per persona is enough to act on [S1].
2. **Session, 25 minutes,** in person or on a video call with their phone screen shared. Say: "We are testing the site, not you. Please think aloud. I will not help." Ask for consent; record no names and no video; notes only.
3. **Order.** T1 (5 seconds). Then three first-click questions on screenshots ("Where would you tap to …?"). Then three or four tasks from 6.1 that fit the persona. Then: "What was hardest? What did you expect that was not there?"
4. **What to write down per task.** Persona, device, first click (right or wrong), result (complete, minor problem, major problem, failed), time, one quote, where they got stuck.
5. **Where it goes.** One Markdown file per round in Git (`docs/ux-tests/<date>.md`), pseudonymous ("P-1 participant A"), passed through the privacy gate. Each blocker becomes a problem record linked to its story.
6. **Then.** Fix every blocker that 2 or more people hit, re-run those tasks with new people, and update sections 2 and 3 of this document.
7. **Before friends are available,** an AI-simulated walk-through may be run against the same tasks, labelled "simulated, not tested with people". It does not count toward the gate.

## 7. Top 10 gaps to fix next

Ordered by how many core journeys they unblock and by what the author wants to do first (share with the supervisor and other academics). The build order that closes them step by step is in section 12.

| # | Gap | Evidence today | Stories | Step |
|---|---|---|---|---|
| 1 | **Most items have no page of their own.** Topics, bugs, claims and case studies cannot be read or shared; records share one page. Give every item one URL and write plain articles for the showcase chain first (propaganda, democracy, the manipulation bug, digital democracy, vTaiwan) | `topic/propaganda` and `bug/manipulation` resolve only to the map; `/en/decisions/` is one page of about 1.4 MB | US-10, US-25, US-26, US-27, US-51, US-56 | M2 |
| 2 | **No single search, no shared navigation, and a landing page that names layers instead of needs.** | Two searches; Explorer results open only the map; the Explorer has its own header; no search field on `/en/` | US-02, US-03, US-04, US-05 | M3 |
| 3 | **Retired concepts are still live,** which costs credibility on first contact: project numbers, the levels grid, "curious 15-year-old", garbled costs, stale `llms.txt`, the testing notice above every first sentence | `/en/projects/`, `/en/wlf-overview/`, `/en/start-a-project/`, `/en/explaining-propaganda/`, `/llms.txt` | US-01, US-15, US-73, US-93 | M1 |
| 4 | **The supervisor cannot review.** No way to comment, no single-page paper, PDF, version or change view | No public editor (`osos/Q-002`); eight chapter pages | US-24, US-30, US-31, US-32, US-33 | M5 |
| 5 | **No way to be heard.** Nothing can be sent: no error report, no question, no idea, no discussion, only "soon" | "Sending is not open yet"; "Found an error?" has no action | US-35, US-63, US-70 | M4 |
| 6 | **The goal is not visible and progress is scattered.** No goal or way items, no deliverables in the data, no costs; Roadmap, Status and Finances are three places, two of them 404 | `deliverables: []`, `finance: null`; `/en/status/`, `/en/finances/` | US-58, US-80, US-81, US-102 | M6 |
| 7 | **No linear way through knowledge and no reader setting.** Only the fixed Basics path; one difficulty per page; proposals bury the point | Named by the author as core to the wiki layer; not built | US-11, US-12, US-100, US-101 | M7 |
| 8 | **Only one kind of picture.** The network map is used for everything; there is no view of how ideas on a topic developed, of an argument, or of options side by side; the map's play is mistaken for idea progress | Author: "current graph play doesn't do that" | US-104, US-106, US-107, US-108 | M8 |
| 9 | **History needs Git skills.** No on-page version list, selector, readable difference or "cite this version" | Only links to Forgejo commit lists | US-15, US-20, US-21, US-24 | M9, M5 |
| 10 | **Not ready for scale or machines, and nothing is tested with people.** Whole-file API, MCP not public, all data loaded at once; zero user tests | `/mcp` is 404; one `graph.json`; no test round | US-53, US-90, US-91, US-95, section 6.4 | M0, M10 |

## 8. Visualization strategy

The network map is one view among several. Each need has a view that fits it best; the author asked for "linear ways and other ways of visualizations … the best possible for our goal". Every view below is a way toward the goal (W-3, W-4, W-5) and is kept only if it passes its task in section 6.1.

### 8.1 Which view for which need

| Need | Best view | Why this view | Evidence |
|---|---|---|---|
| "Teach me this from the start" | **Linear path** (8.2) | Understanding has an order. A network offers every direction at once, which is the wrong thing for a newcomer | Mayer's pre-training and segmenting principles, as named in DESIGN.md section 9 [S4]; principles not re-checked here |
| "What is this proposal, in short?" | **Linear: overview → explanation → details** (8.2) | The point first, the budget last | DESIGN.md rule 9.1; to be tested (T10) |
| "What is OSOS trying to achieve, and how far is it?" | **Goal view** (8.3) | A goal, the ways toward it and their results form a tree with a direction, not a web | Theory of change: start from the long-term goal and work back to the conditions and activities that lead to it, so that progress can be measured [S7] |
| "How did ideas on this topic develop?" | **Idea-progression timeline** (8.4) | Order in time and replacement of one idea by another are the message; a network has no time axis | No source verified; author's direction; to be tested (T16) |
| "Is this claim well supported?" | **Argument view** (8.5) | Reasons and objections nest under what they answer | Courses using argument maps report gains in critical thinking [S8, second hand] |
| "Which option is better, and why was this one chosen?" | **Comparison table** (8.6) | Same criteria, side by side | Common practice; to be tested |
| "What is connected to this? What is nearby?" | **Network map** (8.7) | Open-ended exploration of many-to-many links | Author's direction; T7 |
| "What changed on OSOS itself?" | **Change history** (8.7) | Versions of the platform's own records | Exists as the map's "play" |
| "How much, how many?" (costs, deliverables, votes) | **Number with a plain bar, and the table behind it** | Few numbers; a chart only when it shows more than the sentence | DESIGN.md rule 9.4 |

Rules for all views:

1. **Every view has a list form** with the same items and links. The list is the phone layout, the keyboard and screen-reader route, and the no-JavaScript fallback.
2. **Views are of an item.** A view opens on the item you were reading and keeps it in focus when you switch (US-108). The view is in the URL: `/en/topic/propaganda/?view=timeline`.
3. **Only views that have data are offered.** No empty timelines.
4. **A view says what it is and who made it:** one caption line ("How ideas about propaganda developed. Curated by <name>; AI draft, not reviewed").
5. **No view is the only route** to any item.

### 8.2 Linear views

**a. Path to a topic.** An ordered list from what a newcomer knows to the topic: "Science → Social sciences → Communication → Propaganda → Computational propaganda".

| | |
|---|---|
| Shape | A numbered row of steps (a breadcrumb that can be read as a course). The current step is marked; each step shows a reading time |
| Interactions | Select a step to read it; "previous" and "next" at the foot of each article; "skip, I know this" is just the next link. Reading position is remembered in the browser |
| Default when | At the top of every topic article (collapsed to one line: "Step 4 of 5 on the path from the basics · show path"); it is the whole Start here place |
| Data | `broader` links (exist); a new optional `prerequisite` link for cases where the learning order differs from the topic hierarchy; `reading_minutes` per article; a curated `path` list may override the computed one |
| Phone | Vertical numbered list; previous and next as two large buttons at the foot |

**b. Outline of a long item** (paper, proposal, decision). A table of contents that stays reachable, shows where you are and lets you jump. On a phone: a "Contents" button that opens the list.

**c. Proposal and project pages: overview → explanation → details.** First screen: what is wanted and why (60 plain words), which goal or way it serves, status, cost in one line, one action ("Help" or "Discuss"). Second: the explanation in plain language. Third: details as sections that open (deliverables with measures, costs, risks, sources, open questions, history). The research-proposal structure stays complete in the details and in the Paper or PDF view.

**d. Follow one idea.** A curated chain read as a short story: "Democracy → its bug: people can be manipulated → what addresses it: digital democracy, civic education → the case of Taiwan". Three to five steps, each one plain paragraph with a link to its item. This is the linear form of journey J4 and the landing page's showcase.

### 8.3 Goal view

A new item kind, `goal`: something we want, stated so that it can be measured. Under it, `way` items: hypotheses about how to get there (section 0).

```
GOAL   Accessible knowledge                               measure: people understand (D-001 tasks)
 ├─ WAY  Plain wiki with a reader setting   [untested]    measure: 80% get 3 of 4 right
 │    ├─ PROJECT   explaining-propaganda    [idea]
 │    │     └─ DELIVERABLE  Plain explainer [not started] 4 of 5 recognition questions
 │    └─ PROPOSAL  ...
 ├─ WAY  Narrated video                     [untested]
 │    └─ PROJECT   video-explanations       [proposal]    est. cost ...
 └─ ...
```

| | |
|---|---|
| Shape | Wide screens: a left-to-right flow (goal → ways → proposals and projects → deliverables) with status and measure on every box. Everywhere else, and as the accessible form: an indented list that opens level by level |
| Interactions | Open and close a branch; select any row to open its item; filter by status (untested, testing, supported, not supported; idea, proposal, active, done); "Propose another way" on a goal and "Propose something for this way" on a way (US-103); "Show costs" adds the spent and estimated amount per branch |
| Default when | It is the Progress place. A goal's own page opens in it. Every way, proposal and project page shows its line of the tree at the top: "Serves: Accessible knowledge › Narrated video" |
| Honesty | A way is "supported" only with a linked test result with people. Sums and progress bars count only measured deliverables; everything else reads "not measured yet" |
| Data | Kinds `goal` and `way`; link `serves` (way → goal; proposal or project → way or goal); sub-goals by `part-of`. On goal and way: `measure`, `target`, `current`, `measured_on`, `evidence` (link), `hypothesis_status`. On deliverables (missing from the API today): `title`, `measure`, `target`, `current`, `due`, `status`, `evidence`. Costs from the ledger by project |
| Phone | The indented list only: one row per item with a status word and one measure; no sideways scrolling |
| Sub-goals | A project may have its own goal ("Find which pipeline makes videos people learn from") that `serves` a way. The same view works at any level |

### 8.4 Idea-progression timeline (per topic)

How scientific ideas on a topic developed: when each theory or claim appeared, who challenged it, how it was revised, what superseded it, what is accepted now. **This is not the map's "play"**, which steps through OSOS's own commits and shows how the platform's records changed. The two get different names: "How ideas on this topic developed" and "How OSOS changed".

```
                 1930s          1960s          2010s            2020s
School A   ●────────────────────────────────────────────────▶   (still held)
           introduced                    ▲ challenged by B
School B                  ●──────────────┴───────✕  superseded by C
School C                                         ●───────────▶
Consensus  ░░░░ not measured ░░░░░░░░░░░░░░░░░░░░ 62% (n=…, 2021, source)
```

| | |
|---|---|
| Shape | Time runs left to right. One lane per school of thought or approach. Marks: introduced (dot), revised (ring), challenged (arrow from the challenger's lane), superseded (lane ends, with a link to its successor), accepted or rejected (labelled mark). An optional consensus strip under a claim's lane |
| Interactions | Pan and zoom in time (decades to years); select a mark to open a panel with the claim in one sentence, the source work, what it answered and links to the claim's page and its argument view; show or hide lanes; step through events in time order with previous and next (keyboard: arrow keys), each step with one plain sentence, so the timeline can be read as a story; optional play uses the same steps and respects reduced motion |
| Default when | A section of every topic article that has at least 3 dated events ("How ideas on this developed"), collapsed to its dated list with "show as timeline". It is the default view of a theory or school item |
| Data | On works: `year` (exists). On claims and theories: `introduced` (year and the work that introduced it), `school` (lane), and `events`, each with `type` (introduced, challenged, revised, superseded, accepted, rejected), `year`, `by` (a work), `note` (one sentence), plus links `challenged_by`, `revises`, `superseded_by` (`supersedes` and `contradicts` exist as link types). Consensus: `{date, share, n, population, source}` |
| Honesty | Every event cites a work. A timeline is an interpretation, so it names its curator, carries review status, and can be challenged through Discuss. Consensus is shown only from a cited survey or study, never estimated by AI; otherwise "not measured" |
| Phone | Time runs top to bottom as a dated list; the lane is a labelled tag on each event with filter buttons per lane; "challenged" and "superseded" are written out ("1968: challenged by …"). No side-by-side lanes at 375 px |
| First showcase | Propaganda, built only from works already in the site's bibliography: the Institute for Propaganda Analysis classroom materials of the 1930s (Hobbs and McGee 2014), the definition by Jowett and O'Donnell, "computational propaganda" (Woolley and Howard 2017, 2018), the eighteen techniques for fine-grained labelling (Da San Martino et al. 2019), the WLF study. A person in the field must check dates, lanes and what challenged what before it is shown as more than a draft |

### 8.5 Argument view

| | |
|---|---|
| Shape | The claim at the top in one sentence. Under it, "Because" (a reason with its source), "But" (an objection), "However" (a reply to that objection), each nested under what it answers. Each objection is marked open or addressed in words |
| Interactions | Open and close branches; select a node for its source; "Add an objection or a source" (the message form of US-35 now, deliberation later); link to any node |
| Default when | The default view of a claim and of a bug; the "Claims" section of a decision; reachable from a timeline mark |
| Data | `supports` and `contradicts` between claims (exist), `sources` (exist), plus `addressed_by` and `status` (open, addressed) on objections. Decisions already record counter-claims as text; they become nodes |
| Phone | An indented list with the words "Because", "But", "However" as labels; at most three levels shown, deeper ones behind "show replies" |

### 8.6 Comparison table

| | |
|---|---|
| Shape | Rows are options; columns are the same criteria for all; the chosen option is marked in words ("chosen") |
| Interactions | Sort by a criterion; select a cell for its source; hide columns |
| Default when | "Options considered" in every decision; any comparison project (editors in `osos/Q-002`, video pipelines) |
| Data | `options`, each with `name`, `for`, `against`, `criteria` (name → value, source), `chosen` |
| Phone | One block per option with the criteria in the same order; or the table scrolls inside its own box with the first column fixed. For 6 options or fewer |

### 8.7 Network map and change history

- **Network map:** the default only in the Explore place and for "Connections" on an item. Opens on the big topics, expands on selection (US-50). It keeps its list form.
- **Change history ("How OSOS changed"):** the existing version slider. Step text should come from the records that changed, in plain words, not from commit subjects (J6).

### 8.8 Default view by item kind, and how views link

| Item | Default | Also offered ("View as") |
|---|---|---|
| Topic | Article, with "Path to this topic" on top | Timeline, Connections (map), "In this topic" list |
| Goal, way | Goal view | Connections |
| Project, proposal | Overview → explanation → details | Its line in the goal view, Connections, Paper or PDF |
| Claim, bug | Argument view | Timeline (where it sits), Connections |
| Decision | Decision sentence, comparison table, then claims as arguments | Connections, History |
| Theory or school | Timeline | Argument view, Connections |
| Work | Citation and where it is used | Timeline, Connections |
| Paper | The paper, with outline | PDF, Cite, History |

Linking rule: a mark, row, node or box in any view is the same item with the same ID, and selecting it offers the same ways-in bar (section 5.2). From a timeline event you reach the claim's argument; from an argument node, its source work; from a work, the timelines and projects that use it; from any of them, the goal it serves.

## 9. The whole experience, reimagined from the goal

A clean sheet: what would the experience be if it were designed only from "accessible knowledge" and the personas, without the current split into a wiki, a decisions page and an Explorer app?

### 9.1 Three decisions that shape everything

1. **The item page is the product; the landing page comes second.** Most first contacts will be a shared link to one thing (J1, J2), not the home page. So the most important screen is the page of a single item, on a phone, opened cold.
2. **One page per thing, many views inside it.** Reading, the path, the timeline, the arguments, the connections, the history and the discussion are sections or views of the same page. Nobody is sent to another application to continue with the same item.
3. **Navigation by need, not by layer.** People do not think "wiki, Git, Explorer". They want to understand, to look around, to check, or to say something. The layers stay as the architecture (DESIGN.md section 1a); the interface names the needs.

### 9.2 From first contact to contributing

| Stage | What the person sees | What they do | For | Stories |
|---|---|---|---|---|
| 1. Arrive | An item page: title, one plain sentence, then the content. One status line. No menu to work out | Reads | P-1, P-2 | US-01, US-10, US-16 |
| 2. Understand | 300 plain words, terms explained in place, later a short video | Reads or listens; taps a word | P-1 | US-12, US-42 |
| 3. Go deeper | "More detail on this", the Reading setting, the path, the paper | Switches depth or follows "next" | P-2, P-4 | US-11, US-17, US-100 |
| 4. Look around | "Connections", "How ideas on this developed", "Serves the goal …" | Opens the map, the timeline or the goal view on the same item | P-2, P-6 | US-51, US-56, US-102, US-104 |
| 5. Check | "History", the claims with reasons and objections, how it was decided, what it cost, who reviewed it | Compares versions; opens the argument | P-8, P-7 | US-20, US-25, US-80, US-106 |
| 6. Speak | "Report an error or ask a question" on every page; "Discuss" | Sends two lines with no account; later reacts to statements | P-1, P-6 | US-35, US-60, US-63 |
| 7. Contribute | "Take part": propose an idea, review a draft, write, fix | Answers three questions; comments on a passage | P-3, P-5, P-7 | US-30, US-70 |
| 8. Return | "What changed since you were here"; what happened with what they sent | Sees changes only; sees their credit | P-5, P-6 | US-32, US-61, US-74 |

Each stage is optional and none requires the one before. A reader who stops at stage 2 has been served.

### 9.3 The item page (the template everything shares)

```
┌─────────────────────────────────────┐  375 px
│ OSOS            [ Search ]   [ ≡ ]  │  header: same everywhere
├─────────────────────────────────────┤
│ Science › Communication › Propaganda│  breadcrumb = path (US-100)
│ Propaganda                          │  title
│ Reading: Plain ▾   فارسی   Version ▾│  settings, small, optional
├─────────────────────────────────────┤
│ Propaganda is a planned attempt to  │  first sentence says what
│ shape what people think or do.      │  the reader gets
│ AI draft · not yet reviewed         │  one status line, after it
│                                     │
│ [▶ Listen, 90 seconds]              │  only when a video exists
│                                     │
│ ...300 plain words, one example...  │
│ More detail on this ›               │  go deeper, in place
├─────────────────────────────────────┤
│ Why it matters                      │
│  › The bug it causes in democracy   │  links into the chain
├─────────────────────────────────────┤
│ How ideas on this developed  (list) │  timeline as dated list
│ In this topic: 2 projects · 3 claims│  counts, then 10 rows
├─────────────────────────────────────┤
│ Connections · History · Discuss     │  ways-in bar, repeated
│ Report an error or ask a question   │
├─────────────────────────────────────┤
│ Next: How to recognise propaganda › │  always one next step
└─────────────────────────────────────┘
```

On a wide screen the same order holds in one reading column; the outline and the "View as" control sit at the side. There is no permanent left sidebar of site sections on item pages: the breadcrumb, the search and the header replace it, as the content is found, not listed.

### 9.4 Places, reduced to five

| Place | Need it answers | Contains | Replaces today |
|---|---|---|---|
| **Start here** | "I am new" | The Basics path, then "pick a topic" | Basics |
| **Explore** | "Show me what is here and how it connects" | One result set with two forms, list and map; topic tree; facets for kind (topics, projects, proposals, records), status, needs help; the timeline of "How OSOS changed" | Projects page, Explorer (map, find projects), idea-map page |
| **Progress** | "What is OSOS trying to do, how far is it, what does it cost?" | The goal view; being done now; costs; what comes next | Roadmap, Status, Finances, the local dashboard, half of Vision |
| **Records** | "How was this decided? What is still open?" | Search and filters over questions, problems, ideas and decisions; each record its own page | Ideas & decisions page |
| **Take part** | "I want to say, add or fix something" | By what you want to do: report an error, ask, propose an idea, review a draft, write, fix code; who decides; credit; code of conduct | Start a project, Contribute, Code of conduct, the governance half of About |

Plus **Home** (section 10) and a short **About** in the footer (what OSOS is, who is behind it, licences, how AI is used). Header: OSOS · Search · Start here · Explore · Progress · Records · Take part. Five places and a search; at 375 px: OSOS, search, menu.

### 9.5 What changes technically (rough)

| Today | Reimagined | Size |
|---|---|---|
| MyST pages written by hand; topics, bugs, claims and case studies exist only as graph data | **One generated page per item**, built from the graph plus an optional Markdown body, at `/en/<id>/`. MyST can stay as the renderer for long-form pages (papers, articles); item pages may come from the same build script that writes the API | Medium |
| The Explorer is a separate app with its own header, tabs and search | The Explorer's code becomes **a set of view components** (map, goal tree, timeline, argument, list) mounted inside item pages and in the Explore place. One codebase for views; no second navigation | Medium |
| Two searches | **One search index** built at publish time from the same data as the API, used by one header component on every page. A static index is enough now; a search service at scale | Small now |
| Header from the MyST theme | **One header and page bar** as a shared component (or a shared HTML fragment injected at build) on all pages | Small |
| No way to send anything | **The first write path:** a small form endpoint into a moderated queue (a file or a private repository), behind the privacy gate. This is the only new server piece needed for stages 6 and 7 | Small, but needs moderation rules |
| Graph without goals, dates or deliverables | Data additions from sections 8.3–8.6 | Small in code; the content is the work |
| Records in one Markdown file | Records as data (one file per record) rendered to pages and to the API | Medium |

Nothing here needs accounts or a database. Git stays the source of truth and the site stays a static build, as DESIGN.md requires.

## 10. The landing page, reimagined

### 10.1 Purpose

The landing page has three jobs, in this order: (1) say what OSOS is for in one sentence; (2) get you to the thing you came for, by search or by need; (3) show that the place is alive and honest (what is being done, what is untested). It is not a brochure, not a list of projects and not the vision. It should be short: about two screens on a laptop, five on a phone.

### 10.2 Sections in order

| # | Section | Content | Serves |
|---|---|---|---|
| 1 | Header | OSOS · Search · Start here · Explore · Progress · Records · Take part | all |
| 2 | Goal and search | "Knowledge that anyone can find, understand, check and add to." One large search field: "Search topics, papers, projects, decisions". Three example searches as links. One status line: "Testing: written with AI, not yet reviewed by a person unless a page says so" | US-01, US-03, US-05 |
| 3 | Enter by need | Four entries, each a verb and one line: **Understand** something from the basics (→ Start here) · **Explore** how ideas connect (→ Explore) · **Check** how we know and how it was decided (→ Records) · **Take part**: ask, propose, review (→ Take part) | US-05; P-1, P-6, P-8, P-3 |
| 4 | Follow one idea | A curated linear chain (8.2 d): Democracy → the bug "people can be manipulated" → what addresses it → the case of Taiwan. On wide screens the live map of the same chain sits beside it, interactive, with "Open the full map". Labelled "Curated by <name>" | US-51, J4 |
| 5 | Research in the open | One featured row: the paper "Propaganda on Twitter around Woman Life Freedom" (draft): Read · Plain explanation · History. Then "Find more projects" | US-02, J2 |
| 6 | The goal and where we are | The goal with its ways as one compact list: each way, its status word, one number ("10 ways · 0 tested with people yet"). "Being done now": three lines. Cost so far: one number, linked. → Progress | US-58, US-80, US-102 |
| 7 | Footer | About · How AI is used · Licences · Design document · Source code · Report an error · Language | US-13, US-35 |

Cut from today's landing page: the paragraph linking Vision and Roadmap (both move into Progress), the separate "Ideas & decisions" and "Explore" cards (replaced by needs), the second map card (replaced by section 4).

"Find the paper" is one click from home (section 5) or one search. "Start with the basics" is the first entry in section 3 and stays the default first click for a newcomer.

### 10.3 Wireframe, desktop

SVG: [ux-wireframes/landing-desktop.svg](ux-wireframes/landing-desktop.svg)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ OSOS   [ Search everything            ]   Start here  Explore  Progress  Records  [Take part] │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│        Knowledge that anyone can find, understand, check and add to.                 │
│        ┌──────────────────────────────────────────────────────────┐                  │
│        │ Search topics, papers, projects, decisions               │                  │
│        └──────────────────────────────────────────────────────────┘                  │
│        Try: propaganda · democracy · the Woman Life Freedom paper                    │
│        Testing: written with AI, not yet reviewed by a person unless a page says so  │
│                                                                                      │
├───────────────────┬───────────────────┬───────────────────┬──────────────────────────┤
│ UNDERSTAND        │ EXPLORE           │ CHECK             │ TAKE PART                │
│ Start from the    │ See how ideas     │ See how we know   │ Ask, propose an idea,    │
│ basics, 5 minutes │ connect           │ and who decided   │ review a draft           │
├───────────────────┴───────────────────┴───────────────────┴──────────────────────────┤
│ FOLLOW ONE IDEA                          curated by …   │                             │
│ 1 Democracy                                             │     ( live map of the       │
│ 2 Its bug: people can be manipulated                    │       same four items,      │
│ 3 What addresses it: digital democracy, civic education │       interactive )         │
│ 4 A case: Taiwan                         Read in order ›│     Open the full map ›     │
├─────────────────────────────────────────────────────────┴─────────────────────────────┤
│ RESEARCH IN THE OPEN                                                                  │
│ Propaganda on Twitter around Woman Life Freedom · paper, draft                        │
│ Read · Plain explanation · History                          Find more projects ›      │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ THE GOAL AND WHERE WE ARE                                                             │
│ Accessible knowledge   10 ways · 0 tested with people yet     Being done now:         │
│  Plain wiki ........ building      Video ........ proposal    · …                     │
│  Learning paths .... partly built  Deliberation . idea        · …                     │
│  See all progress and costs ›                                 Cost so far: …          │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ About · How AI is used · Licences · Design document · Source code · Report an error · فارسی │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

### 10.4 Wireframe, phone (375 px)

SVG: [ux-wireframes/landing-phone.svg](ux-wireframes/landing-phone.svg) · item page: [ux-wireframes/item-phone.svg](ux-wireframes/item-phone.svg)

```
┌─────────────────────────────────────┐
│ OSOS               [ Find ]  [ ≡ ]  │
├─────────────────────────────────────┤
│ Knowledge that anyone can find,     │
│ understand, check and add to.       │
│ ┌─────────────────────────────────┐ │
│ │ Search everything               │ │
│ └─────────────────────────────────┘ │
│ Try: propaganda · democracy         │
│ Testing: AI-written, not reviewed   │
├─────────────────────────────────────┤
│ Understand                        › │
│ Start from the basics, 5 minutes    │
├─────────────────────────────────────┤
│ Explore                           › │
│ See how ideas connect               │
├─────────────────────────────────────┤
│ Check                             › │
│ See how we know and who decided     │
├─────────────────────────────────────┤
│ Take part                         › │
│ Ask, propose an idea, review        │
├─────────────────────────────────────┤
│ FOLLOW ONE IDEA                     │
│ 1 Democracy                       › │
│ 2 Its bug: people can be          › │
│   manipulated                       │
│ 3 What addresses it               › │
│ 4 A case: Taiwan                  › │
│ [ Open the map ]                    │
├─────────────────────────────────────┤
│ RESEARCH IN THE OPEN                │
│ Propaganda on Twitter around        │
│ Woman Life Freedom · paper, draft   │
│ Read · Plain explanation · History  │
├─────────────────────────────────────┤
│ THE GOAL AND WHERE WE ARE           │
│ Accessible knowledge                │
│ 10 ways · 0 tested with people      │
│ Being done now: …                   │
│ See all progress and costs        › │
├─────────────────────────────────────┤
│ About · Licences · Source · فارسی   │
│ Report an error                     │
└─────────────────────────────────────┘
```

Phone rules: the search field is in the first screen; the four needs are full-width rows with targets at least 44 px high; **the live map is not embedded in the scrolling page** (a draggable graph inside a scrolling page traps the finger), it opens full screen from a button, and the linear chain carries the same content; no carousel; nothing sticky except the header.

### 10.5 Tests for the landing page

T1 (5-second), first click for T2, T5, T7 and T10, and one check for P-1: "Where would you tap to learn what science is?" Pass as in section 6.2.

## 11. Re-evaluation of every existing part

Verdicts: **keep**, **change**, **merge**, **remove**. "Remove" always means remove from the current view; the history stays in Git (DESIGN.md section 5a).

| Part (today) | Verdict | Why (persona, stories) | Replacement |
|---|---|---|---|
| Home `/en/` | Change | No search; cards name layers, not needs; the testing notice comes first (P-1; US-01, US-03, US-05) | Section 10 |
| Basics pages (science, open science, open source, why both) | Keep | The clearest writing on the site; plain, with examples; right order (P-1, P-2; US-40) | Add "step 2 of 4"; they become the first steps of every path (US-100) |
| Vision `/en/vision/` | Merge | About 1,000 words of intent before any proof; the author asked for prerequisites before vision. Its content is the goal and the later ways (P-8; US-102) | The goal sentence on Home; the goal view in Progress, with not-yet-started ways (living knowledge, consensus, deliberation, constitution) shown as ways with status "idea". A short "Why" article remains as an item |
| Roadmap `/en/roadmap/` | Merge | A second place that answers "where are we"; the author said it "doesn't look like the roadmap" (P-8; US-58) | Progress: the goal view by status, with "now, next, later" as a filter |
| Projects page `/en/projects/` | Remove | A card per project does not scale; still shows numbers and the retired levels grid (P-3; US-15, US-53) | Explore with kind = projects and proposals; a redirect |
| Project overview pages (`/en/osos-overview/`, `/en/wlf-overview/`) | Change | "Project #1", "one-liner", a list of sub-pages; no goal, deliverables, cost or status (P-4, P-5; US-22, US-81, US-101) | One project item page: overview → explanation → details, with Serves, Deliverables, Costs, Repository, Paper |
| Project sub-pages (explainer, method, data and code, process log) | Change | Useful content spread over tabs-as-pages; "explainer for a 15-year-old" is a retired level (P-2, P-4; US-11, US-17) | The explainer becomes the plain reading of the project page (reader setting); method and data become sections of the paper or details; the process log becomes History |
| Paper pages (`/en/wlf-paper/` and 8 chapters) | Change | No single page, PDF, version or cite; figure numbers restart per page (P-5, P-4; US-24, US-30) | One paper view with an outline, PDF, "Cite this version", version line; comments through the editor |
| Proposal pages (`/en/video-explanations/`, `/en/wlf-labelling/`, …) | Change | Complete and well sourced, but the point is many screens down; cost figures garbled in two places (P-3, P-6; US-73, US-101) | Same content in the overview → explanation → details shape; shows the way it serves |
| Propose page `/en/start-a-project/` | Merge | Good plain questions, but a table to copy and "sending is not open" (P-3, P-6; US-70) | Take part: the guided form; until it exists, the message form |
| Decisions page `/en/decisions/` | Change | The right content in the wrong container: about 70 records and 1.4 MB on one page (P-7, P-8; US-25, US-26) | Records place (search and filters) and one page per record with the comparison table and argument view |
| Idea-map page `/en/idea-map/` | Merge | About 5,000 words listing every item; it exists as the text fallback of the map, but nobody will read it as a page (P-1; US-55) | The list form inside Explore, which is filterable and is the fallback |
| Explorer: map | Keep, change | The right tool for connections; opens on big topics; has a list and filters. But it is a separate app and its items cannot be read (P-6; US-50, US-51, US-56) | The map view inside Explore and on every item's Connections |
| Explorer: find projects | Merge | Good rows, topic tree and facets (P-3; US-53) | Explore, as the list form with kind facets; one search |
| Explorer: status | Merge | Right content, wrong place; `/en/status/` is a 404 (P-8; US-58) | Progress: "Being done now" |
| Explorer: version play | Change | Shows OSOS's commits, labelled as if it were the progress of ideas (US-52, US-104) | Renamed "How OSOS changed", with plain step text; the idea timeline is new (8.4) |
| About `/en/about/` | Merge | Governance and transparency promises; half belongs to "who decides" (P-8, P-3) | Take part (who decides, moderation); short About in the footer |
| How it works `/en/how-it-works/` | Remove | A method page; still describes levels and artifacts grids; DESIGN.md already says method pages become records (US-15) | Its parts as records, linked inline; "Connect your AI assistant" moves to a page for machines (US-94) |
| Translations `/en/translations/` | Change | A status table for maintainers, shown as a page for readers (P-1) | Per page: "AI translation, not reviewed" beside the language control; the full table moves to Progress (way W-7) |
| Provenance `/en/provenance/` | Change | A long list of every page; the per-page line is what readers use (P-8; US-13) | Keep the line on every page; the full list becomes data (API) and a short "How AI is used" in About |
| Contribute, Code of conduct | Merge | Right content; "ways to contribute will open soon" on every page is a promise with no door (P-3; US-35) | Take part |
| Page bar: breadcrumb | Change | Follows the site's folder structure | Follows the topic path (US-100) |
| Page bar: versions | Change | Not found on live pages; history is a link to Forgejo (P-8; US-20) | "Version" control and an on-page History view |
| Page bar: records about this page | Change | Not found on live pages (P-7; US-26) | A line on the item page ("3 records about this"), part of Check |
| Page bar: project tabs | Remove | Tabs per project repeat the rejected tab pattern | The ways-in bar and "View as" |
| Left sidebar | Remove on item pages | It lists site sections beside content that is meant to be found, and hides behind a menu on phones (P-1; DESIGN.md "found, not listed") | Header, search, breadcrumb, outline of the current page |
| Sidebar footer (design doc, records, source) | Merge | Useful links, wrong place | Page footer on every page |
| Per-page provenance line (model, prompt, review status, history) | Keep | The most honest element on the site (P-8; US-13) | Shorten to one line with "details" |
| Testing notice | Change | Repeated above the content of every page, before the first sentence; promises "soon" (P-1; US-01) | One status line after the first sentence; the full note once, in About |
| Language button | Keep, change | A setting, correctly; currently in the header as a nav item (US-06) | In the page bar beside Reading; same page, same position |
| Theme toggle, downloads button | Keep | Harmless; the downloads button should offer PDF where one exists (US-24) | In the page bar or footer |
| Git (Forgejo, read-only) | Keep | The record, and the right tool for P-7 and P-4 (US-22, US-23) | Reached through History on every item; readers get the on-page version list first |
| API `/api/` | Keep, change | The same data for all views; whole files only (P-9; US-91, US-95) | Add per-item files with version and review status; query endpoints later |
| MCP | Change | In the repository, not public (`/mcp` is 404) (P-9; US-90) | Route it; add search, get item, neighbours |
| `llms.txt` | Change | Lists retired labels and pages (US-93) | Generated from the same data at each build |
| Local dashboard (`dashboard/`) | Merge | The author wanted "always a status"; its public form already feeds Status | Progress is the public dashboard; the local one stays as the author's private tool |
| `/learn/` | Remove | Retired (`osos/D-011`); the URL still answers | A redirect to Start here |
| Levels (`levels.yml`) | Keep, change | Writing rules, and the options of the Reading setting (US-11) | Drop references to tabs and Learn |
| Images and the old video | Keep the rule | Images only when they teach (DESIGN.md rule 9.4) | Views in section 8 are the main "images" from now on |

## 12. Migration order

No big-bang rewrite. Each step ships on its own, makes the site better for at least one persona, and is followed by a re-run of the tasks it touches with about three people (section 6.4). Steps are ordered so that early ones are cheap and later ones build on them.

| Step | Build | The site is better because | Stories | Technical note |
|---|---|---|---|---|
| M0 | **Baseline test.** Run T1, T2, T3, T5 and T7 on the current site with three friends | Later changes can be compared with a real starting point | section 6.4 | none |
| M1 | **Clean up what is retired or broken.** Remove project numbers, the levels grid, "15-year-old"; fix garbled costs; one status line after the first sentence; header labels; regenerate `llms.txt`; redirect `/learn/`; fix or remove the 404 links | First impressions stop contradicting the design | US-01, US-15, US-73, US-93 | Content and config only |
| M2 | **A page for every item.** Generate pages for topics, bugs, claims, case studies and each record; write plain articles for the showcase chain (propaganda, democracy, the manipulation bug, digital democracy, vTaiwan); the long decisions page becomes an index that links to them | Things can be read and shared; J1, J4 and J5 stop breaking at the first step | US-10, US-25, US-26, US-27, US-51, US-56 | Extend the build script that writes the API |
| M3 | **One header, one search, the ways-in bar, the new landing page** (sections 1–5 and 7 of 10.2) | Everything is findable from everywhere; the Explorer stops feeling like another site | US-02, US-03, US-04, US-05 | Shared header component; static search index |
| M4 | **A way to be heard.** The message form on every page; "Discussion not open yet"; the Take part place (merging Contribute, Start a project, Code of conduct) | J3 and J4 end in an action instead of "soon" | US-35, US-63, US-70 (first version) | First write path: form endpoint, moderated queue, privacy gate |
| M5 | **The paper, reviewable.** One-page paper with outline, PDF and version line; decide `osos/Q-002` against J2; open the editor to the supervisor | The author can share with the supervisor, the first stated milestone | US-24, US-30, US-31, US-32 | Editor decision; PDF build |
| M6 | **Progress.** Goal and way items, `serves` links, deliverables in the data, the ledger; the goal view as an indented list; merge Roadmap, Status and Finances; add section 6 of the landing page | Anyone can see what OSOS is trying, what is untested and what it costs | US-58, US-80, US-81, US-102 | Data additions; one new view component |
| M7 | **Linear paths and the Reading setting** on the showcase articles; project and proposal pages in the overview → explanation → details shape | Newcomers read in order and at their level | US-11, US-12, US-100, US-101 | Variant pages per difficulty; path computed from links |
| M8 | **Idea timeline, argument view, comparison table** for the propaganda topic and for decisions; rename the map play to "How OSOS changed" | The site shows how knowledge develops and how well it is supported | US-104, US-106, US-107, US-108, US-52 | Dated events in the data; three view components |
| M9 | **History for everyone.** On-page version list, version selector, readable differences, retired pages by version | Checking no longer needs Git skills | US-20, US-21, US-15 | Uses `versions.json` |
| M10 | **Views inside pages; scale and machines.** Mount the map and other views on item pages; retire the Explorer's own tabs; per-item API, query endpoints, public MCP | One system in fact, ready for many items and for assistants | US-53, US-56, US-90, US-91, US-92, US-95 | Explorer code becomes a view library |
| Later | Narrated video (W-2), deliberation (W-6), Farsi (W-7), the full proposal flow, consensus over time | Each is its own project with its own measure | US-42, US-60–US-62, US-06, US-71, US-105 | |

If only three steps can be done before the site is shown to academics: M1, M2 and M5.
