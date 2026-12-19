# Finding ideas, problems and questions at a million records

ITEMS-03 and ITEMS-04 · 19 December 2026 · Codex. AI draft, not reviewed by a person.

## A first visit

A reader who wants to help check evidence can open Problems, pick Open science,
then use Needs help. Each title still says what is missing. A reader who knows
“peer review” can go directly to that topic or a matching title from the search
box. A reader who only knows a public pen name gets a link to that person's
work. The same three addresses and sibling links work in English and Persian.

[Version one](items-at-scale.md) starts at Open and organizes the page around
five tabs. The tabs answer questions about state. They leave the visitor to
guess which part of the collection they should read. At 50 rows per page a
million records could mean 20,000 pages. A larger page selector cannot choose
a subject for the reader.

## ITEMS-05 · Before and after

In the 19 December live release, Ideas and Questions put the directory and
example cards above the results. At 375 px the first question fell below
the screen. Problems had a shorter introduction, but all three hid sorting
inside Filter on phones. Older WebKit also failed to parse the shared theme
switch because of a glossary expression in the same script.

Search now leads into counted topics and compact rows. The first revision
moved areas and examples alongside the list on desktop and into a disclosure
on phones. A scrolling strip cut off topic names. The second revision fits
two wrapping links on phones and four on desktop. Phone rows show the first
need, area and date. Sort, result range and any next page are above the rows.
“Most discussed” counts public replies, with a note when there are none.
“Needs help” puts requests first. Its separate tab limits the list to requests.

Reviewed the released HTML and public projection offline. In-memory WebKit
captures with compatibility shims showed the first title on all three pages
at 375 and 1366 px, light and dark. Public HTTP, Chromium and device testing
remain unverified. In the million-item memory fixture, 36 samples per sort
gave rendered p95 times of 51 ms for discussion and 11 ms for help. Rebuild
the optional reader index before a rehearsal. Deployment stays off.

## Two directions and two revisions

The review folder is `ux-codex-shots/items-03` in coordination. The two
`*-sketch.png` drawings are layout studies. The six HTML files use actual
public fixture rows, inline shell assets and offline fetch responses. Navigation
is inert in those comparison files. Docker access and creation of a Firefox
profile in the assigned scratch directory were denied. No browser capture or
human usability result is claimed. The capture runner is `tests/items_screens.py`.

* **A · Directory.** Five large cards give each area space for a sentence.
  This helps someone learn the taxonomy. It costs two rows at desktop width
  and five on a phone before a single concrete example.
* **B · Split view, chosen.** A compact index of area names and counts sits
  beside two or three actual entry points. A visitor can choose either an
  area or a title at the same height. A known title can bypass both. The
  tradeoff is less room for area descriptions.
* **First revision.** The first implementation hid every topic as soon as
  there were six. On the public fixture even one problem can have fourteen
  topics. Show the first four, then More topics. Keep one link per
  area/topic intersection with its own count. On item pages show up to three
  same-area alternatives and three direct topic links alongside the existing
  typed relationships. A declared duplicate points to one original. Its
  wording remains searchable and visible under Also asked as. No similarity
  rule merges two people's work.
* **Second revision.** Five links at 44 px consume 220 px before examples.
  On narrow screens the enhanced home folds the directory behind one native
  disclosure. The no-script page leaves it open. Expose search even for eight
  problems, overriding v1's threshold of twelve. Keep the same input while
  typing, remove introductory material on filtering, and let Escape dismiss
  suggestions. Both service paging directions now use cursors. The older
  numbered addresses remain readable.

The build already concatenates `shell/look.css` into the top bar. The old
component overrode its palette and heading metrics, with white cards even in
dark mode. Every route now loads the shared shell and top bar, restores the
saved theme before paint, and uses the shared headline, lead and AI classes.
Controls, surfaces and focus use the shell variables. The Farsi stack follows
Learn. Logical spacing, isolated mixed-direction titles, localized numbers and
a mirrored layout apply throughout. Compare the system theme and an explicit
light or dark override in the browser before release.

## Changes after Fable’s browser review

The 19 December review covered the static reader and a million-row fixture.
The following changes address I1–I6. The review screenshots predate these
changes. A new browser pass is still needed.

* **I1. Search.** Typing opens suggestions and leaves the current rows in
  place. Enter follows the highlighted suggestion or runs the query. Both
  readers search titles, summaries, alternate titles, area, project, topic
  and public pen names in either language. Matching categories appear with
  counts before the rows. For example, “registered reports” finds the
  longer topic name even when the idea title uses simpler words. Empty
  results offer a nearby label and carry the query into site search in a
  URL fragment. The suggestion index contains public data only.
* **I2. Short lists.** Below 25 records in the directory, area links become
  a single strip and Where to start disappears. From 25 on, the preview
  skips the first three rows in their displayed order. The main list
  keeps its order, including steward pins. Subscriptions follow the list.
* **I3. Location.** The area or topic is the headline. A linked trail leads
  back through its parents. Topic pages retain siblings. A topic that
  repeats its own area name is omitted from the item projection, leaving
  the source graph intact. The platform uses the existing area label.
* **I4. States and rows.** New and Active both require an open item and
  use the last 14 days. Empty tabs and open subsets identical to Open
  are hidden. Their direct links still work, including the explanation
  for an empty Needs help view. The title and summary have one line of
  facts on phones. Need, area and date take precedence. Status, attribution
  and discussion details remain on the item.
* **I5. Large lists.** Area totals count open and closed items once each.
  An item can belong to several topics. Within an area, topics run from
  largest to smallest with natural numeric ordering for ties. Search the
  full directory above eight topics. Longer directories page by 40. The
  reader shows up to five examples in each group and a counted route to
  the complete group. Lists over 50 suggest how to narrow the results.
  Above 500 matches on a topic, links to smaller groups use needs first,
  then projects or another distinguishing filter. Position appears beside
  cursor navigation on later pages. Counts use localized thousands separators.
* **I6. Filters.** Both modes use the same form, menus, removable selections,
  sort control and phone dialog. The dialog previews a result count before
  applying changes. Project and topic inputs start with a short selection.
  The service looks up matches beyond the initial 80 choices and returns
  at most 20 additional matches per query. Without scripts the reader
  accepts ordinary GET forms and the static directory keeps real links.

A reader can save areas and items on the current device whether signed in or
signed out. The local list contains at most forty pairs of public destinations
and reader titles. It can be seen by another user of that browser profile.
There is no account lookup for this feature, no upload and no cross-device
sync. SEARCH-01 browser follows and per-item feeds share the canonical
item when an author declares a duplicate. Bookmarks here are explicit
shortcuts. Maintainers can provide
named English and Farsi reading lists in `site/items.yml`. Only enabled
collections with valid public destinations in that kind are displayed.

## Delivery and limits

The default hook still builds static HTML, pages of 50, real area/topic
paths and the small optional search indexes. The first page needs no index
download. JavaScript adds suggestions and combined search. Without it,
a static host can follow areas, topics, tabs, single filters, sorts and
ordinary page links. The query reader supplies real GET forms even without
scripts. Both modes keep existing research answers, source anchors and
English-only labels. Prefer full released item files at the edge. For
index-only URLs the local runner supplies a summary, status and onward links.

The optional reader takes an approved update-ordered public projection.
A small build can use `api/items.json`. At scale stream one normalized
public record per line in a `.jsonl` file from the release projection,
bypassing static list generation. The compiler indexes titles, alternate
wordings, public labels and summaries with FTS5. Normalization folds
Persian and Arabic
letter forms, digits, diacritics and spacing. Complete words are combined
with AND, with a prefix for the last word. Title, area, topic and public name
suggestions are bounded. The site-wide search stays separate.

The query engine intersects compressed membership sets for the selected
facets. Counts omit the facet being varied. Sorting by recent change uses
the immutable release order. Other sorts use indexed values and a stable
position to break ties. Cursor checks bind the boundary, direction and
display range to the release and the selection. They detect stale views
and convey no authority. The compiler writes a fresh private file. The
loopback runner reopens it read-only, enables query-only mode, keeps bounded
in-process caches and emits no request logs. Terms can still appear in
browser history and process memory. Discard caches with the old release.
There is no editor connection, write endpoint, daemon or automatic cutover.

### Rehearsal

Use a fresh scratch directory and a fixture projection. No installation is
required on a checkout with the project Python dependencies and SQLite FTS5.

```sh
python3 -B tests/test_items04.py
python3 -B tests/test_items05.py
python3 -B tests/test_search01.py
python3 -B tests/test_item_browse.py
python3 -B tests/test_items_index.py
python3 -B tests/benchmark_items.py
python3 -B tools/item_service.py "$TMPDIR/items.db" --build "$DIST/api/items.json"
python3 -B tools/item_service.py "$TMPDIR/items.db" --serve --port 8099
```

The runner only listens on loopback when explicitly started. For a retained
million-row scratch snapshot use `--database "$TMPDIR/million.db"` with the
benchmark. Set `NODE` for the extra offline keyboard and list simulations.
With `FIREFOX` and `TMPDIR` set, run
`python3 -B tests/items_screens.py "$SHOTS"` for both design directions.
The Playwright suite in `tests/pw_items.py` checks the responsive sheet,
keyboard, back navigation and computed headline size.

### Measurements

On 19 December the ITEMS-04 in-memory compiler took 108.3 s for 1,000,000 items.
Each row reports 36 sequential samples in milliseconds.

| Operation | Query p95 | Query with HTML p95 |
| --- | ---: | ---: |
| Browse via cursors | 34.2 | 69.3 |
| English and Farsi search | 217.7 | 224.0 |
| Area, need, project and Help | 14.5 | 13.4 |

The static regression builds 24,784 HTML files in a memory-backed test
harness with 10,000 rows per kind. That run took 58.39 s including
the new feeds. First visits took 20,661 to 21,531 gzip bytes for the list,
labels and item assets, excluding shared shell assets.

The tests use a single local process, warm SQLite pages, repeated and
selective phrases, and no response cache for the HTML measurement. The
search cache is cleared before measuring the rendered search. These are
local engineering targets, 200 ms for browse and facets and 750 ms for
search. The synthetic population is spread over three kinds, five areas,
61 topics, 43 projects and 997 public names. Results do not predict disk
latency, concurrent readers, a million different names or network time.
The 30,000-record static regression is deliberately above the small-index
budget. Do not generate static pages for the million-row test.

## Decisions for the author

* Leave deployment off. Decide hosting, query-log handling, concurrency
  limits and the cutover point after a disk and load rehearsal. Keep the
  previous complete static release for rollback. Route only the three
  bilingual readers and their browse paths to the service. Retain the
  released assets and long readings on their current URLs.
* The example collection is disabled. Choose a maintainer and selections
  before enabling a collection. New translations remain paused. Review
  the remaining English labels when the author resumes translation work.
* Keep following local. Cross-device account storage and public follower
  counts would require consent, visibility and moderation decisions. There
  is no background collection of readership data. Opening contributions,
  discussion and collaborative editing remains outside this change.
