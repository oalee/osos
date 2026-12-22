---
title: "Collaborative writing and review editor: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/51-restructure-proposals-with-claims.md
    human_reviewed: false
---

# Collaborative writing and review editor: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](collaborative-editor.md).** The reasoning is in the [explanation](collaborative-editor-explanation.md).

## Findings so far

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

## Decision pending

The question stays open ([Q-002](../../decisions.md#q-002)). Before a decision, the remaining tests must run on a healthy instance of each serious candidate, and at least one non-technical person must try the review flow. The decision will be recorded with its options, claims and counter-claims.

## Deliverables

Months are counted from the restart of the comparison (M0, not set).

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Due | Meets | Status |
|---|---|---|---|---|---|
| D1 | Comparison report | Every criterion above tested or marked "not tested" with a reason, for all four editors; published in Git with screenshots | done in draft; final at M1 | not linked yet | In progress, AI draft: done in draft |
| D2 | Completed tests | Two-person typing, reviewer comment, suggestion accept/reject, version restore and Farsi paragraph tested on each remaining candidate | M1 | not linked yet | Planned |
| D3 | User test | At least 3 people without technical background do the review flow; time and problems recorded | M2 | not linked yet | Planned |
| D4 | Decision record | A decision answering Q-002 with options, claims, counter-claims and who decided | M2 | not linked yet | Planned |
| D5 | Git bridge prototype | The chosen editor's document saved into a project repository with history | M3 | not linked yet | Planned |

0 of 5 approved by a person.
<!-- /deliverables -->

## Cost estimate

Self-hosting has no licence fees; the costs are hardware, disk, electricity and time.

| Item | Estimate | Basis |
|---|---|---|
| Server | Existing home server, no new purchase | Shared cost, split by the Open Science rule ([D-018](../../decisions.md#d-018), [Q-015](../../decisions.md#q-015)) |
| Disk for the test | About 9.7 GB (8.4 GB container images, 1.3 GB data), plus 2.5 GB for an automated browser used for checks | Measured in the comparison |
| Disk for one chosen editor in use | A few GB plus documents | Overleaf about 4.5 GB, Nextcloud about 1.5 GB, Docmost about 0.5 GB of images |
| Electricity | Not measured | To be logged |
| Public hosting later | Not decided ([Q-008](../../decisions.md#q-008)) | |
| Author's time | Hours logged, in-kind | Hourly rate not recorded yet |

## Risks

- **No tool fits.** Then Open Science may combine tools (for example writing in one, reviewing in Git) or contribute the missing feature upstream.
- **Paid-only features.** Comments and track changes in Overleaf, and Zotero sync, are in the paid edition only; Open Science uses only open-source editions.
- **Maintenance.** Each editor brings databases and updates to look after; a small team can run one, not four.
- **Privacy.** Editors stay private while testing ([D-009](../../decisions.md#d-009)); account details are never published.
- **Bias.** The first candidate was chosen before the comparison; the report keeps failures first and marks estimates as estimates.

(collaborative-editor-claims)=
## Claims

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | Fidus Writer is an online collaborative editor made especially for academics who need citations and formulas, with the content separate from the layout. | [Fidus Writer README](https://github.com/fiduswriter/fiduswriter) | Our test instance was overloaded and the reviewer test was not completed, so its comments and suggestions are documented, not verified. | [claim/fidus-writer-for-academics](https://ososcience.duckdns.org/explore/#/map?focus=claim/fidus-writer-for-academics) |
| C2 | Overleaf Community Edition is meant for trusted users; tracked changes are listed as a feature of the paid Overleaf Server Pro. | [Overleaf README](https://github.com/overleaf/overleaf) | The README names tracked changes only; that comments are also absent in the free edition is our own test, not a vendor statement. | [claim/overleaf-ce-no-track-changes](https://ososcience.duckdns.org/explore/#/map?focus=claim/overleaf-ce-no-track-changes) |
| C3 | Docmost lists comments with resolvable threads and page history; its core is licensed AGPL 3.0 and enterprise features are under a separate licence. | [Docmost README](https://github.com/docmost/docmost) | Our test found comments but no version history and no suggestions. | [claim/docmost-comments-agpl](https://ososcience.duckdns.org/explore/#/map?focus=claim/docmost-comments-agpl) |
| C4 | Nextcloud Collectives offers collaborative page editing through the Text app, with Markdown formatting and full-text search. | [Collectives README](https://github.com/nextcloud/collectives) | Our test found no suggestions, no citations and Markdown-only export. | [claim/nextcloud-collectives-markdown](https://ososcience.duckdns.org/explore/#/map?focus=claim/nextcloud-collectives-markdown) |

**Related projects:** supports [Open Science](../osos/osos-overview.md) and [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

**Next:** back to the [overview](collaborative-editor.md) or the [explanation](collaborative-editor-explanation.md).
