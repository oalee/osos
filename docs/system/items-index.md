# Public item lists

AI draft, not reviewed by a person.

Run `python3 -B tools/items_index.py DIST` on clean scratch output after
the graph, reader, problems, papers and reader question hooks. The build
hook runs before top bar injection. It reads public sources, Git history,
`api/graph-views.json` and `api/papers.json`. It uses no editor data.
The bilingual pages use the shared shell and look, `shell/items.css`,
`shell/items.js`, `shell/item-browse.js` and
`locales/fa/LC_MESSAGES/items.po`.

## Contract

`/api/items.json` is a UTF-8 array sorted by descending update date.
`/api/items/{kind}.json` has the same order within one kind. To avoid
downloading summaries on entry, the per-kind file omits both summaries and
the project and topic display titles. The browser fetches it and
`{kind}-summaries.json` (public key to English and Persian summary pair)
when it needs to compute a selection. The per-list `labels.json` supplies
the localized vocabulary, choices, build dates and counts.

| Field | Meaning |
| --- | --- |
| id, url | Stable public key and root-relative English destination. No raw ledger keys in display text. |
| kind | idea, problem or question for lists. Proposals, decisions and explorations remain available to linked records. |
| title, title_fa | Full reader title, up to 90 characters in either language for the three lists. Longer originals with reader titles in site/items.yml appear in the overview. |
| summary, summary_fa | English abstract and optional Persian abstract. An abstract can be translated even if the answer is available only in English. |
| status, state | Source stage or status, and open, active, done or aside for the state mark. |
| pinned, needs | Boolean set by the steward in site/items.yml, and an ordered array of evidence-based needs. Only unfiltered Open pins rows. |
| area, project, topic | Area key, project keys and topic keys. Prefer the stated area, parent, most frequent known topic area, project area, then platform. |
| projects, topics | Public display titles for project and topic keys in the full index. |
| writer, people | Stated AI writer if known, public pen name slugs for filtering. No Git identities. |
| languages, origin | Available detail languages. Questions distinguish paper from general. |
| review | reviewed requires a person review or checked or accepted answers with named checkers. The default draft label alone does not establish a need. |
| created, updated | Earliest and latest Git committer days, ISO or null. Shared ledgers compare sections and idea wording. Questions within a proposal or paper share source dates. History groups by day. |
| counts | answers, facts, positions, contributors, linked, replies and metoo. Details and feeds use the counts. List rows show need, area and change date. An explicit same_as contributes approved me-too and reply counts to its original. |
| aliases, alias_urls | Optional alternate title pairs and former public routes. Only the canonical item is listed. |

An empty source field or a partially complete known step gives `sources`.
The reactions stage and an empty views mark give `view`. An explicit empty
proposal list from synthesis onward or an open question gives `proposal`.
A stated empty Persian field or a missing required translation gives `fa`.
The literal owner value “not set yet” gives `owner`. Explicitly unreviewed
text or a draft answer gives `check`. Check-only items sort last in the
default Help view.

## Addresses

The existing problem, Q&A and research routes keep their bodies and anchors.
Other pages use the public key, such as `/en/ideas/i-017/`.
`site/item-redirects.yml` freezes the former ITEMS-01 title slugs.
Keep FAQ source keys and proposal question ids stable. The old Markdown
proposal without ids uses question positions, so append there and preserve
the numbering. English-only answers are marked on Persian lists.

The kind switch links Problems, Questions and Ideas. Open is the default.
For example, `/fa/problems/?tab=help&area=science&needs=sources&sort=new&page=4`.
New and Active count open items within the window in site/items.yml.
Empty tabs and open subsets equal to Open stay accessible by URL only.
Closed shows completed and set-aside items.
Filters use q, area, project, topic, status, needs, lang, checked, origin
and person. Repeat a facet to match any value within it. Different facets
must all match. Sort values are active, discussed, help, new, old and linked.
Discussed uses descending public reply count. Help puts open requests first,
then items needing only review, then everything else. Ties keep release order.
The area tree
at map=1 shows the visible page and selection size, with a link to Explorer.
The item breadcrumb restores a local list URL and row from the from parameter.
Without scripts, browse/ holds areas with topic and state intersections,
single values, sorts and numbered
pages of 50. The old long map text is at idea-map/archive/.

## Offline checks

Run `python3 -B tests/test_items_index.py` with NODE pointing to Node for
the client checks. It builds 10,000 normalized fixture rows per kind in both
languages. The first-visit gzip measurement includes HTML, labels, CSS and
JavaScript before the shared shell. Per-kind limits in tools/perf_budgets.yml
warn when the optional query service should be considered. No service starts.

See [the v2 design](../design/items-at-scale-v2.md) for the read-only SQLite
compiler, loopback runner, million-record benchmark, review evidence and
rollout decisions. `python3 -B tests/test_item_browse.py` compares the two
readers without starting a listener.

Run `python3 -B tests/pw_items.py` with Playwright and cached Chromium for
route-intercepted mobile and desktop checks, including a fourfold CPU slowdown.
The integrated landing journey is in tests/pw_journeys.py.

## Decisions for the author

Public raising and discussion remain closed. Only the explicit scratch
build flag `--preview-raise` adds a local duplicate search and a form with
no submission. Browser bookmarks and follows work locally. SEARCH-01 adds
Atom feeds for eligible items and public list views. The query service and
curated collections remain off pending review.
