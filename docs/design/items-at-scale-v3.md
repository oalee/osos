# Browsing a million public records

SCALE-LIVE · 20 December 2026 · AI draft, not reviewed by a person.

## A reader's view

The English Ideas, Problems, Questions and Projects lists share one search form.
For example, `/en/projects/?topic=Education&state=active&needs=yes&lang=en&sort=help`
is a link to a view. Search adds `q`. Topic hints show up to 40 names at a
time. Type more letters to narrow them. Topic links keep the other filters.
Search matches all the words in the title, summary and topic labels. State
groups related stages into Open, Being worked on, Done and Set aside.
Language means a published version is available. The project homes in the
current projection are English.

Newest uses the creation date. For projects this is the first tracked change
in their site folder. Most active uses the latest public change, as in the
[earlier reader](items-at-scale-v2.md). Unknown dates come last. Needs help
puts open work with a named gap first, then work needing only a human check,
then the rest. Within each group the latest change comes first. The help
filter includes the first two groups. Project needs come from the finder.

The original static page is present in HTML for crawlers and visitors without
scripts. It also works if a request fails. Older views with extra parameters
and the original lists link keep the existing controls. The new view uses
ordinary links and page loads so Back, reload and opening a link elsewhere
all use the same address. No account is needed.

## Release and rollback

The build and promotion switch is `OSOS_SCALE_LIVE=1`. Its default is off.
The ordered items hook uses the public item rows, project finder and public
project doors of the same build. It checks visibility and routes again,
omits WLF and blind records, and selects only public fields. The compiler
streams records into SQLite and holds its temporary sort data in the build
area. It finishes a new database before replacing the staging copy.
Promotion requires the enhanced page and database when enabled and copies
the database beside the HTML and variants, outside the two public roots.
Keep the switch consistent throughout a full locked build and promotion.

The existing editor accepts same-origin JSON POST at
`/edit/api/item-browse`. Caddy already strips the prefix. The handler needs
read access to the release. It resolves the live pointer per request and
opens the immutable SQLite file read-only. Its presence in the selected
release enables the endpoint. A release built and promoted with the switch
off has no database and returns 404. Switching back to an earlier release
also selects its own index. Rebuild after a withdrawal and keep unsafe
releases out of rollback. No queue, account migration, new listener or
writer permission is involved. Site-wide search shards are unchanged.

The browser sends only the selected query or up to 160 characters from
a title or question field, with cookies omitted. Suggestions wait 350 ms,
ignore stale answers and prefer exact titles before shared words. The
three writing forms and the list title checks return up to three links.
The preview form and Explorer use the same lookup. A person chooses what
to do next. This feature opens no intake, editing or approval rights.
The service does not log requests or store these drafts. A shared browse
URL does include its search words. Leave private information out.

## Why each page is small

Each order has a contentless FTS5 index with its postings in that order.
The compiler adds typed facet terms and normalized words. It keeps one
copy of the display data. Matching uses the chosen posting list in either
direction and reads up to 26 positions to display 25 rows. No offset,
full result count or query-time ranking sort is needed. The cursor holds
a sort key, a tie breaker derived from the canonical public URL, direction
and a checksum covering the view. It grants no access. Each release seeks
the next key even if the boundary row disappeared. Edits can move records
between pages, as these links follow the current release.

The endpoint caps requests at 4 KiB, search at 16 words, reads at four
concurrent connections and each page cache at 2 MiB. A SQLite progress
handler checks a 300 ms deadline. Existing host and origin guards run first.
Limits are 90 requests per client and 2,400 total per minute. Results are
sent with no-store. Only a page of records reaches the new list client.

## Offline measurements

Run `python3 -B tests/benchmark_scale_live.py` with SQLite FTS5.
The fixture generates one million records, 250,000 per kind, 101 topics,
113 districts, repeated dates, closed work, help requests and language
flags. The run used SQLite 3.46.1 in RAM. Each sample covers validation,
the query, record decoding and JSON encoding. Sorts and broad searches
advance by cursor. Selective searches vary the study number. Times use
the nearest-rank 95th percentile in milliseconds.

| Case | Samples | p95 | Maximum |
| --- | ---: | ---: | ---: |
| Newest | 100 | 0.29 | 1.55 |
| Most active | 100 | 0.28 | 0.40 |
| Needs help | 100 | 0.28 | 0.37 |
| Broad search | 100 | 0.35 | 0.54 |
| Selective search sorted by help | 100 | 0.33 | 0.93 |
| Search with all four filters | 100 | 0.82 | 0.99 |
| Similar titles | 75 | 1.10 | 1.66 |

The benchmark fails at p95 of 100 ms or above. The index used 724,287,488
bytes and took 90 seconds to build. Process peak was 1,586,120 KiB with
the database, temporary tables and sort work all in RAM. Peak RSS stayed
at that value through the read run. A separate 100-query allocation check
measured a 53,369-byte Python peak, excluding native SQLite allocations.
The disk build uses an 8 MiB main page cache and allows SQLite to spill
temporary data to disk.

This measures the index compiler and warm queries. It excludes the existing
static site generators, connection setup, HTTP, network latency, cold
storage and concurrent traffic. The older build still materializes its
source graph and static exports. End-to-end publication at one million
records needs separate capacity checks. Budget space for staging, temporary
sort data and each retained release.

## Checks

Run `python3 -B tests/test_scale_live.py` and
`python3 -B tests/e2e_rehearse.py scale_live` with Node available.
These exercise synthetic releases, the anonymous editor handler, error paths,
cursor changes, client links, stale responses, labels and status messages.
The optional rehearsal screenshots cover 375 and 1366 px, light and dark.
New labels are in `site/scale-live-waits-for-farsi.json` and use the item
translation function. The existing Farsi pages remain unchanged.

## Decisions for the author

Keep the switch off until a person chooses to enable browsing and the
same-site title checks after reviewing disclosure, storage headroom and
performance on a disk-backed rehearsal. Check the keyboard and announcements
with a native screen reader before release.
