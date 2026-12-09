---
title: "Collaborative writing and review editor: research proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/35-opus-write-real-project-proposals.md
    human_reviewed: false
---

# Collaborative writing and review editor

**Find an open-source editor where authors and reviewers write, comment and suggest changes together, with every version kept in Git.**

**Status:** active research (comparison running; decision pending, [Q-002](../../decisions.md#q-002)) · **Slug:** `collaborative-editor` · **Repository:** not created yet · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=collaborative-editor) · Funding: the author, for now

This is an open research proposal (CC-BY 4.0). Nothing here is final; corrections are welcome.

## 1. Summary

Papers on OSOS are written and reviewed in the open, so OSOS needs a writing tool that feels like "GitHub plus Overleaf": easy enough for a supervisor with no technical background, but with full version history underneath. Four self-hosted open-source editors were installed side by side and tested with the same sample chapter. No editor does everything; the choice is still open.

## 2. Problem

Social and computer scientists write together with co-authors, supervisors and reviewers. They need to:

- write at the same time, with citations, equations, figures and footnotes;
- comment on a sentence and suggest a change that the author accepts or rejects (OSOS decided that comments live inside the editor, [D-002](../../decisions.md#d-002));
- keep every version, and export to Git and to journal formats;
- write in Farsi and English, including mixed paragraphs;
- take part without a GitHub account ([D-003](../../decisions.md#d-003)).

The author asked for an "overleaf like ui so easy to write and collaborate, but under the hood git version controlled" and for an unbiased comparison ([Q-002](../../decisions.md#q-002)). Fidus Writer was the first candidate ([D-010](../../decisions.md#d-010)), but the author was not convinced.

## 3. What was compared

All four ran on one home server, with the same part of Chapter 1 of the author's paper: a title, two headings, citations, a labelled equation, a footnote and a chart.

- **Fidus Writer 4.1** (already running before the test)
- **Nextcloud 35 with Collectives 4.8 and Text 9.0**
- **Docmost** (AGPL community edition)
- **Overleaf Community Edition 6.3.4**

## 4. Criteria

Real-time editing; comments; suggestions (track changes with accept and reject); citations (BibTeX or Zotero); math; version history and restore; Word (DOCX) round trip; export to journal formats; a path into Git; Farsi right-to-left and mixed text; how hard it is for a non-technical supervisor to learn. How well each tool imported the sample was reported separately, because each tool got a different input format.

## 5. Findings so far

| | Fidus Writer | Nextcloud Collectives | Docmost | Overleaf CE |
|---|---|---|---|---|
| Comments | Yes (documented, not tested) | Yes (tested) | Yes (tested, with reply and resolve) | No (verified absent) |
| Suggestions / track changes | Menu present, not exercised | No | No | No (paid edition only) |
| Citations | Yes (BibTeX, citation styles) | No | No | Yes (BibTeX); Zotero sync paid only |
| Version history | Saved revisions | Versions tab | None found | History with labels |
| Export | HTML, LaTeX, JATS, DOCX, ODT, PDF and more | Markdown only | Markdown, HTML, DOCX | PDF, source ZIP |
| Git path | Export module present, not tested | None (files reachable over WebDAV) | None | Paid edition only |
| Farsi | Right-to-left runs work | Yes, per paragraph | Yes, automatic per paragraph | Only after extra TeX setup (XeLaTeX, xepersian) |
| Learning curve (estimate, not measured) | Moderate | Easy editor, complex platform | Easiest | Steep for non-technical people |

**In short:** only Fidus Writer combines comments, a track-changes feature and citations, but its test instance was overloaded and the reviewer test was not completed. Docmost and Nextcloud are the easiest to use but have no suggestions and no citations. Overleaf CE imports LaTeX perfectly but has no comments and no track changes in the free edition.

**Not tested anywhere:** two people typing at the same moment, a DOCX round trip with tracked changes, restoring a version, Zotero, and a real journal export. These are reported as "not tested", not assumed.

## 6. Decision pending

The question stays open ([Q-002](../../decisions.md#q-002)). Before a decision, the remaining tests must run on a healthy instance of each serious candidate, and at least one non-technical person must try the review flow. The decision will be recorded with its options, claims and counter-claims.

## 7. Deliverables

Months are counted from the restart of the comparison (M0, not set).

| ID | Deliverable | Acceptance criterion | Due |
|---|---|---|---|
| D1 | Comparison report | Every criterion above tested or marked "not tested" with a reason, for all four editors; published in Git with screenshots | done in draft; final at M1 |
| D2 | Completed tests | Two-person typing, reviewer comment, suggestion accept/reject, version restore and Farsi paragraph tested on each remaining candidate | M1 |
| D3 | User test | At least 3 people without technical background do the review flow; time and problems recorded | M2 |
| D4 | Decision record | A decision answering Q-002 with options, claims, counter-claims and who decided | M2 |
| D5 | Git bridge prototype | The chosen editor's document saved into a project repository with history | M3 |

## 8. Cost estimate

Self-hosting has no licence fees; the costs are hardware, disk, electricity and time.

| Item | Estimate | Basis |
|---|---|---|
| Server | Existing home server, no new purchase | Shared cost, split by the OSOS rule ([D-018](../../decisions.md#d-018), [Q-015](../../decisions.md#q-015)) |
| Disk for the test | About 9.7 GB (8.4 GB container images, 1.3 GB data), plus 2.5 GB for an automated browser used for checks | Measured in the comparison |
| Disk for one chosen editor in use | A few GB plus documents | Overleaf about 4.5 GB, Nextcloud about 1.5 GB, Docmost about 0.5 GB of images |
| Electricity | Not measured | To be logged |
| Public hosting later | Not decided ([Q-008](../../decisions.md#q-008)) | |
| Author's time | Hours logged, in-kind | Hourly rate not recorded yet |

## 9. Risks

- **No tool fits.** Then OSOS may combine tools (for example writing in one, reviewing in Git) or contribute the missing feature upstream.
- **Paid-only features.** Comments and track changes in Overleaf, and Zotero sync, are in the paid edition only; OSOS uses only open-source editions.
- **Maintenance.** Each editor brings databases and updates to look after; a small team can run one, not four.
- **Privacy.** Editors stay private while testing ([D-009](../../decisions.md#d-009)); account details are never published.
- **Bias.** The first candidate was chosen before the comparison; the report keeps failures first and marks estimates as estimates.

**Related projects:** supports [OSOS](../osos/osos-overview.md) and [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from from [prompt 35](https://ososcience.duckdns.org/provenance-files/prompts/35-opus-write-real-project-proposals.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/projects/collaborative-editor/collaborative-editor.md) · [AI provenance](../../provenance.md)*
