---
title: "Import scientific knowledge from Wikipedia: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/40-opus-wiki-import-proposal-seed.md
    human_reviewed: false
---

# Wikipedia import: method, budget, risks and claims

**This page gives the method, the cost calculation, the risks and every claim behind the [Wikipedia import proposal](wiki-import.md), with sources and counter-claims.** All prices and counts were checked on 2026-12-09.

## 1. Scope options

| Scope | How the articles are chosen | Count | Source |
|---|---|---|---|
| **A. Main topics (about 100)** | Every topic already on the Open Science map that has a matching Wikipedia article, plus the branches and disciplines in Wikipedia's "Branches of science" and "Outline of academic disciplines" (formal, natural, social and applied sciences, humanities, and disciplines such as physics, biology, economics, linguistics). Topics with no clean match (the five schools of open science, research methods, consensus measurement) stay map-only. | 96 pages | The seed, 2026-12-09 |
| **B. Science subset (about 5,000)** | The science-related sections of Wikipedia's *Vital articles, level 4* (5,022 articles, C5), merged with Wikidata items that are an "academic discipline" (Q11862829) and have an English article (2,028, C6), without duplicates | about 5,000 | C5, C6 |
| **C. All science and scholarly articles** | Wikipedia's own topic labels (the ORES "articletopic" model, searchable as `articletopic:`): STEM alone, or STEM plus society, education, philosophy and religion, and politics and government | 1,137,127 to 1,778,063 | C4 |

The counts for C overlap with biographies and include many short articles, for example on single species. They are an upper bound for "everything scientific", not a target.

## 2. Licence

- Wikipedia text is CC BY-SA 4.0, and most of it also GFDL (C1). A reuser must credit the authors, say that the text was changed, include a licence notice, and license changes under CC BY-SA 4.0 or later (C1). A link to the article is generally accepted as credit (C2).
- **How Open Science marks imported pages.** Each page sets `license: CC-BY-SA-4.0` in its front matter, quotes Wikipedia's text in a quotation block, and under it names the article, links the **exact revision** that was copied, links the page history as the list of authors, and says "Text from Wikipedia, not written by Open Science". Open Science additions on the same page (plain version, connections) are adaptations and are CC BY-SA 4.0 too.
- **Kept apart from CC-BY content.** Imported pages live only under `site/wiki/` (URLs `/en/wiki-<topic>/`) and their raw data under `data/wiki/`. No Wikipedia text is copied into CC-BY pages; those link to the wiki page instead. The site licence stays CC-BY 4.0 for everything else.
- **Not covered:** images and non-free content on Wikipedia have their own licences (C1). The import takes text only.
- **To check by a person (D2):** whether the quotation block plus revision link plus history link meets the attribution terms for every page type, and whether the GFDL dual licence matters for Open Science.

## 3. Method

**Fetching.** Scopes A and B use Wikipedia's REST page summary endpoint (`/api/rest_v1/page/summary/<title>`), which returns the lead text, the revision id and the Wikidata id in one call. Fuller text for deeper versions comes from the Action API. Etiquette (C7): one request at a time, a delay between requests (the seed uses one second), a back-off on errors, and a User-Agent that names the tool and gives a contact URL but no personal data: `OSOS-wiki-seed/0.1 (open science platform; +https://ososcience.duckdns.org)`. Scope C does not crawl the API: it uses the official dumps, about 26 GB compressed for the article text (C8), or fetches single pages on demand and caches them.

**Topic hierarchy.** `broader` links come from Wikidata ("subclass of", "part of", "facet of") and from Wikipedia's outlines, mapped to existing Open Science topics. At most two broader topics per node, as the map rules require. In the seed they were set by hand following "Branches of science".

**Reproducibility.** Every fetched response is stored as JSON in `data/wiki/<topic>.json` with the request, the time and the User-Agent. The script is `tools/wiki_seed.py` (Python standard library only): `fetch` gets the data, `write` makes the pages, the wiki index and the map fields.

## 4. How it fits the map and the wiki

- **Map.** Each article is a topic node (`topic/<id>`) with a one-line definition, a level (1 discipline, 2 field, 3 concept), `broader` links, and two new fields: `page` (the Open Science wiki page) and `wikipedia` (the article). Records, projects, proposals, claims and works connect to topics with `about`, as before.
- **Wiki page.** Wikipedia's lead summary with attribution, then the Open Science layers: "In plain words" (AI draft until reviewed), "Connections in Open Science" (generated from the map), "Go deeper" (Wikipedia and sources already on the map). Later: a reader setting for length and difficulty on the same page (design document, section 1a), related bugs, claims and proposals, and the page's history.
- **At scale** the map never shows everything; each page shows its neighbourhood, and search finds the rest (design document, section 5).

## 5. Updates

`tools/wiki_seed.py fetch --refresh` refetches. A planned diff step (D4) compares the new revision with the stored one, and if Wikipedia's text changed, writes the change as a Git commit that names both revisions. Plain versions whose source changed are marked "source changed since review" until re-checked. Every state stays in Git.

## 6. AI-derived content and its cost {#budget}

**What AI writes per article:** a plain version, a shorter and a deeper version for the length and difficulty setting, and suggested map links. **Per main topic (A, and the top 500 of B):** a short lesson with a five-question quiz.

**Unit prices (C9)**, US dollars per million tokens, input / output: Claude Sonnet 5.5 \$2 / \$10, batch \$1 / \$5; Claude Opus 5.5 \$4 / \$20, batch \$2 / \$10; Claude Haiku 5.5 \$0.10 / \$0.50 for prompts up to 100,000 tokens.

**Tokens per article (assumptions, not measured):**

| Case | Model and mode | Input | Output | Cost per article |
|---|---|---|---|---|
| Low | Sonnet 5.5, batch: lead only, one pass | 2,000 | 600 | \$0.005 |
| High | Opus 5.5, standard: full article, three versions, then an AI self-check against the source | 27,000 | 4,000 | \$0.188 |
| Lesson, low | Sonnet 5.5, batch | 6,000 | 1,500 | \$0.0135 |
| Lesson, high | Opus 5.5, standard | 15,000 | 4,000 | \$0.14 |

**Cost table per scope**

| Item | A (about 100) | B (about 5,000) | C (1.14 to 1.78 million) |
|---|---|---|---|
| Wikipedia API or dumps | free | free | free (dumps) |
| AI, articles | \$0.50 to \$19 | \$25 to \$940 | \$5,686 to \$334,276 if done for every article |
| AI, lessons | \$1.35 to \$14 (100 lessons) | \$6.75 to \$70 (500 lessons) | none planned; on demand |
| **AI total** | **\$2 to \$33** | **\$32 to \$1,010** | **\$5,686 to \$334,276**, or on demand: about \$57 to \$3,343 if 1 % of articles are ever opened |
| Storage | under 1 MB | about 35 MB | 26 GB compressed dump (C8) plus a database several times larger (not measured) |
| Engine | MyST static pages, as now | Pages generated from data by a small script or rendered by the Explorer from `/api/` JSON | On-demand rendering from the API or dump with a cache, or a MediaWiki import of the dump |
| Hosting per year | €0 extra (current server) | €0 to €204 (current server, or a 2 vCPU, 4 GB server at €16.99 a month, C12) | €204 to €1,026 (4 GB to 24 GB servers at €16.99 to €85.49 a month, C12) |
| Human review | 100 × 25 to 50 min = **42 to 83 h** | 10 % sample of articles plus all 500 lessons: **210 to 420 h**; full review 958 to 1,917 h | 0.1 % to 1 % sample at 10 to 20 min: **190 to 5,927 h** |
| Review cost | hours × rate **not yet set** | hours × rate **not yet set** | hours × rate **not yet set** |

**Why not MyST for B and C.** MyST builds every page on every build. The current site has a few dozen pages; how build time grows to 5,000 or a million pages has not been measured (assumption, to be tested in D5). A wiki engine such as MediaWiki is built for millions of pages, and an on-demand renderer only stores what is read.

**What the seed actually used (2026-12-09).** About 140 requests to Wikipedia and Wikidata (96 summaries plus title, count and licence checks), at no cost. The plain versions (about 6,000 words) were written by claude-opus-5-5 inside a Claude Code session; the session's token use was not metered by the script and is not recorded here. At list price the drafting alone (about 10,000 output tokens) would be about \$0.20 on Opus 5.5; the whole session, with research and code, cost more.

## 7. Verification

AI-simplified science must be checked before it counts as reviewed ([osos/Q-011](../../decisions.md#q-011), [osos/I-005](../../decisions.md#i-005)). Until a process exists: every plain version says "AI draft, not yet checked by a person"; the high-cost option adds an AI self-check against the source, which reduces but does not remove errors (C10); reviewers check each sentence of the plain version against the quoted source and record a verdict in Git; contested topics (politics, health) get two reviewers.

## 8. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Licence mistakes | Wikipedia text published as CC-BY; missing attribution | Separate folder and licence field; attribution block generated, never typed by hand; D2 review |
| Drift from source | Wikipedia changes; the Open Science copy and plain version become outdated | Revision link on every page; sync and diff (D4); "source changed" flag |
| Errors in Wikipedia | Wrong facts repeated (C11) | Link the exact revision; corrections go upstream to Wikipedia too |
| AI errors | Plain version says something the source does not (C10) | AI-draft label; human review; Q-011 |
| Scale | Builds too slow; map unreadable; API overuse | Engine per scope; neighbourhood views; dumps instead of crawling (C7, C8) |
| Quality and bias | Wikipedia's coverage of non-Western science is thinner | Note gaps; add sources; later scopes in other languages |
| Cost overrun | Prices change | Batch mode; spending cap; costs reported as measured |

## 9. Open questions

- Which review process and rate? ([osos/Q-011](../../decisions.md#q-011); rate not set)
- Should Open Science also take Wikipedia's categories, or only Wikidata, for `broader`? Categories are messy; Wikidata is cleaner but sparse for some fields.
- Farsi: Persian Wikipedia has its own licence notice and different articles; not in scope until English is stable (osos/D-021).

## 10. Claims {#claims}

Each claim is a node on the map that supports this proposal. Counter-claims and limits are in the last column.

| ID | Claim | Source (checked 2026-12-09) | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | Wikipedia text is licensed CC BY-SA 4.0 (most also GFDL); reusers must credit the authors, indicate changes, include a licence notice and share changes under CC BY-SA 4.0 or later. Non-free images and quotations are excluded. | [Wikipedia:Copyrights](https://en.wikipedia.org/wiki/Wikipedia:Copyrights) | Some text is CC BY-SA only, not GFDL. The policy page is not legal advice. | [claim/wikipedia-cc-by-sa](https://ososcience.duckdns.org/explore/#/map?focus=claim/wikipedia-cc-by-sa) |
| C2 | A link back to the article is generally thought to satisfy Wikipedia's attribution requirement. | [Wikipedia:Copyrights](https://en.wikipedia.org/wiki/Wikipedia:Copyrights) | "Generally thought" is not a guarantee; Open Science also links the history as the author list. | [claim/wikipedia-link-attribution](https://ososcience.duckdns.org/explore/#/map?focus=claim/wikipedia-link-attribution) |
| C3 | English Wikipedia had 7,275,588 content pages on 2026-12-09. | [Special:Statistics](https://en.wikipedia.org/wiki/Special:Statistics) | A snapshot; Pew Research gives "around 7 million". | [claim/enwiki-size](https://ososcience.duckdns.org/explore/#/map?focus=claim/enwiki-size) |
| C4 | Wikipedia's topic model labels 1,137,127 English articles STEM, and 1,778,063 STEM, society, education, philosophy and religion, or politics and government. | [Wikipedia search API, `articletopic:stem`](https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch=articletopic:stem&srinfo=totalhits&srlimit=1&format=json) | Machine labels, overlapping, include biographies and stubs; "scientific" is wider or narrower depending on definition. | [claim/enwiki-science-articles](https://ososcience.duckdns.org/explore/#/map?focus=claim/enwiki-science-articles) |
| C5 | Wikipedia's Vital articles level 4 has 10,011 articles; its science-related sections (philosophy and religion, society and social sciences, biology and health, physical sciences, mathematics, technology) hold 5,022. | [Vital articles, level 4](https://en.wikipedia.org/wiki/Wikipedia:Vital_articles/Level/4) (table updated 2026-11-30) | Editors' selection, not a neutral sample; includes religion. | [claim/vital-articles-science](https://ososcience.duckdns.org/explore/#/map?focus=claim/vital-articles-science) |
| C6 | Wikidata has 4,639 items that are an instance of "academic discipline" (Q11862829); 2,028 have an English Wikipedia article. | [Wikidata Query Service](https://query.wikidata.org/) (query `WIKIDATA_DISCIPLINES_QUERY` in `tools/wiki_seed.py`; run 2026-12-09) | Direct instances only; subclasses not counted. | [claim/wikidata-academic-disciplines](https://ososcience.duckdns.org/explore/#/map?focus=claim/wikidata-academic-disciplines) |
| C7 | API clients should send an informative User-Agent with contact information (an email, a website or a wiki user), make requests in series, and use `maxlag` for non-interactive tasks; bulk data has faster routes than the API. | [API:Etiquette](https://www.mediawiki.org/wiki/API:Etiquette); [User-Agent policy](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy) | The REST API's own rate limits were not found on the pages checked. | [claim/wikimedia-api-etiquette](https://ososcience.duckdns.org/explore/#/map?focus=claim/wikimedia-api-etiquette) |
| C8 | The English Wikipedia article dump of 3 December 2026 is 26,008,885,529 bytes (about 26 GB) compressed. | [dumps.wikimedia.org/enwiki/latest](https://dumps.wikimedia.org/enwiki/latest/) | Uncompressed size and database size not measured. | [claim/enwiki-dump-size](https://ososcience.duckdns.org/explore/#/map?focus=claim/enwiki-dump-size) |
| C9 | Claude Sonnet 5.5 costs \$2 / \$10 per million input / output tokens, Opus 5.5 \$4 / \$20, Haiku 5.5 \$0.10 / \$0.50 (prompts up to 100,000 tokens); the Batch API halves these. | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Prices change; newer models use a tokenizer with about 30 % more tokens for the same text. | [claim/claude-prices-2026-12](https://ososcience.duckdns.org/explore/#/map?focus=claim/claude-prices-2026-12) |
| C10 | Language models can produce fluent text that is not faithful to its source ("hallucination"). | Ji et al. 2023, [Survey of Hallucination in Natural Language Generation](https://doi.org/10.1145/3571730) | Rates differ by model and task; newer models may err less; not measured for Open Science's task. | [claim/llm-hallucination](https://ososcience.duckdns.org/explore/#/map?focus=claim/llm-hallucination) |
| C11 | In a 2005 comparison of 42 science articles, experts found Wikipedia about as accurate as Encyclopaedia Britannica, with more errors per article (about four against three). | Giles 2005, [Internet encyclopaedias go head to head](https://doi.org/10.1038/438900a) | Britannica disputed the method in 2006; the study is old and covered science only. Paper metadata checked on Crossref; the error counts were not re-read on 2026-12-09 because the paper is paywalled. | [claim/wikipedia-science-accuracy](https://ososcience.duckdns.org/explore/#/map?focus=claim/wikipedia-science-accuracy) |
| C12 | Hetzner cloud servers in Helsinki cost €16.99 (2 vCPU, 4 GB, 80 GB), €30.49 (4 vCPU, 8 GB, 160 GB), €59.49 (8 vCPU, 16 GB, 320 GB) and €85.49 (12 vCPU, 24 GB, 480 GB) a month, excluding VAT. | [Hetzner Cloud, regular performance](https://www.hetzner.com/cloud/regular-performance/) | Other locations cost more; the current Open Science host may differ ([osos/Q-008](../../decisions.md#q-008)). | [claim/hetzner-prices-2026-12](https://ososcience.duckdns.org/explore/#/map?focus=claim/hetzner-prices-2026-12) |

**Assumptions that are not claims** (to be measured, not cited): tokens per article (section 6); review minutes per article; the build time of MyST at 5,000 pages and more.

**Next:** back to the [overview](wiki-import.md), or open the [wiki](../../wiki.md).
