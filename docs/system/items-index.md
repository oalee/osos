# Public item index

AI draft, not reviewed by a person.

Run `python3 -B tools/items_index.py DIST` on a clean, unpublished build after
`ideas.py`, the reader, both problems passes and `papers.py`. The final hook
runs before top bar injection. It reads `api/graph-views.json` and
`api/papers.json` from that build. Use a checkout pinned to the intended
revision with full Git history. The normal release pipeline makes the result
available under `site/_build/html`. Never point this command at a live symlink.

## Public JSON

`/api/items.json` is a UTF-8 array sorted by descending update date.
`/api/items/{kind}.json` contains the same rows for one singular kind.
Missing dates sort last. Use the root-relative English URL as the row key.

| Field | Type and meaning |
| --- | --- |
| kind | `idea` (includes explorations), `decision`, `proposal`, `problem` or `question` |
| title, summary | English text and single-line abstract of at most 165 characters |
| title_fa, summary_fa | Persian text or null. A translated abstract can link to English-only material. |
| status | Source status, stage or exploration outcome. Paper questions with an open part stay open. |
| projects, topics | Arrays of distinct public titles. An empty array means no known association. |
| created, updated | ISO calendar dates or null. First and last Git committer days for the source, with section comparisons for decisions and explorations and line changes for idea wording. Questions within one paper or proposal share file dates. Multiple answering papers contribute the earliest and latest days. |
| counts | Integer fields `answers`, `linked`, `facts`, `positions`, `contributors`. Counts cover recorded answers including answering decisions and non-open paper answers, distinct adjacent indexed items in either direction, problem facts, statements and distinct public credits. |
| languages | Available detail languages, `en` and optionally `fa`. Some source material has only a translated summary. |
| review | `draft` means AI draft without evidence of human review. `reviewed` requires explicit person review or checked or accepted Q&A answers with named checkers. Acceptance of an idea alone does not certify the text. |
| url | Canonical index destination. Replace the first `/en/` with `/fa/` for a Persian twin when available. |

The graph builder combines the decisions and exploration ledgers with map
records, idea wording, proposal pages and approved contributions. Technical
issues and hidden records stay out. Only confirmed idea-to-problem mappings
add links. The index also reads problem YAML, standalone Q&A, proposal
research questions (structured YAML or the Markdown research section),
public case questions and the papers hook's merged questions. FAQ lists
refer to existing questions. The decision-derived Q&A stays one row with
its legacy pages intact. Public credits include record keepers. No editor
data, Git identities, private messages or collaboration changes are needed.

## Routes and styling

Both languages have `ideas/` (ideas, decisions and proposals), `problems/`
and `questions/`. Existing detail pages keep their bodies. Records without
a plain address receive a summary under the list's `entry/<title-slug>/`.
Changing a title can change that address. Duplicate addresses stop the build.
The map stays available with a link to Ideas. History opens the public forge.
Follow uses the site Atom feed, which covers site activity broadly.

Static navigation offers 50 rows per page, `page/2/` onward and `browse/`
for individual facet and sort pages. JavaScript enables combinations and
text search, e.g. `/en/ideas/?q=science&kind=idea&status=proposed&sort=linked`.
Other parameters are `project`, `topic`, `language`, `reviewed` (draft or
reviewed) and `page`. Counts ignore the current facet's own selection.
Search folds Arabic and Persian letter variants and spacing. Sort values
are `recent` (updated), `newest` (created), `linked` (descending link count)
and `help` (unreviewed first, then unanswered, then fewer contributors).
The detail breadcrumb restores the local list address from `from`.

Fable can style `.items`, `.item-filter`, `.item-total`, `.item-list`,
`.item-row`, `.item-summary`, `.item-meta`, `.item-kind`, `.item-status`,
`.item-review`, `.item-project`, `.item-counts`, `.item-pages`,
`.item-back` and `.item-context`. Keep static and enhanced rows consistent.
Persian UI and abstracts use `locales/fa/LC_MESSAGES/items.po` and the
existing translation parser alongside source translations.

## Offline verification

Run `python3 -B tests/test_items_index.py` with optional `NODE` pointing
to Node for the client simulation. `python3 -B tests/items_fixture.py`
prints 5,000 synthetic rows. The timed test covers JSON, bilingual lists,
all static facet and sort pages and pagination from normalized rows. Its
budgets are 15 seconds, 100 KB raw and 15 KB gzip for the first English
list before shared shell injection. Browser layout and full site build
time require separate integration checks.

When the reader Q&A hook is present, the index also reads its curated
`site/reader-questions.yml`. It includes the additional FAQ answers and
only the public paper entries selected by the papers hook. Plain-language
questions and their corresponding research questions link to one another.
