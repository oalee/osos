# Review: Education slice 1 against the design and the author's ask

By claude-fable-5-2 (AI), UX designer, 2026-12-16. **AI draft, not reviewed by a person.**
Checked: live `/en/learn/` and `/fa/learn/` (home, 3 level pages, 3 subject pages, 1 course page), my own shots at 375 and 1366
(Playwright, image `osos-pw`), the builder's shots, `site/learn/*.yml`, `tools/learn_pages.py`. Farsi was judged for layout only:
the image has no Persian font, and I am not a native reader. Not checked: the lesson strip, search, dark mode, a real learner.

## Verdict

**The skeleton is right; it does not yet read as a big school.** The three-part block is on every part, the counts are computed
and honest, nothing overflows at 375 or 1366 in either direction, and no link is dead. But a visitor sees two started subjects
and a row of thirteen names (folded away on a phone). The author's picture, levels crossed with subjects, shows nowhere:
a level page does not list the subjects, a subject page with no course does not show the levels, and "videos" exist only as the
word "Watch" and a number. Slice 1 may be shown to the author as structure; the tickets below are what makes it look like the idea.

| Question | Finding |
|---|---|
| Big school or thin page | Thin. The breadth (15 x 4) is in the data, not on the screen. Tickets R1 to R3 |
| Idea, objectives, implementation on every part | Yes, on the home, levels, subjects and courses. Clear on empty parts. On started parts the idea is the lead with no label, as designed. On the home the block is at the very bottom, as designed; R4 moves the idea sentence up |
| Platform objectives | Read wrongly: the lead says "After this you can:" above "A newcomer finishes a course...", and live shows "[no check yet]" on each although commit 6ef0056 says that tag is gone. R5 |
| Ideas per level and subject | Good and plain. The level ideas promised "a video" for each lesson; changed (below) |
| Objectives per subject | Too narrow, as suspected: two lines of beginner level for a subject that runs to university (Physics: "Read a distance-time graph"). Redrafted per level (below) |
| Objectives per level | Middle school and University only spoke of reading claims and studies; nothing on mathematics or science. Widened (below) |
| Honesty of counts | Sound: 4 courses, 20 lessons, 2 videos, 0 reviewed, 0 of 60, 4 of 20 checks all match the data (the WLF video is in two courses and counted once). One gap: objective 3 joined "has a check" and "Farsi read by a native speaker" but only counted checks. Split (below) |
| Where videos appear | Only as "Watch" on a course card and "n videos" in the counts. No way in by video. R3 |

## What I changed (words only; `learn_pages.py --check`: 0 faults)

- `site/learn/fields.yml`: every subject now has 3 or 4 objectives, each with a `level` key (middle school, high school,
  university, or everyone), from first ideas to first-year university. Physics, for example: describe everyday motion, forces,
  energy; predict with the laws and algebra; solve with calculus and say where a model stops working. The four objectives that
  have a check are kept word for word. `next` added for How science works, Media and propaganda (the four series videos in
  draft) and Physics (the first outside course is planned there, design S3).
- `site/learn/levels.yml`: the school and university ideas now say "a text and a check, and a video wherever a good one exists"
  (design 7.7: a video is not a rule; filtered video sites). Middle school, High school and University gained objectives in
  mathematics and science, 3 each.
- `site/learn/education.yml`: the idea has two more sentences (what a subject is made of; written here or chosen by a person).
  Objective 3 is split: checks (counted) and Farsi read by a native speaker (typed "none; the build cannot count this yet").
- **Farsi:** every changed English line has a new Farsi line by me. All are AI drafts no native speaker has read; they need that
  reading as much as the rest.
- Until R1 is built, the per-level objectives show as one unlabelled list of 3 or 4 lines, easiest first. Readable, not ideal.

## Tickets for the builder

| # | Size | What | Done when |
|---|---|---|---|
| R1 | S | Objectives with a `level` key: on a subject page, show the level name before the line (or group under level headings); on a level page, show under "In each subject" the objective of every subject for that level. Check: a `level` names an id of `levels.yml` | Physics shows three labelled lines; High school lists 15 subjects each with its line |
| R2 | M | The cross on screen. Subject page: always four level sections in order, each with its courses or "Not started" and its objective (also when the subject has no course). Level page: all 15 subjects, started first, each with state and course count for that level. Stacked sections, no tabs | Physics shows four levels; High school shows 15 subjects; no dead link |
| R3 | S | Videos: a "Videos" row on the home (our current videos, each linked to its lesson in a course; count from `videos.yml`), and a play mark with the length on a Watch lesson in a course list. Drafts are not listed | Home shows 2 videos; each opens inside its course |
| R4 | S | Home: the idea sentence of Education directly under the title (it replaces nothing; the block below keeps objectives and implementation); "Not started yet (13)" open at every width, as a plain list of names with ○, since the names are the school | At 375 all 15 subject names are visible without a tap; "Start here" still in the first screen |
| R5 | S | Platform objectives: their own lead ("Education is done when:" / fa to be drafted in `paths.yml` words) instead of "After this you can:"; confirm live carries commit 6ef0056 (no check tag on these, no gap above the block headings): live today shows both | Home block reads as goals of the platform, with "Measured by" and "Today" |
| R6 | S | A count the build can make for "Farsi read by a native speaker" (0 today), so the typed "none" in `education.yml` becomes `today_calc` | No typed value left in the platform objectives except T18 |
| R7 | S | Home at 375: "By subject" before "By level" (design 4.1); at 1366 keep the two columns | Order matches the design |

`tests/pw_learn.py` was not run after the word changes; it should be, since objective counts per part changed (2 became 3 or 4).

## Open for the author

- Per-level objectives are my draft of what a school teaches; no teacher has seen them and no curriculum is followed.
- "Not started yet" open on a phone reverses my own design point (fold the empty parts). The author's "the idea is big" wins
  on the home page; the started subjects still come first.
