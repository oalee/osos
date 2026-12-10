---
title: "Label the WLF tweet dataset: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Label the WLF tweet dataset: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](wlf-labelling.md).** The reasoning is in the [explanation](wlf-labelling-explanation.md).

## Cost estimate

**Assumptions** (to be replaced by the pilot's measurements): 1.0 to 1.5 minutes per tweet per annotator; 8 hours of training per annotator for options A and B; the adjudicator spends 30 to 75 hours. Hours: pilot 15 to 22.5, main set 150 to 225, training 24. Total annotator time 189 to 271.5 hours.

### Option A: trained students plus expert adjudicator (recommended)

| Item | Low | High | Price source |
|---|---|---|---|
| Annotators, 189 h at €15.20 (student) / 271.5 h at €21.03 (graduate) | €2,873 | €5,710 | Maximum hourly rates from summer semester 2026 in the German states' guideline for student and graduate assistants (TdL, 30 March 2026): €15.20 without a degree, €21.03 with a master's degree ([PDF, University of Siegen](https://www.uni-siegen.de/files/default/media/documents/2026-04/2026-04-01__rl__tdl_arbeitsbedingungen_whk_shk_april_2026.pdf)), checked 2026-12-09 |
| Adjudicator, 30 to 75 h at €21.03 | €631 | €1,577 | same |
| **Total A** | **€3,504** | **€7,287** | Employer social contributions not included |

### Option B: freelance experts

| Item | Low | High | Price source |
|---|---|---|---|
| Annotators, 189 h at \$15 / 271.5 h at \$60 | \$2,835 | \$16,290 | Indicative only. Web search on 2026-12-09: Upwork job posts for Persian work listed \$12 to \$26 per hour, and translators' own ProZ.com profiles listed \$10 to \$60 per hour for English–Persian. The Upwork pages refused automated access, so these figures are **not verified** |
| Adjudication, 30 h at \$15 / 75 h at \$60 | \$450 | \$4,500 | same |
| **Total B** | **\$3,285** | **\$20,790** | Platform fees not included |

### Option C: crowd platform (Prolific)

Five workers per tweet instead of three, because training is short; 2 hours of paid qualification for each of 20 workers.

| Item | Low | High | Price source |
|---|---|---|---|
| Workers, 315 h at \$8 / 452.5 h at \$12, plus 33.3% platform fee | \$3,360 | \$7,240 | Prolific: minimum pay \$8 per hour, recommended at least \$12 per hour; platform fee 33.3% for academic and non-profit researchers ([Prolific pricing help article](https://researcher-help.prolific.com/en/articles/445239-what-is-your-pricing), dated 9 October 2026, checked 2026-12-09) |
| Expert adjudicator (as in A) | €631 | €1,577 | as in A |
| **Total C** | **\$3,360 + €631** | **\$7,240 + €1,577** | Whether Prolific has enough Persian speakers was **not checked** |

### Option D: AI pre-labelling (in addition to A, B or C)

Assumptions: per tweet 250 input tokens (tweet and instructions) and 200 output tokens; a 4,000-token guideline sent once and then read from the prompt cache.

| Model and mode | 3,000 tweets | 100,000 tweets | Price source |
|---|---|---|---|
| Claude Opus 5.5, standard | \$17 | \$580 | \$4 input, \$20 output, \$0.20 cache read per million tokens ([Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 2026-12-09) |
| Claude Opus 5.5, Batch API (50% off) | \$9 | \$290 | same page |
| Claude Sonnet 5.5, standard | \$9 | \$290 | \$2 input, \$10 output, \$0.10 cache read per million tokens, same page |
| Claude Sonnet 5.5, Batch API | \$4 | \$145 | same page |
| Open-weight model run locally | not estimated | not estimated | GPU time |

AI labels do not replace the human gold standard. They are only used for a larger set if they pass the validation in the explanation (AI pre-labelling).

### Summary

| Plan | Low | High |
|---|---|---|
| **Recommended: A + D (Sonnet, batch)** | **€3,504 + \$4** | **€7,287 + \$17** |
| A only | €3,504 | €7,287 |
| B only | \$3,285 | \$20,790 |
| C + adjudicator | \$3,360 + €631 | \$7,240 + €1,577 |

Not included in any option: the author's time to write the guideline and run the project, ethics review, legal check, and employer costs.

## Deliverables

| # | Deliverable | Measure | Due | Status |
|---|---|---|---|---|
| 1 | Guideline v1 (Persian and English) | in Git, with 20 worked examples | month 1 | not started |
| 2 | Pilot report | 300 tweets; time per tweet; alpha per layer | month 2 | not started |
| 3 | Labelled main set | 3,000 tweets × 3 labels, adjudicated | month 4 | not started |
| 4 | Agreement report | alpha per layer and per technique | month 4 | not started |
| 5 | AI pre-labelling evaluation | F1 per technique on 1,000 blind tweets; anchoring check | month 5 | not started |

The labels are published only as aggregates and as code. The labelled tweets themselves stay private, under the project's [release policy](../projects/wlf-propaganda/wlf-data.md).

## Open questions

- Is three annotators per tweet enough for the rare techniques, or should the budget go to fewer tweets with five annotators?
- Should layer 3 (targets and aims) wait until layers 1 and 2 reach good agreement?
- Which university or organisation employs the annotators?

## Claims {#claims}

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | SemEval-2023 Task 3 labels persuasion techniques in online news with a taxonomy of 23 techniques in six groups. | [Piskorski et al. 2023](https://doi.org/10.18653/v1/2023.semeval-1.317) | Built and tested on news in six European languages, not on Persian tweets. | [claim/semeval-2023-persuasion-techniques](https://ososcience.duckdns.org/explore/#/map?focus=claim/semeval-2023-persuasion-techniques) |
| C2 | A review of agreement measures in computational linguistics recommends reporting chance-corrected coefficients and discusses thresholds. | [Artstein and Poesio 2008, record](https://api.crossref.org/works/10.1162/coli.07-034-R2) | Thresholds are conventions; the 0.8 and 0.67 limits here are this proposal's plan, to be fixed in pre-registration. | [claim/chance-corrected-agreement](https://ososcience.duckdns.org/explore/#/map?focus=claim/chance-corrected-agreement) |
| C3 | Prolific sets minimum pay at \$8 per hour, recommends at least \$12, and charges a platform fee of 33.3% of participant rewards for academic and non-profit researchers. | [Prolific pricing help article](https://researcher-help.prolific.com/en/articles/445239-what-is-your-pricing) | Whether Prolific has enough Persian speakers was not checked. | [claim/prolific-pay-and-fee](https://ososcience.duckdns.org/explore/#/map?focus=claim/prolific-pay-and-fee) |
| C4 | Amazon Mechanical Turk permanently closed on 30 September 2026, according to its own pricing page. | [MTurk pricing page](https://www.mturk.com/pricing) | None known. | [claim/mturk-closed-2026](https://ososcience.duckdns.org/explore/#/map?focus=claim/mturk-closed-2026) |
| C5 | The German states' guideline for student and graduate assistants (summer semester 2026) sets maximum hourly rates of €15.20 without a degree and €21.03 with a master's degree. | [TdL guideline, PDF (University of Siegen)](https://www.uni-siegen.de/files/default/media/documents/2026-04/2026-04-01__rl__tdl_arbeitsbedingungen_whk_shk_april_2026.pdf) | Maximum rates in one country; employer social contributions are not included. | [claim/tdl-student-assistant-rates](https://ososcience.duckdns.org/explore/#/map?focus=claim/tdl-student-assistant-rates) |
| C6 | Claude Sonnet 5.5 costs \$2 / \$10 per million input / output tokens and Opus 5.5 \$4 / \$20; the Batch API halves these. | [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Prices change often. | [claim/claude-prices-2026-12](https://ososcience.duckdns.org/explore/#/map?focus=claim/claude-prices-2026-12) |

**Related:** part of [Research methodology for the WLF dataset](wlf-research-methodology.md) · addresses [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · project [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md)

**Next:** back to the [overview](wlf-labelling.md) or the [explanation](wlf-labelling-explanation.md).
