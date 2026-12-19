# Finding ideas, problems and questions at a million records

ITEMS-03 · 19 December 2026 · Codex. AI draft, not reviewed by a person.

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

## What appears and why

Area totals include open and closed records, once per item. A topic total is
within that area. An item can belong to multiple topics, so totals across
topics need not add up. The static directory puts the largest groups first.
The service pages large topic vocabularies in stable key order, eight on
the area and forty at a time in the continuation. Its facet menus expose
up to 80 values plus selected values. Prefix suggestions can reach entries
outside the menu.

Where to start draws from the existing steward pin, a stated need, recent
changes and the public link count. It avoids repeating a title. These are
examples, with the full controls below them. The 14-day Active tab still
means an open record changed in that window. Edits are recorded by day.
No public follower dataset exists. The page makes no claim about popularity,
votes or the number of readers. For this release the fixture has 72 ideas,
8 problems and 54 questions. Respectively 0, 7 and 30 have an open need.

A reader can save areas and items on the current device whether signed in or
signed out. The local list contains at most forty pairs of public destinations
and reader titles. It can be seen by another user of that browser profile.
There is no account lookup for this feature, no upload and no cross-device
sync. Keep SEARCH-01's existing browser follows and per-item feeds during
integration. Bookmarks here are explicit shortcuts. Maintainers can provide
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
wordings and summaries with FTS5. Normalization folds Persian and Arabic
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

On 19 December the in-memory compiler took 89.8 s for 1,000,000 items.
Each row reports 36 sequential samples in milliseconds.

| Operation | Query p95 | Query with HTML p95 |
| --- | ---: | ---: |
| Browse via cursors | 28.2 | 68.1 |
| English and Farsi search | 197.4 | 199.1 |
| Area, need, project and Help | 9.5 | 10.7 |

The static comparison built 24,784 HTML files in 8.94 s in a memory-backed
test harness. The list, labels and item assets together took 15,894 to
16,763 gzip bytes on first visit, excluding shared shell assets.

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
  before enabling a collection. Have a fluent reader check the Persian copy.
* Keep following local. Cross-device account storage and public follower
  counts would require consent, visibility and moderation decisions. There
  is no background collection of readership data. Opening contributions,
  discussion and collaborative editing remains outside this change.
