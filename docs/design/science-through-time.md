# Science through time: the time view of the knowledge graph

> **20 December 2026** · The author chose Tree as the opening map and Story for guided reading. This document records the original Lanes prototype, now a design trial alongside Metro. See [current views](science-through-time-variants.md).

AI draft (claude-fable-5-2, 2026-12-18), not reviewed by a person. Design and working prototype. Nothing here is linked from the
navigation, and nothing on the landing page or in a video was changed.

The author (2026-12-18, in plain English) likes the tree of science on the vision page and said: "Maybe even in the video and
landing page we can show this, or no, maybe in the knowledge graph: you can go left to right and change time and see how
scientists did what and how science moved forward. So left to right chronologically, but with different paths."

Decided before this document: the full thing lives in the knowledge graph as a **time view**; the landing and the video get
only a small teaser that links to it (`science-through-time-teasers.md`, proposals only). Decided by the author during the work:
**time runs left to right, the far left is the first written record, and Farsi does not flip the time axis** (only the text is
right to left).

## 1. What was built

| Thing | Path |
|---|---|
| Data: 53 moments, 22 links, 7 "today" links, 72 sources, all words en and fa | `site/map/history.yml` |
| Builder and data check | `tools/time_view.py` (`DIST` or `--check`) |
| The view | `shell/timeview.js` (no library), `shell/timeview.css` |
| Build hook, off by default | `tools/build_hooks/zzzzzzzzzzzzzz-time-view.sh` (builds only with `OSOS_TIME_VIEW=1`; always checks the data) |
| Screenshots and the script that made them | `docs/design/shots/time-*.png`, `docs/design/shots/x.py` |

Addresses when built: `/en/science-through-time/`, `/fa/science-through-time/`. The pages carry `noindex`. To look at it locally:
`python3 tools/time_view.py DIST` on a folder that has `en/`, `fa/`, the shell style sheet and the top bar files, then serve it.
`?stress=4000` fills the picture with 4,000 made-up dots (the page says so in a box) to see it full.

Final home, not built: a view of the Explorer, `/explore/#/time`, next to the graph and the outline, reading the same file
through `site/map/views.yml`. The prototype is a drawn page (Python + one script) because the Explorer is a React build and the
design should be judged before it is wired in. The layout code has no dependency on the page around it.

## 2. What the reader sees

![Desktop, whole time](shots/time-en-desktop-1366.png)

- **Left to right is time.** The left edge is the first written record (Babylonian tablets, about 1800 BCE), the right edge is
  today. Both ends are named: "Earliest records" and "Today: the open questions".
- **Lanes are fields**, six of them: mathematics and computing; sky and physics; matter; earth; life and medicine; how science
  is shared and checked. A lane is a quiet band with its name at the left. Position says the field; colour is not used for it.
- **A dot is one contribution**: who, when, where, what, and one line on why it mattered. The name and the year hang beside
  the dot. A moment that is a span of years (the Babylonian sky diaries, 652 to 61 BCE) is a dot with a band.
- **The shape of the dot says how the idea was met**, in one ink:
  filled = taken up in its time; dashed ring = proposed, not accepted at the time (Aristarchus, Semmelweis, Wegener);
  ring with a bar = held for a long time, later replaced (Ptolemy's Earth-centred sky; the ether of Michelson and Morley);
  half-filled = right, but overlooked or not credited (Ibn al-Nafis, Mendel, Meitner, Franklin, McClintock, Wu).
- **Lines are the paths.** Solid arrow = *built on*. Dotted line in the warn ink with a cross = *challenged*. Dashed arrow =
  *accepted later*: from a proposal that was refused to the work that showed it right (Wegener 1912 to sea-floor spreading in
  the 1960s, the same dashed branch as on the vision tree). A link that historians dispute is fainter and says so in words.
  A dashed tail ending in a small ring marks a later recognition that has a year but no moment of its own (Mendel, 1900).
  Lines cross lanes where the history does: Einstein (sky) to Noether (mathematics), al-Biruni (earth) to Ibn Sina (medicine).
- **Choosing a dot** opens its card: the same text as in the dated list, with the links as sentences with a verb ("Einstein
  challenged Newton. General relativity explained the drift of Mercury's orbit..."), the sources, and the person's page when
  one exists (`/en/people/<id>/`). The chosen dot, its links and the dots they reach stand out; the rest steps back. The card
  has Earlier and Later buttons, so the whole story can be walked without touching the picture.
- **Today** is a column at the right edge. Each lane ends in the open problems, papers and questions of OSOS that continue
  it: the lane "how science is shared and checked" ends in the problems *results that do not replicate*, *results never
  published*, *research behind paywalls* and in the papers. A lane with nothing recorded says "Nothing recorded here yet".
  This is where a visitor sees where they could carry on. The column holds links only (page map, rule 3).
- **The scrubber** under the picture is the whole of time in one strip, with the window you are looking through. Drag the
  window, click anywhere in the strip, or use the keys. Zoom with the two buttons, with plus and minus, or ctrl and the wheel.

![A chosen moment](shots/time-en-desktop-1366-selected.png)

### 2.1 The scale is not linear, and says so

Time from 1800 BCE to 2026 on an even scale puts 30 of the 53 moments into the last tenth of the width and leaves the first
two thirds almost empty. The scale is **piecewise**: the axis is cut into periods (`scale:` in the data file: 2000 BCE, 1000
BCE, 500 BCE, 1, 500, 800, 1000, 1200, 1400, 1500, 1600, 1700, 1800, 1850, 1900, 1925, 1950, 1975, 2000). Inside a period the
years are even. A period's width is 30% its length in years and 70% its share of the moments, so the stretch follows the data
and changes when the data grows. Every change of stretch has a tick; a line under the picture says in plain words that a
century near today is drawn wider than a thousand years at the start. One button switches to even years, to see the
difference honestly. When zoomed in, years appear inside a period at an even step.

What this protects against (Codex's point 9): geometry must not suggest a precise interval. Distances are comparable only
inside one period, and the page says so.

### 2.2 Phone

![Phone](shots/time-en-phone-375.png)

The same picture, opened zoomed in (about four screens wide) at the earliest records. It scrolls sideways inside its own box;
the page itself never scrolls sideways (checked: zero overflow at 375). The scrubber under it shows where you are and moves
with a drag or a tap. Dots are 28px targets with the name beside them. The card sits directly under the scrubber, full width;
choosing a dot brings it into sight. Earlier and Later in the card walk the story without any drag. The dated list is one tap
away (the switch above the picture) and is the whole page when scripts are off.

### 2.3 Keyboard and screen reader

- The dated list is the screen-reader path and it is not a second-class copy: it is written by the builder, it is the page
  without scripts, and the card of the picture is filled from it. Every moment is a list item with a heading, its links as
  sentences, its sources. Eras are headings. "Nothing is only in the picture."
- The picture is one tab stop (roving tabindex). Right and Left arrow move to the later and the earlier moment in the same
  lane, Up and Down to the nearest moment in the next lane, Home and End to the first and last, Enter chooses, Escape closes
  the card, plus and minus zoom. Each dot's name for a screen reader is "Newton, 1687, Sky and physics. Taken up in its time".
- The scrubber window is a slider: arrows move a quarter of a window, Page keys a whole one, Home and End the ends; it reads
  "from 1400 to 1850".
- The card is a live region. The address keeps the chosen moment and the zoom (`#at=wegener&z=2`), so coming back from a
  source returns to the same place.
- Shapes and line patterns carry the meaning; the two inks only repeat it. The static audit (`tools/a11y_check.py`) reports
  one review flag on the new files (the legend's summary is 32px high).
- Motion: only the smooth scroll to the card on a phone, and it is off under "reduce motion".

### 2.4 Farsi

**Time still runs left to right.** The author decided it; the argument for it, so it can be checked:

1. The picture is a graph with a numeric axis, and in Persian mathematics and school graphs the number line runs left to
   right. Readers who read text right to left read axes left to right every day.
2. One geometry in both languages means one picture in the video, the landing teaser, a screenshot shared between a Farsi
   and an English reader, and one set of tests.
3. The arrow keys follow the picture, not the language: Right is later. A mirrored axis would need mirrored keys, and a
   keyboard user who switches language would have to relearn it.

The cost, stated: a Farsi reader's eye lands at the right, which is today, not the beginning. So both ends are named, the
picture opens scrolled to the earliest records, and the lead says in words that in the picture time goes from left to right.
What is right to left: every text (names, cards, the list, the tools), the page around the picture, and the card's side. Years
are in Persian digits, Gregorian, with «پیش از میلاد» for BCE; no Hijri or Solar Hijri conversion (a wrong conversion is worse
than none, as in `docs/DESIGN-2026-12-16-SCIENCE-HISTORY.md`). Names are in Farsi; source titles stay in English, left to
right. The Farsi is an AI draft, not checked by a native speaker, and the page says so.

![Farsi](shots/time-fa-desktop-1366.png)

## 3. From 40 to 4,000 moments

Three mechanisms, all in the prototype, shown with `?stress=4000` (`shots/time-stress-4000-desktop.png`, `-zoomed.png`):

1. **Names by importance.** Every moment has a `weight` (1 to 3). In each lane the weight-1 moments choose first: a row where
   the dot is free and the name fits. The others take what is left, without a name if need be; the name then shows on hover,
   on focus and when chosen. At 1366 wide, 53 moments show 32 names in the whole-time view and all of them one zoom step in.
2. **Groups by lane and time.** Dots too close to tell apart (three or more within about 10px) merge into a pill: the name of
   the most important member and "+N". A long dense run is cut into one pill per 100px. A click zooms in on it. With 4,000
   dots the whole-time view is 48 pills and 8 dots; five zoom steps in it is about 180 dots and 210 pills.
3. **Draw only what is near.** Above 700 things, only what is within one window of the view is in the page. Five zoom steps
   on 4,000 dots take about 0.25 s in total in headless Chromium.

Links are drawn only between two moments that are both shown as themselves; a link into a group is not drawn (it would say
"something in here"), it appears when the group opens. Not built, needed before 4,000 real moments: more than about eight
lanes (show the chosen field and its neighbours, fold the rest into one line each: this is where Codex's "selected field plus
one adjacent" becomes the rule); search in the view; a filter by status ("show me what was refused"); loading the data by
period instead of in the page (4,000 moments with text are about 4 MB; the picture needs only id, lane, year, name, status,
about 250 KB).

## 4. The data file

`site/map/history.yml`; the rules are in its header. In short:

```yaml
moments:
  - id: wegener
    short: {en: "Wegener", fa: "وگنر"}        # the name beside the dot
    lane: earth                                # one of `lanes`
    year: 1912                                 # integer, negative = BCE; null = date not known (listed outside the scale)
    about: false                               # true: the source gives no exact year
    to: 1918                                   # optional: last year of a span
    when: {en: "...", fa: "..."}               # optional: printed instead of the year ("early 1000s")
    who: {en: "Alfred Wegener", fa: "..."}     # the full name on the card
    kind: person                               # person | people | record
    person: null                               # id in site/people-of-science.yml when that page exists
    place: {en: "Frankfurt, Germany", fa: "..."}   # or null when the sources read do not give it
    what: {...}  why: {...}                    # one or two plain sentences each, both languages
    status: doubted                            # accepted | doubted | replaced | overlooked
    status_note: {...}                         # how, in one line
    later: {year: 1983, en: "Nobel Prize, 1983", fa: "..."}   # a later recognition with a year from a source
    weight: 1                                  # 1 named in the widest view ... 3 named only when zoomed in
    src: [aps-wegener, ucmp-wegener]           # keys of `sources`
links:
  - {from: wegener, to: seafloor, kind: accepted_later, src: [...], note: {en: "...", fa: "..."}}
    # kind: built_on | challenged | accepted_later; `disputed: true` when historians do not agree
today:
  - {lane: sharing, kind: problem, href: {en: "...", fa: "..."}, short: {...}, text: {...}}
```

`python3 tools/time_view.py --check` fails on: an unknown lane, status or link kind; a link that goes back in time; a moment
or a link without a known source; a missing language; a source without an https address.

**What counts as acceptance** (the rule used, to be confirmed by a person): a status other than `accepted` is written only
when a source says in words how the idea was met ("the theory was not accepted by the Greeks"; "other scientists essentially
ignored her work for more than a decade"). `later` is written only when a source gives a year. A link is written only when a
source states the relation; where the source calls it open, the link is `disputed` and its note says both sides. No link is
drawn from closeness in time or from general knowledge.

### 4.1 How the facts were checked

Every fact was read on 2026-12-18 in the source named beside it: the page was fetched that day, or a web search of that day
returned the fact from that page. Sources: MacTutor (St Andrews), the Stanford Encyclopedia of Philosophy, nobelprize.org,
the Royal Society, CERN, the US National Library of Medicine, APS News, AIP, the Science History Institute, museum and
university pages, two review articles on PubMed Central, and the paper itself for the 2015 replication project.

After the first draft, each text was compared again with what the sources had returned, and what they did not support was
removed or softened (for example: Newton's place is "England", not "Cambridge"; "at nineteen" was dropped for Chandrasekhar;
four places are empty). The end of the data file lists what was **not** confirmed. The points a person should look at first:

- The vision page says Ibn Sina finished the Canon in **1025** and al-Khwarizmi wrote **about 820**. Neither year was in the
  sources read (MacTutor, Stanford Encyclopedia). The time view says "1020s" and "early 800s". The vision page was not changed.
- Britannica, the USGS pages and several nobelprize.org pages refused automated reading. Some facts therefore rest on search
  summaries of a named page (marked in the source label for the Rhind papyrus), not on a full reading.
- The selection is an AI's: 53 moments, 12 of them about women's work, 19 done in Asia or North Africa, 16 not taken
  up in their time. Who is missing is a question for people (for instance: no moment from the Americas before 1900, none from
  sub-Saharan Africa, although `site/people-of-science.yml` has such people).

## 5. Where it goes on the site (page map)

- The moments are knowledge about the world (`subject: world`), so their home is **Knowledge**, as a view of the Explorer.
  The data file is in `site/map/` with the other files the Explorer reads.
- It is the wide version of two things that exist: the tree on the vision page (six moments, a sketch) and the timeline of
  "What is science?" (`site/learn/history-of-science.yml`, sixteen steps on one question). The three should share one schema
  later (ticket H7 of the science-history design); this file is written so that the sixteen steps can be added as a seventh
  lane without change. Not done now.
- People keep their one page: the card links to `/en/people/<id>/` and copies nothing from it.
- Landing and video: proposals only, in `science-through-time-teasers.md`.
- No new door in the top bar, no footer line.

## 6. Codex review: accepted / rejected

Codex's independent take is section 9 of `../osos-coordination/ux-codex-review.md` (UX-REVIEW-01). Point by point:

| Codex's point | Decision | What was done, or why not |
|---|---|---|
| A branch can be read as a historical claim; geometry alone must not imply influence | **Accepted** | Lanes are fields, not branches. A line exists only for a link with a source. Each link is a sentence with a verb in the card and the list. |
| The "Accepted" stop on the tree does not say what was accepted, by whom | **Accepted** | The end of a dashed link is a named contribution (Hess; Vine and Matthews, with its own sources), never a bare "accepted". |
| Draw no inferred causal edge; label each sourced relationship with a verb | **Accepted** | Rule of the data file and of `--check`. 22 links, each with a note and a source; three are marked disputed. |
| Split a proposal from the later evidence | **Accepted** | `accepted_later` links, and `later` tails for a recognition without a moment of its own. |
| A dated list as a peer of the graph; plain links without script | **Accepted** | A switch "Through time / Dated list" above the picture; the list is the page without scripts. |
| Time left to right also in Persian, text and controls RTL, both ends labelled, dates isolated | **Accepted** | The author decided the same. Ends are labelled "Earliest records" and "Today"; dates are in `bdi`. |
| Approximate dates shown as approximate, ranges as bands, undated entries outside the scale | **Accepted** | `about`, `when`, `to` (drawn as a band). `year: null` is in the schema and the list ("Date not known"); the seed has none. |
| Event dates apart from OSOS edit dates | **Accepted** | The only OSOS date on the page is "sources read on 18 December 2026", in the draft line. |
| Avoid drag-only controls; Previous and Next; full-width detail below on a phone | **Accepted** | Buttons and keys for everything the drag does. Earlier and Later in the card. On a phone the card is under the scrubber, full width (my first sketch was a bottom sheet over the picture; Codex's is better: the sheet hid the chosen dot). |
| Cluster by period with counts at low zoom | **Accepted** | Section 3, mechanism 2. |
| Keep the chosen moment after Back; reduced motion; zoom collisions; RTL | **Accepted** | Address keeps moment and zoom; checked in `shots/x.py` (reload restores the card). |
| Keep the small tree on Vision with "Sketch, spacing is illustrative" and a deep link from the chosen moment | **Accepted as a proposal** | In `science-through-time-teasers.md`. The vision page is not touched here. |
| A *linear* time axis | **Rejected** | On a linear axis 30 of 53 moments fall in the last tenth; the picture is unreadable exactly where most happened. The concern behind it (false precision) is answered by section 2.1: even years inside a period, a tick at every change, a sentence under the picture, a button for even years. Test that settles it: ask five readers "about how long between Ptolemy and Copernicus?" on both scales; the stretched scale passes if they read the years, not the distance. |
| Default to the chosen field plus one adjacent field | **Rejected for now, accepted as the rule at scale** | With six lanes everything fits, and the lines that cross lanes (Einstein to Noether, al-Biruni to Ibn Sina) are what the author asked for: "different paths". Hiding lanes by default hides them. It becomes the rule above about eight lanes (section 3). |
| On a phone start with the dated list and a small axis | **Rejected as the default** | The author asked to "go left to right and change time"; the picture is the point, and at 375 it works (section 2.2). The list is one tap away. Test: at 375, ask a reader to find who doubted Wegener, starting from each default. |
| Six-event fixture only; hold historical wording for review; keep the time view off | **Partly accepted** | Accepted: the view is **off** in the build (`OSOS_TIME_VIEW=1` to build it), unlinked, `noindex`, every text marked unreviewed, and "what counts as acceptance" is written down (section 4) for a person to confirm. Rejected: six events. Six cannot show collisions, groups, lanes that cross, or the non-European and overlooked moments the author asked for; the seed is 53, each with sources and a list of what was not confirmed. |

My critique of Codex's take is appended to `../osos-coordination/ux-fable-on-codex.md`.

## 7. Open questions for the author, with the default chosen

1. **Publish the prototype at its unlinked address?** Default: no. The hook builds it only with `OSOS_TIME_VIEW=1`. Say the
   word and one variable in the build turns it on beside the live site (preview beside live).
2. **Who reviews the 53 moments?** Default: nobody yet; the page says "AI draft, not reviewed by a person" and the file lists
   what was not confirmed. Suggested first check: the two years on the vision page (Canon 1025, al-Khwarizmi about 820).
3. **The six lanes.** Default: mathematics and computing; sky and physics; matter; earth; life and medicine; how science is
   shared and checked. Society, language and education have no lane yet (no moment was seeded for them).
4. **The stretched scale.** Default: stretched, with the button for even years. If you prefer even years by default, it is
   one line.
5. **Hijri or Solar Hijri years in Farsi.** Default: Gregorian only, Persian digits.
6. **Should "today" also show ideas, not only problems, papers and questions?** Default: no; ideas for OSOS are about the
   platform, the time view is about the world.
7. **Move into the Explorer as `/explore/#/time`.** Default: after you have looked at the prototype. It is a builder task
   (React component around the same layout code, a `time` entry in `site/map/views.yml`).
8. **One schema with the "What is science?" timeline and the vision tree.** Default: later (ticket H7). The vision tree
   could then be drawn from six ids of this file instead of its own list.
