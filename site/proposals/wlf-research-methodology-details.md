---
title: "Research methodology for the WLF dataset: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/51-restructure-proposals-with-claims.md
    human_reviewed: false
---

# Research methodology for the WLF dataset: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](wlf-research-methodology.md).** The reasoning is in the [explanation](wlf-research-methodology-explanation.md).

## Ethics and safety

This comes before any analysis.

- **No identifying output.** No usernames, user IDs, profile details or verbatim tweets in any publication, figure or appendix. Examples are paraphrased and checked so they cannot be found by search. This follows and tightens the project's [release policy](../projects/wlf-propaganda/wlf-data.md).
- **Groups, not people.** Results are reported for groups. Groups or clusters below a minimum size are suppressed.
- **Pseudonymised working data.** Annotators and analysts see tweets with user IDs replaced by random codes and with mentions of private accounts masked.
- **Code-to-data.** Outside researchers send code and get aggregated results back. They never get the data.
- **Ethics review.** An institutional ethics board reviews the plan before labelling starts. Not done yet; who reviews it is open.
- **Platform terms and law.** The data were collected with a scraper after API access ended ([Chapter 4](../projects/wlf-propaganda/wlf-paper-4-dataset.md)). A legal check of the terms of use and of data protection law (GDPR) is needed before the data are processed further. Not done yet.
- **Annotators.** Annotators read hostile and violent content, and some may have family in Iran. They work under pseudonyms, are never named without consent, and can stop at any time.
- **Third-party processors.** Sending tweets to a commercial AI service moves personal data to another company. This needs the ethics and legal checks above; an open-weight model run locally avoids it.

## Deliverables

| # | Deliverable | Measure | Due | Status |
|---|---|---|---|---|
| 1 | Pre-registered analysis plan in Git | file committed with date, before analysis | month 1 | not started |
| 2 | Ethics approval and legal check | written approval; check memo | month 2 | not started |
| 3 | Sensitivity report (M1) | group proportions over the full grid, with contamination scores | month 4 | not started |
| 4 | Labelled tweet set (from [the labelling proposal](wlf-labelling.md)) | 3,000 tweets, 3 labels each, agreement reported | month 5 | not started |
| 5 | Validity and technique report (M2, M3) | agreement of hashtag labels with human labels; techniques per group | month 6 | not started |
| 6 | Burst analysis (M4) | bursts per slogan with the first group | month 6 | not started |
| 7 | Model comparison (M5) | F1 per technique against the human test set | month 7 | not started |
| 8 | Revised paper and released code | paper revision in Git; code passes the privacy check | month 8 | not started |

Months count from the start of funding. There is no start date yet.

## Cost estimate

| Item | Low | High | Source and date |
|---|---|---|---|
| Labelling (recommended option: trained student annotators plus an expert adjudicator) | €3,504 | €7,287 | [Labelling proposal](wlf-labelling-details.md); German state guideline for student assistant pay, checked 2026-12-09 |
| LLM pre-labelling of the 3,000-tweet sample (optional) | \$4 | \$17 | Claude API price list, checked 2026-12-09 (see the labelling proposal) |
| Secure server for code-to-data, 12 months (optional) | €108 | €198 | Hetzner cloud price list (CX33 €8.99, CX43 €16.49 per month, excluding VAT), checked 2026-12-09; the page showed these plans as "currently unavailable" |
| Researcher time (analysis and writing) | not estimated | not estimated | The author's time is unpaid so far |
| Re-running the pipeline on the analysed tweets (how many is being checked; the collection holds about 1 billion) | not estimated | not estimated | The original analysis ran it with Spark NLP; its compute cost was not recorded |
| Ethics review and legal check | not estimated | not estimated | Depends on the institution |
| **Total of estimated items** | **about €3,600 + \$4** | **about €7,500 + \$17** | Excludes all "not estimated" items and employer costs |

## Risks

- **The groups may not hold up.** That is a result, not a failure: M1 is designed to find it out.
- **Labels may disagree.** Low agreement on some techniques means they cannot be measured reliably in tweets. The report says so per technique.
- **Legal limits** may stop further processing of scraped data. Then only aggregated results already produced can be used.
- **Harm to people.** If any output could identify a person, it is withdrawn, and the incident is recorded in the open without the identifying detail.

## Open questions

- Which ethics board can review this, given that the institution where the author did the study may not be the host?
- Should the study’s group names (Islamic Republic, Monarchy, MEK) be kept, or described by their hashtags only, to avoid labelling people?
- Is a code-to-data server worth it before anyone outside has asked for access?

These are not yet recorded as records. The labelling questions are in [the labelling proposal](wlf-labelling.md).

(wlf-research-methodology-claims)=
## Claims

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | Computational propaganda is the use of algorithms, automation and human curation to spread misleading information on social media. | [Woolley and Howard 2017](https://demtech.oii.ox.ac.uk/research/posts/computational-propaganda-worldwide-executive-summary/) | An executive summary of a country-by-country study, not a settled definition. | [claim/computational-propaganda-definition](https://ososcience.duckdns.org/explore/#/map?focus=claim/computational-propaganda-definition) |
| C2 | Automatic propaganda detection depends on labelled data, and labelling is hard because annotators must judge intent and techniques change. | [Da San Martino et al. 2020, IJCAI survey](https://doi.org/10.24963/ijcai.2020/672) | A survey of mostly English-language work; Persian is little covered. | [claim/propaganda-detection-needs-labels](https://ososcience.duckdns.org/explore/#/map?focus=claim/propaganda-detection-needs-labels) |
| C3 | The #MahsaAmini movement on Twitter has been described as activism in times of computational propaganda. | [Kermani 2023, record](https://doi.org/10.1080/14742837.2023.2180354) | One scholarly account; it does not measure the groups' sizes. | [claim/kermani-mahsaamini-twitter](https://ososcience.duckdns.org/explore/#/map?focus=claim/kermani-mahsaamini-twitter) |
| C4 | In the WLF tweets, the slogan 'Men Homeland Prosperity' was spread mainly by the Monarchy group (75% of the first 20 tweets using it). | [WLF paper, discussion chapter](https://ososcience.duckdns.org/en/wlf-paper-7-discussion/) | From the initial study behind the project; not peer reviewed. | [claim/wlf-slogan-spread](https://ososcience.duckdns.org/explore/#/map?focus=claim/wlf-slogan-spread) |
| C5 | SemEval-2023 Task 3 labels persuasion techniques in online news with a taxonomy of 23 techniques in six groups. | [Piskorski et al. 2023](https://doi.org/10.18653/v1/2023.semeval-1.317) | Built and tested on news in six European languages, not on Persian tweets. | [claim/semeval-2023-persuasion-techniques](https://ososcience.duckdns.org/explore/#/map?focus=claim/semeval-2023-persuasion-techniques) |

**Related:** addresses [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · part of [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) · contains [Label the WLF tweet dataset](wlf-labelling.md)

**Next:** back to the [overview](wlf-research-methodology.md) or the [explanation](wlf-research-methodology-explanation.md).
