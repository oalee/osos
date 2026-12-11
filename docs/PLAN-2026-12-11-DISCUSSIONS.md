# Plan 2026-12-11: the discussion behind an idea

By claude-fable-5-2 (AI), UX owner. Not reviewed by a person. Source: the author, 2026-12-11: "I want the discussions that led to an idea to be in the platform too (a feature), but how, UX-wise? Research it." Feature F-055. Only the data side is built.

## 1. Research (16 claims, each source read on 2026-12-11)

Topic file: `site/projects/osos/research/discussion-behind-decisions.yml` (plain and expert version, what each source does not show).

| Taken | From |
|---|---|
| A short story in fixed parts; an old version is kept, not deleted | architecture decision records |
| The summary opens onto the original words and says how much lies under it | Wikum (lab study, 13 readers) |
| Parts by kind of act, each linked to its source, not one block of text | Tilda (15 interviews) |
| Naming a record links it at both ends; one line of why per change; milestones to jump to | GitHub and Forgejo references, Wikipedia edit summaries, Decidim, Loomio |
| Private words are released one piece at a time, never by a switch for a whole chat | the withdrawn "discoverable" tick on shared AI chats; contextual integrity |

Rejected: an argument map as the reader's view (IBIS and Compendium, Kialo trees: someone must restructure every talk, Wikum's readers found the tree overwhelming, Compendium is unmaintained); formal options and criteria per idea (QOC: intrusive to write); opinion groups (Pol.is: needs many voters, shows no sequence, stays F-014); the full transcript as a talk page (long, and private). Limits: the two studies are small and found no significant recall gain; nothing read studies AI-chat excerpts as provenance.

## 2. Flow: from an idea, see how it came about

1. **On the idea, no tap needed:** "How this came about" in three short lines: *Said* (who, when) · *Challenged* (by what) · *Changed* (what happened last). If part of the talk is private the line says so: "1 part is not public".
2. **The trail, one strip under the story:** four stages left to right, Said → Challenged → Decided → Recorded in Git, one dot per step, the number of steps under each stage. Turning points are larger dots. A private step is a hollow dot with a lock. On a phone the strip turns into a vertical line; nothing scrolls sideways.
3. **Tap a dot, it opens in place:** the verbatim words, who, the date, and one link: *In the log* · *The commit* · *The record*. Where the record corrected the author's spelling, both are shown: "as quoted" and "as written". A challenge that is its own record (an open question) opens that record, with "Back to the trail" on top.
4. **The strip ends in the open comment row** (Comment · I have an idea for this). Reading ends where taking part starts.

| Persona | Stops at | Test with a named person |
|---|---|---|
| Layman | step 1, plain words, no ids | says in one sentence where the idea came from, within 30 seconds |
| Contributor | the Challenged dots, then the comment row | names one objection already made before writing her own |
| Academic | verbatim words, the log, the commit | traces each line of the story to a source in two taps; sees what is private |

Not drawn: a graph of messages, reply nesting, a "show all messages" page. Past a dozen dots a stage folds into "and N more".

## 3. Data model

A **discussion** is one record's trail: `site/map/discussions.yml`, one entry per idea, written by `tools/discussions.py`. A **step** has `type`, `stage`, `at`, `by`, the words (`quote`, `text`, `said_in_full`), `source`, `consent`, `turning`.

| Stage | Step types and where they come from |
|---|---|
| said | `message`: the author's message in `provenance/direction.md` (time cited by the record, or found by search) · `quote`: words quoted in the record with no place in the log · `prompt`: the linked instruction for an AI worker · `private`: the record names instructions the log does not hold: **no words**, `consent: pending` |
| challenged | `challenge`: a question or problem raised on the idea · `tried`: an exploration that tested it, with outcome and `because` · `comment`: approved writing of a reader (`site/map/contributions.yml`) or guest (`site/messages/records/`) |
| decided | `change`: each line of the status history · `decision`: a decision that answers or replaces the idea |
| recorded | `commit`: named in the record, or its subject names the record (also ranges, "I-032 to I-041") |

`story` holds the three lines, put together by the tool from the steps (`state: generated`); it never describes private words.

## 4. Private AI conversations: consent per excerpt (designed, not built)

- The transcripts stay on the author's machine. No tool in the repository reads them; `discussions.py` reads public files only and its check fails if a pending step carries words or a public quote is not found in a public file.
- An excerpt (the author's words or the AI's critique, for one record) waits in the private queue that reader comments use (`tools/open_queue.py`, outside Git), names of other people removed. The author approves or declines each one. Approved: it moves to `site/map/excerpts.yml` (public) and replaces that day's pending step. Declined: the step stays "not public".
- A summary of a private conversation is itself an excerpt. Passages about family, health, politics or other people are never offered. Taking an excerpt back removes it from the page; Git history keeps it, and the approval screen says so first.

## 5. Note for the views (Explorer) builder: the file format

- Read `site/map/discussions.yml`, or fetch `api/discussions.json` (same data; `tools/discussions.py --json DIST`). `ideas.py` skips the file today because `discussions` is not a kind in `views.yml`; nothing in your code or data was changed.
- Top: `version`, `log`, `stages` (order of the strip), `coverage`, `discussions`. Each discussion: `id` (`scope/ID`, as the record), `title`, `kind`, `state`, `story {said, challenged, changed, state}`, `stages` (counts), `pending` (count), `steps`.
- Each step: `n`, `type`, `stage`, `at` (date, or date and time), `turning`, `consent` (`public` | `pending`), `source {kind, file, at, record, link}`, and by type: `by`, `by_name`, `quote`, `said_in_full`, `quote_matches_log` (`exact` | `edited` | `differs` | `not in log`), `text`, `record`, `records`, `state`, `outcome`, `because`, `commit`, `repo`, `note`.
- Rules: show a trail only on a record the view already shows; for `consent: pending` draw the lock and the `note`, nothing else; label the story "put together by a tool" while `story.state` is `generated`; link a commit as `<forge>/<repo>/commit/<commit>`.

## 6. How new discussions join by themselves

The comment row already writes to the queue with the record as `parent`; an approved comment or idea lands in `contributions.yml` and is the next `comment` step at the next run. A commit that names a record joins as `recorded`; a new status line joins as `decided`. Nobody files a discussion: writing on a record, or naming it, is the link. To add: one line in the staging build, `tools/discussions.py --json DIST` after `ideas.py` (for the builder who owns the build).

## 7. What the data covers today, and what I advise against

47 records (45 ideas and 2 lead decisions), 205 steps. 10 have a message in the public log; 33 rest on a conversation that is not public (marked pending, no words); 6 have no words of the author at all; 5 have a recorded challenge; 33 have commits; no reader has commented yet. Of 11 quotes tied to the log, 6 match it and 5 were edited in the record (spelling, capitals, cuts).

- **The gap is words, not screens.** The log stops on 2026-12-09; later ideas quote the author with no public source, and the AI's critique (the "challenged" the author asked for) is in private chats: 6 of the 7 lead ideas have an empty Challenged stage. Release excerpts for those seven before anyone builds the strip, or it shows a story with no critique in it.
- **Extend the log first:** the author's own messages of 12-10 and 12-11, redacted as before, are the cheapest public source.
- **No AI summary of private chats straight onto a page:** it leaks what the excerpt rule protects.
- **Say "edited" where a quote was edited.** Records call corrected text a quote; the strip shows both versions.
