# Platform options: is MyST the right foundation?

**Decision record proposal.** Proposed as question `osos/Q-0xx` "Which software carries the reading layer?" with a proposed answer (decision `osos/D-0xx`) at the end. Numbers are assigned when the author records it. **The author decides; nothing here is decided.**

- **Status:** draft, 2026-12-09. Written by AI (claude-fable-5-2). Not reviewed by a person. A desk comparison from documentation and repositories; **no candidate was installed or tested for this document.** Where a fact was not checked, it says so.
- **Asked by the author:** "i dont know if MyST is the best solution for this thing we want? maybe more wikipedia like? but dont be biased based only on me".
- **Companion:** [UX.md](UX.md) (goal, personas `P-x`, stories `US-x`, the item page in section 9.3).

## 1. The question, taken apart

"MyST or something more like Wikipedia" mixes three separate things. They have different answers.

| What "Wikipedia-like" can mean | Does it need MediaWiki? |
|---|---|
| **The reading experience:** an article first, a lead paragraph, links in the text, a history tab, a talk tab, a language link | No. This is page design (UX.md section 9.3). Any candidate can do it |
| **The editing model:** anyone presses "edit" in the browser, changes are live, others watch, discuss and revert | Largely yes. This is what MediaWiki is uniquely good at, with twenty years of moderation tools behind it |
| **The data model:** structured facts with references (Wikidata) | Only if adopted as Wikibase; otherwise no |

OSOS also has four kinds of content that need different things, and no single tool is best for all four:

| Layer | What it needs most |
|---|---|
| **Papers and long-form research** | Citations, cross-references, figures, PDF and journal formats |
| **Item pages** (topics, records, claims, projects; later 100,000 of them) | Generated from structured data; a reader setting; two languages; embedded views |
| **Views** (map, goal tree, timelines, arguments) | Interactive components over an API |
| **Writing, review, proposals, discussion** | Browser editing by non-technical people; comments; moderation |

## 2. Requirements

From the goal (accessible knowledge), DESIGN.md and UX.md.

| ID | Requirement | Source |
|---|---|---|
| R1 | Git is the record: every revision of everything, comparable and restorable | DESIGN.md principle 1 |
| R2 | Multilingual as a setting, with right-to-left Farsi and fallback to English | DESIGN.md section 11; US-06 |
| R3 | Reader setting for length and difficulty on the same article | UX.md section 5.4; US-11 |
| R4 | Claims and records as structured data with IDs, typed links and an API | DESIGN.md sections 4, 5a; US-25, US-91 |
| R5 | Map, goal view, timelines, argument views on the same items | UX.md section 8 |
| R6 | Collaborative writing and review without Git knowledge | US-30–US-35 |
| R7 | Proposals and feedback from non-experts, without an account at first | US-35, US-70 |
| R8 | Scale: about 100,000 topics and 10,000 projects | DESIGN.md principle 5 |
| R9 | Open source, self-hostable, kept running by one person now | Author's situation |
| R10 | Papers: citations, figures, PDF, "cite this version" | US-24 |
| R11 | Provenance and review status on every page; privacy gate before publish | DESIGN.md principles 2, 6 |

## 3. Candidates

Licences are from each project's repository on 2026-12-09.

| Candidate | What it is | Licence |
|---|---|---|
| **MyST** (mystmd), current | Static site and document builder for scientific writing; Markdown in Git | MIT |
| **Quarto** | Static publishing system for scientific and technical documents; Markdown in Git | MIT |
| **MediaWiki** (+ Wikibase or Semantic MediaWiki) | The wiki engine of Wikipedia: PHP application with a database | GPL-2.0-or-later |
| **Wiki.js** | Wiki application (Node.js, database) | AGPL-3.0 |
| **Knowledge bases:** BookStack, Outline, Docmost | Team documentation applications with browser editors | BookStack MIT; Docmost AGPL-3.0; Outline Business Source License 1.1 (not open source) |
| **Docs frameworks:** Docusaurus, Astro Starlight | Static site frameworks for documentation; Markdown in Git | MIT (Starlight verified; Docusaurus not re-checked here) |
| **Custom reader** | A purpose-built site (for example Astro, SvelteKit or plain templates) over the existing JSON and Git API | Own code; frameworks MIT |
| **Hybrids** | Git and data as the source, with different renderers per layer; or Git mirrored into MediaWiki | mixed |

## 4. Fit per requirement

Scale: ● good fit out of the box · ◐ possible with work · ○ poor fit or against the grain · ? not verified.

| | R1 Git record | R2 Languages, RTL | R3 Reader setting | R4 Structured data | R5 Views | R6 Writing, review | R7 Proposals by anyone | R8 Scale | R9 One maintainer | R10 Papers | R11 Provenance, gate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MyST (as now) | ● | ◐ own gettext pipeline | ◐ custom | ◐ generated pages | ◐ outside (Explorer) | ○ none | ○ none | ? | ◐ much glue code | ● | ● in the build |
| Quarto | ● | ◐ | ◐ custom | ◐ generated pages | ◐ outside | ○ | ○ | ? | ◐ | ● | ● in the build |
| MediaWiki | ○ revisions live in a database | ● | ◐ custom extension or separate pages | ◐ plain; ● with Wikibase or SMW | ◐ gadgets or outside | ◐ wiki editing, talk pages; not paper review | ● for editing; forms via extensions | ● | ◐ server, upgrades, spam | ○ | ◐ must be rebuilt as wiki process |
| Wiki.js | ◐ Git sync (v2); v3 not verified | ◐ ? | ○ custom | ○ | ○ outside | ◐ | ◐ | ? | ◐ | ○ | ◐ |
| BookStack, Docmost | ○ database | ◐ ? | ○ | ○ | ○ | ◐ editor and comments | ◐ needs accounts | ? | ● simple to run | ○ | ○ |
| Docusaurus, Starlight | ● | ● | ◐ custom component | ◐ generated pages | ● components in pages | ○ | ○ | ? | ● | ○ | ● in the build |
| Custom reader on the API | ● | ◐ to build (standard libraries) | ● designed for it | ● | ● | ○ separate tool | ◐ form endpoint | ● if built for it | ◐ own code to maintain | ○ | ● in the build |

Notes behind the marks:

- **MyST.** Exports PDF, LaTeX, Typst, Word, JATS and MECA [P1]: the strongest candidate for papers. Two bundled site themes, configurable by options and CSS; custom themes are possible but are a development project [P2]. Its documentation for site templates does not mention multilingual sites [P2]; OSOS already carries its own translation pipeline (about 700 lines in `i18n/`) and post-build scripts to fill that gap. The sidebar-and-book layout is what makes the site "feel like software documentation", which the author noticed early (direction, 13:12).
- **Quarto.** Same category as MyST: excellent for papers, no reading layer of the kind OSOS needs. Document language is supported; the language page describes neither right-to-left handling nor a multilingual site with a switcher [P3]. Moving from MyST to Quarto would cost a migration and solve none of the open problems.
- **MediaWiki.** Proven at the largest scale there is, with real multilingual and right-to-left use and a translation workflow (Translate extension, used by translatewiki.net, KDE and others) [P4]. Needs PHP 8.3+ and a database server [P5]. Revision history lives in the database, not in Git: this conflicts with principle 1 unless the principle is changed or a sync is built. Wikibase adds structured data on top and "you can't have Wikibase without MediaWiki"; self-hosting means the Wikibase Suite, Docker and a separate query service, and its own primer calls the data model "not for the faint of heart" [P6]. There is no built-in reading-level control; Wikipedia solves "simpler" with a separate wiki (Simple English Wikipedia), which is exactly the separation OSOS wants to avoid.
- **Wiki.js.** Version 2 offered Git storage sync. Version 3 is now released and changing fast (3.6 to 3.9 within three weeks of this document, per its release list); whether Git sync, right-to-left and page translation are solid in v3 was **not verified**. A fast-moving application is a maintenance risk for one person. AGPL.
- **BookStack, Outline, Docmost.** Pleasant editors for teams. Content lives in a database, with no Git record, no structured claims, no public-reading focus. Outline's licence is not open source. Docmost is already in the editor comparison (`osos/Q-002`), which is the right place for it: as a writing tool, not as the public site.
- **Docusaurus, Starlight.** Built-in multilingual routing, right-to-left and fallback to the default language with a notice (Starlight) [P7]; right-to-left locales and Git-based translation workflows (Docusaurus) [P8]. Interactive components can sit inside pages, which suits the views. But both are documentation themes: they bring the same sidebar-of-sections shape that UX.md proposes to remove from item pages, and MyST-specific syntax (citations, cross-references, directives) would not carry over.
- **Custom reader.** Fits the item page exactly because it is built for it, and OSOS already has the hard half: the graph, the JSON API and a view application (the Explorer). The cost is owning the code. This is a real risk for one maintainer, softened by the fact that AI workers write and maintain the code here, and that today's setup already contains substantial custom glue.

## 5. Cost, burden, risk

| Candidate | Cost to migrate from today | Maintenance burden | Main risks |
|---|---|---|---|
| MyST as now | None | Medium and growing: translation pipeline, post-build scripts and a second app must be kept in step with MyST releases | The reading layer keeps fighting the theme; reader setting and item pages are bolted on; build time at 100,000 pages unknown |
| Quarto | High (rewrite syntax, rebuild pipeline) for little gain | As MyST | Same limits as MyST |
| MediaWiki | High: convert content to wikitext or keep two formats; rebuild provenance, privacy gate, API and views as extensions or bots; change principle 1 | High for one person: server, database, upgrades, extensions, spam and vandalism control once editing opens | Two sources of truth (Git and wiki); design freedom limited by skins; papers do not fit |
| MediaWiki + Wikibase | Very high | Very high (several services) | Complexity far beyond current needs |
| Wiki.js / knowledge bases | Medium to high | Medium | Not built for public knowledge at scale or for structured claims; v3 churn (Wiki.js); licence (Outline) |
| Starlight or Docusaurus | Medium: content mostly ports; MyST features lost for papers | Low to medium | Documentation shape; papers need a second tool anyway |
| Custom reader + MyST for papers | Medium, and incremental: item pages first, then one layer at a time (UX.md section 12) | Medium: own code, but one codebase for header, search, item pages and views instead of three half-fitting ones | Scope creep; must stay small and static; needs tests |

## 6. Recommendation

**A hybrid, reached in steps. Do not migrate to MediaWiki now. Do not keep MyST for everything.**

1. **Source of truth stays as it is: Git plus structured data** (Markdown bodies, the graph, records as data, the JSON API). This is the real foundation, and it is independent of any renderer. It satisfies R1, R4 and R11 and keeps every other option open.
2. **MyST stays for papers and long-form research.** Here it is the better tool, plainly: citations, cross-references, figures and export to PDF, LaTeX, Word and JATS [P1]. Replacing it for papers would be a loss.
3. **The reading layer (home, item pages, records, search, settings) moves to a purpose-built static reader over the API,** which also hosts the views that are now the separate Explorer. This is where MyST fits worst: the reader setting, right-to-left as a first-class setting, 100,000 generated pages, one header with one search, embedded views, and a page that is not shaped like software documentation. Whether that reader is a custom MyST theme, an Astro-style static site or plain templates is an engineering choice to settle by a short trial (step 5), not by preference.
4. **Writing, review and discussion stay separate tools** chosen on their own merits (`osos/Q-002`, deliberation later), saving into Git.
5. **Before committing, run a two-day trial** of the same slice in the two or three serious options: the propaganda item page with the reader setting, Farsi right-to-left with fallback, the shared header with search, one embedded view, and a build of 100,000 generated pages. Compare: build time, page weight on a phone, lines of custom code, and tasks T3 and T4 with three people. Options: (a) MyST with a custom theme, (b) a custom static reader, (c) MediaWiki fed from Git by a bot. Record the result as the decision's evidence.

**On "more Wikipedia-like":** yes for the reading experience (article first, lead, links, history, talk, language), and UX.md section 9.3 already takes that shape. Not yet for the engine. The Wikipedia feel does not require Wikipedia's software; Wikipedia's software is required for Wikipedia's editing model, which OSOS has not opened.

### Deciding factors

| Factor | Points to |
|---|---|
| Git must remain the record (principle 1) | Against MediaWiki and the knowledge bases as the source |
| Reader setting, right-to-left, generated item pages, embedded views | A purpose-built reader, or a documentation framework, over MyST's themes |
| Papers with citations and PDF | MyST (or Quarto) |
| One maintainer | Against MediaWiki + Wikibase; for static builds; caution about custom code |
| 100,000 items | Unknown for every static option until measured; proven only for MediaWiki |
| Sign-up is closed; editing is by the author and AI workers through Git | No need yet for a wiki editing engine |

### What would change this recommendation

- **Open editing by many people becomes the priority** (hundreds of contributors editing topic articles in the browser, needing watchlists, talk pages, reverts and anti-vandal tools). Then MediaWiki becomes the strongest option for the wiki layer, because rebuilding that machinery would cost far more than adopting it. Principle 1 would be amended: the wiki's revision history is the record for articles, mirrored to Git.
- **Claims and consensus become a large, queried dataset** shared with other projects (for example linking to Wikidata). Then Wikibase earns its complexity.
- **The trial shows** that a custom MyST theme delivers the item page, the reader setting and right-to-left with less code than a separate reader. Then stay on MyST for everything and close this question.
- **Static builds cannot reach 100,000 pages** in acceptable time. Then item pages are rendered on request by a small server over the same API, or MediaWiki is reconsidered.
- **Nobody is available to maintain custom code.** Then prefer the most standard option even at a cost in fit (a documentation framework, or MediaWiki with a hosting provider).

### For the author to decide

1. Accept the split: Git and data as the foundation, MyST for papers, a purpose-built reader for the wiki layer?
2. Approve the two-day trial, and which options go into it?
3. Is open browser editing by the public wanted within the next year? This one answer moves the recommendation more than any other.

## 7. Sources (opened on 2026-12-09)

| | Source | Used for |
|---|---|---|
| P1 | MyST documentation, exporting documents. https://mystmd.org/guide/documents-exports | Export formats |
| P2 | MyST documentation, website templates. https://mystmd.org/guide/website-templates | Two themes, options, custom themes; no mention of multilingual sites; MIT |
| P3 | Quarto documentation, document language. https://quarto.org/docs/authoring/language.html | Language support; no description of right-to-left or a site language switcher on that page |
| P4 | MediaWiki, Extension:Translate. https://www.mediawiki.org/wiki/Extension:Translate | Page translation and who uses it |
| P5 | MediaWiki, installation requirements. https://www.mediawiki.org/wiki/Manual:Installation_requirements | PHP and database requirements |
| P6 | MediaWiki, Wikibase. https://www.mediawiki.org/wiki/Wikibase | What Wikibase is, self-hosting options, complexity |
| P7 | Starlight documentation, internationalization. https://starlight.astro.build/guides/i18n/ | Multilingual routing, right-to-left, fallback content |
| P8 | Docusaurus documentation, i18n introduction. https://docusaurus.io/docs/i18n/introduction | Right-to-left and Git-based translation; stated non-goals |
| P9 | Repository licence files and metadata on GitHub for mystmd, quarto-cli, mediawiki, requarks/wiki, BookStack, outline, docmost, starlight (via the public API and raw licence files) | Licences; Wiki.js release list |

Not verified, and marked "?" or stated above: Wiki.js version 3 features; build times at 100,000 pages for any static option; right-to-left quality in BookStack and Docmost; the Docusaurus licence; real-deployment figures for any candidate other than the well-known fact that Wikipedia runs on MediaWiki.
