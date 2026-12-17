# L2 · One paper, several ways in

AI draft, not reviewed by a person. Research 2b, paired with the paper workspace §2.

## A reading path

Keep the existing canonical reader, even at /en/wlf-paper/ and /en/osos-paper/. Papers lists studies with one sentence each. On the reader show the title, review state, a jump to the academic text and a language switch. Reserve one slot for Claude’s bar. In short gives the question or takeaway and limits. A labelled level control orders real destinations, with secondary material and unavailable formats in disclosures. Never make someone select a level to read. A PDF belongs beside the text only once a public version exists.

| Choice | First destinations | Next |
|---|---|---|
| New to the subject | Summary, study film, case or plain explanation | Topic and lesson |
| Some background | Lesson, topic, questions | Methods and text |
| Expert | Academic text, methods, code, Git history | Questions and supporting explanations |

Prefer the selected language within a level. Show other languages explicitly when no match exists. Never silently translate a manuscript. Keep every available format reachable. Use page-local selection and carry level across the hub language link, without accounts or tracking. Without scripts retain normal links in default order. Use one column at 375, logical margins and wrapping, a bounded reading measure at 1366, isolated English fragments in RTL, keyboard controls and print without navigation.

Research questions lead to each paper’s answer or open status and back to its section. The project owns code, data access conditions and Git. Link public contributor profiles only by approved role. Each linked idea opens its own record with Brought · Evidence · Doubted · Carried on. For each stage show the public contribution or an explicit empty stage when known. Unknown is unavailable. The bar carries the separate paper life strip, reviews, errors and changes. No local invented counts.

## Catalog and current inventory

Normalize site/projects/<slug>/paper.yml and legacy site/map/papers.yml by slug. Keep source, code, status, title, summary and questions unchanged for existing consumers. Add title_fa and summary_fa for the short introduction. These are AI drafts. Example artifact references follow.

```yaml
artifacts:
  - {kind: video, id: wlf-propaganda, languages: [en], levels: [new]}
  - {kind: learn, id: propaganda-study-wlf, languages: [en, fa], levels: [background]}
```

One entry per destination. kind selects the resolver, id is the public slug, languages lists candidate editions, levels selects preferred audiences. Check built targets. Videos also require a layman record in site/projects/video-explanations/videos.yml with an allowed language stem in video/publish.txt. Use background-video for related context. Resolve case via case.yml and case.fa.yml, topic via site/wiki/wiki-*.md, learn via site/learn/paths.yml. A route can have partial translation. Future wiki-plain and wiki-technical require paper-specific Learn targets. Future person references require approved site/people profiles and roles, idea references require public record keys. No inference from project membership. PDF and review state come from the bar. Missing entries mean no verified link.

| Paper | Available | Limits |
|---|---|---|
| WLF | EN and FA reader routes, explainer, case, methods, data description, propaganda topic and study lesson. EN study video | FA film missing. Keep raw data private and omit Git, identifying dates, people and PDF |
| Platform design | EN reader, FA route with English material, project and Git, open science topic and lesson, EN/FA platform pilot and earlier EN introduction | Films explain the platform. No verified paper film or dataset |
| Civic technology | Branch EN manuscript, synthetic example code and revision history, open science topic and lesson | FA hub only. No paper film, study dataset or translated manuscript. Recheck summary when Claude replaces text |

All three have English research questions and short summaries. Add FA introductions. No confirmed two-level paper wiki, versioned PDF, public review feed, approved person or idea mapping in this branch. Existing people-of-science pages are educational biographies. Do not assign those people to papers.

## Contracts requested from Claude

1. C1/C3 and EDITOR-02 AMEND take precedence over workspace §2.3. Mount on one `<div id="paper-bar" data-paper="<slug>"></div>`. Claude supplies script, styles and /api/papers/<slug>/activity.json with approved counts, version, public URLs and life totals only. No names or thread text. Hide empty tabs and unauthorized actions. Missing feed leaves Read intact. Keep answered questions separate from discussion.
2. C2 agree on explicit manuscript labels and migration of legacy fragments. Use s-<section> and p-<section>-<n> within a version and language. Claude resolves moved comments privately and owns PDF parity.
3. C5/C10 confirm catalog fields, approved idea links, stage data, person roles, public data policy and manuscript summary changes. Preserve Q&A. Claude owns Learn destinations and translation freshness under C8. Confirm topbar twins and English-only question routes.
4. C4/C6 confirm hook runs after reader, projects, videos and Learn, before search and bar injection. Claude checks release privacy including pre-existing Git links, responsive rendering, and native Farsi review. No new writing endpoint.
