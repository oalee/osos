# Re-evaluation, 2026-12-11: what the author asked for, and what we built

By claude-fable-5-2 (AI), product lead. Not reviewed by a person. Asked by the author: "Read my prompts again, only my input, and re-evaluate everything."

**Method.** `tools/author_prompts.py` extracts only the messages the author typed (186 messages, six sessions, 9 to 11 December; tool output, agent messages and pasted logs are skipped). I read those and nothing else, listed every distinct requirement, preference, correction and rejection, and checked each against the repository. The list with the author's own words is kept outside this repository. The public version, in our wording, is data: `site/map/requirements-author.yml`.

**Limits.** Status was judged from files, plans and earlier checks, not from a new walk of the live site. Statuses are my judgement and the author can change any of them. The later a message, the more weight it got.

## 1. The count

103 requirements (public list). Strict rule: built, but not as asked, counts as misread.

| Status | Count | Meaning |
|---|---|---|
| Done | 35 | It exists where the list says |
| Partial | 47 | Part works; the missing part is named |
| Not done | 10 | A record or a plan only |
| Misread | 10 | We built something other than what was meant |
| Superseded | 1 | A later message replaced it |

One third is done. Almost half is partial, and the usual missing part is the same: it works on the author's machine, or as a file, and no other person can use it.

## 2. The strongest signals: what the author said more than three times

| Said | What | Status |
|---|---|---|
| 8 times | Views must be visual and easy to follow; a plain list is not a UX (AR-B01) | Misread |
| 7 times | Keep working; do not stop or wait (AR-H02) | Partial |
| 5 times | Criticise my ideas; do not build every remark (AR-H03) | Misread |
| 4 times | Explain the idea first: open science, open source, transparency, access (AR-A05) | Misread |
| 4 times | Feature lists, user stories and flows come first (AR-B04) | Misread |
| 4 times | The map shows the high level only (AR-D02) | Misread |
| 4 times | A profile for everyone; a person's ideas hang on the person (AR-F07) | Misread |
| 4 times | Never block on a question (AR-B08) | Partial |
| 4 times | Decisions rest on research (AR-D09) | Partial |

## 3. The top 10 unmet or misread requirements, in priority order

1. **Views are built as lists and document pages** (AR-B01, AR-D16, AR-F07). The newest message says it again about the knowledge tree: a tree shown as pages is not a tree. Owner: Explorer view work; tree data: knowledge tree work.
2. **The platform does not explain its own idea first** (AR-A05). The video described the project; the home went basics-first, then case-first. Owner: OSOS video and OSOS project page work.
3. **Features, stories and ideas are not open in the platform** (AR-B05, AR-B04): nobody can see what is built, comment or propose a feature. Owner: Explorer view work with open commenting; features and stories data.
4. **Each remark becomes a feature** (AR-H03). The author asked for criticism and for ideas to be saved. No owner: it is a working rule (section 5).
5. **Work waits on small details and approvals** (AR-B08, AR-G02, AR-E06). Fixed today for the pay rate and for starting funded work (section 7).
6. **Nobody can start a project from the platform** (AR-E05). A command line and a local button only. No owner yet.
7. **Living knowledge is not there** (AR-D04): the history of claims and counter-claims, who agrees, how certain we are. This is the centre of the vision and has records only. No owner yet.
8. **The map is still an overview of everything** (AR-D02). Owner: Explorer view work.
9. **The lifecycle has never run once for real** (AR-E04, AR-C06): propose, fund, deliver, verify, approve. It needs the author for ten minutes on one Farsi video deliverable.
10. **Hard-coding** (AR-B13): a check stops new cases; the old ones remain.

Also unmet, lower: sharing with one invited person on the live site (AR-F06), public editing (AR-F05), a place to discuss (AR-F08), a verification process (AR-F12), authorship and credit for reviewers (AR-F13).

## 4. The misreadings, and the fix for each

| What was asked | What we built | Fix |
|---|---|---|
| A visual view a person can follow | The right data, shown as a list (level tabs, Learn view, deliverable cards, idea bank rows) | Draw the user flow first. A list is never the first screen |
| A knowledge tree | Topic data shown as document pages | A tree view on the same data |
| My ideas on my profile; other people add theirs | A generated profile page and one idea list | Person first, then their ideas, then other people |
| Explain the idea of open source open science | Four different openings in three days; a video about the project | One explanation of the idea, on the home and in the video |
| User stories that decide the design | One document written after the building | Stories as data, in the platform, checked before a view is built |
| A high-level map; connections around one project | One map of everything (318 items) | Areas first; the connection graph only around one item |
| Use existing tools | Three renderers, our own shell, about fifty scripts | Name the existing tool in every plan; no new custom surface |
| Criticise, and save ideas | A plan and a feature per remark; then a freeze of things the author had asked for | A remark becomes an idea record; criticism is said, not enforced |
| A mechanism: funded work starts | "Wait for the author's approval" as a rule for agents | Funding is data and decides the start (first rule built today) |
| A pay figure as a placeholder | An exact fact, a currency question, "to be confirmed" | Marked as a placeholder; the real question is idea I-045 |

## 5. Stop list: what we do that the author never asked for

- **Plans and reviews of reviews.** About a dozen plan files in one day and AI reviews of AI work. The author asked for features, stories and a UX he can see.
- **Freezing what the author asked for.** The first critique froze chip-in, the knowledge tree and the lifecycle. The author asked for criticism, not for a stop; an hour later: "I asked a lot, and everything is not done."
- **A case-first home.** It was the critic's proposal. The author asked four times for the idea first.
- **Questions about small values** (currency, an exact rate) and holding work for the answer.
- **Variants nobody asked for:** the karaoke video pipeline, eight slide videos after slides had lost the comparison.
- **Internal language on public pages:** record numbers as titles, counts such as "318 items", build logs as project pages.
- **New views as document pages.** Rejected for the ideas and for the tree.
- **Custom machinery** where an existing tool would do.

Not on the stop list: privacy checks. The author said sharing with a few known people is fine for now; the repository is public, so the gate stays.

## 6. What the earlier critique got wrong

`CRITIQUE-2026-12-11.md` proposed to narrow OSOS to one case page and to freeze the rest. Read against the author's own words, three parts do not hold:

- The author narrowed the videos (one for everyone, one academic). He did not narrow the platform. The same evening he asked for profiles, open features and seven infrastructures.
- "Lead with the case, not the platform" contradicts the instruction repeated most often after UX.
- The freeze became a reason to wait. What still holds: no person other than the author has used anything, and that remains the largest gap (the vision metric counts it).

## 7. Done today from this list

- **Pay rate as a placeholder (AR-G02).** `site/finances/settings.yml` says so (`rate_basis: placeholder`), "to be confirmed" is gone, and the finances page gets one line that links to the open idea. Shown after the next build.
- **Idea I-045 (AR-G05):** a fair, open method to decide pay for contributions (role, deliverables, seniority, experience), research-based, simple for now. In `site/decisions.md` and the map, so others can work on it.
- **Pay to start as a rule in software (AR-E06, idea I-032).** `tools/deliverables.py start` reads the `funding:` list of the project's proposal. Funders listed and none has pledged, committed or paid: the deliverable does not start. No list: it starts and says that funding is not stated. Tested. No project is held by it today.
- **The requirement list as data** for the vision metric: `site/map/requirements-author.yml` (list `author_requirements`: requirement, status, said, last, evidence, note, features, records).

## 8. The next five actions

1. **One view, flow first.** For the tree and for "a person and their ideas": draw the user flow, show it to the author, then build. Owners exist; this document is their brief.
2. **The idea first, everywhere.** Home and video open with open science, open source, transparency, access, collaboration, education, measurement. Owners exist.
3. **Start a project from the platform** (AR-E05), with the funding line on the project page (specification: human knowledge tree proposal, section 10). No owner yet.
4. **Run the lifecycle once for real:** the author tests and approves or sends back one Farsi video deliverable.
5. **A first, honest form of living knowledge** (AR-D04): for one topic, the claims, the counter-claims and when each was accepted, from sources. No consensus numbers until real people take part.

The rule for all five: a remark becomes an idea record; building starts from a user story; nothing waits on a value that can be a placeholder.
