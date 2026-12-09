---
title: "Research methodology for the WLF dataset: research proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Research methodology for the WLF dataset

**A revised, checkable method for studying propaganda in the Woman Life Freedom tweet dataset: robust groups, human-labelled tweets, and results that cannot put anyone in Iran at risk.**

**Status:** proposal (not started) · **ID:** `proposal/wlf-research-methodology` · **Part of:** [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) · **Contains:** [Label the WLF tweet dataset](wlf-labelling.md) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=proposal/wlf-research-methodology) · Funding: none yet

This is an open research proposal (CC-BY 4.0). It was drafted by AI from the author's direction and the 2023 thesis, and no person has reviewed it yet. Anyone may criticise it or propose a better plan. Prices were checked on 2026-12-09 and change often.

## 1. Summary

The [WLF project](../projects/wlf-propaganda/wlf-overview.md) has a large dataset: 464,712 users and about 1 billion tweets, collected in April 2023 ([Data and code](../projects/wlf-propaganda/wlf-data.md)). The 2023 thesis found three ideological groups and described their propaganda techniques from hashtags. Its method was built for data without labels, and its author already listed changes to make it stronger ([Method](../projects/wlf-propaganda/wlf-method.md)). This proposal turns those changes into one research plan, adds human-labelled tweets as a check, and puts the safety of people in Iran first.

## 2. Problem

- **No labelled tweets.** Only a few hundred hashtags were labelled, by one person. No tweet has a human label ([wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001)).
- **Choices made by hand.** The number of hashtags in the clustering and the usage threshold were set by hand until the clusters "looked clearly separate" ([Method](../projects/wlf-propaganda/wlf-method.md)). Nobody knows how much the group sizes depend on them.
- **Biased sampling.** Users were found with three search phrases. One of them, "Men Homeland Prosperity", is itself a partisan slogan, so the user pool may over-represent one group.
- **Real people at risk.** The tweets come from people who protested or were targeted by a state that punishes dissent. Any published detail that helps identify them is a danger.

## 3. Research questions

The thesis asked who the groups are (RQ1), how they use hashtags and propaganda techniques (RQ2), which strategies they use over time and which influenced public discourse (RQ3), and how language models can help counter propaganda (RQ4) ([Chapter 1](../projects/wlf-propaganda/wlf-paper-1-introduction.md)). This plan keeps those questions and adds checks:

- **M1 Robustness.** How much do the group proportions (Islamic Republic 4.1%, Monarchy 3.5%, MEK 0.2% in the thesis, [Chapter 7](../projects/wlf-propaganda/wlf-paper-7-discussion.md)) change with neutral sampling terms, other thresholds, other numbers of hashtags and other clustering resolutions?
- **M2 Validity.** Do the hashtag-based labels agree with what trained people see in the tweets themselves?
- **M3 Techniques in tweets.** Which persuasion techniques does each group use in tweets, not only in hashtags, before and after September 2022?
- **M4 Timing.** When do bursts of a slogan start, and which group starts them? (The thesis traced "Men Homeland Prosperity" to the Monarchy group by hand.)
- **M5 Models.** Can a model trained or prompted with the labelled tweets find techniques in Persian tweets well enough to help, and how far are its labels from human labels?

## 4. Background

Computational propaganda is the use of algorithms, automation and human curation to spread misleading information on social media [@woolley2017computational]. Detecting it automatically depends on labelled data, and labelling is hard because annotators must judge intent and techniques change [@martino2020survey]. The thesis used the persuasion technique taxonomy of SemEval-2023 Task 3, with 23 techniques in six groups [@piskorski-etal-2023-semeval], which extends the earlier propaganda technique task [@da-san-martino-etal-2020-semeval]. Kermani described the #MahsaAmini movement as Twitter activism in times of computational propaganda [@kermani2023mahsaamini].

## 5. Method

Each step lists the thesis's own planned change it implements ([Method](../projects/wlf-propaganda/wlf-method.md), "Planned revisions").

1. **Neutral core sample** (revisions 1–3). Define the analysed population by neutral event terms, such as "Mahsa Amini" and the Persian slogan for Woman Life Freedom. Partisan slogans are used only for labelling. Reconstruct the lost search terms from the data.
2. **Group assignment by share** (revision 4). Assign a user to a group by the share of their tweets with that group's hashtags, not by a flat count.
3. **Sensitivity grid** (revisions 5–6). Re-run clustering and assignment over a grid of thresholds, numbers of top hashtags and clustering resolutions. Report how group proportions move, and score cluster contamination.
4. **Human labels** (revision 8). A stratified sample of tweets is labelled by trained people: see [Label the WLF tweet dataset](wlf-labelling.md). This answers M2 and M3 and gives a test set for M5.
5. **Bursts** (revision 7). Detect bursts with a standard method (Kleinberg's algorithm) and compare which group's users start them.
6. **Models** (M5). Compare a fine-tuned open-weight model, as in the thesis, and a prompted large language model against the human test set, with F1 per technique.
7. **Pre-registration.** Before steps 3 to 6, write the analysis plan and thresholds into the Git repository with a date, so later changes are visible.

## 6. Ethics and safety

This comes before any analysis.

- **No identifying output.** No usernames, user IDs, profile details or verbatim tweets in any publication, figure or appendix. Examples are paraphrased and checked so they cannot be found by search. This follows and tightens the project's [release policy](../projects/wlf-propaganda/wlf-data.md).
- **Groups, not people.** Results are reported for groups. Groups or clusters below a minimum size are suppressed.
- **Pseudonymised working data.** Annotators and analysts see tweets with user IDs replaced by random codes and with mentions of private accounts masked.
- **Code-to-data.** Outside researchers send code and get aggregated results back. They never get the data.
- **Ethics review.** An institutional ethics board reviews the plan before labelling starts. Not done yet; who reviews it is open.
- **Platform terms and law.** The data were collected with a scraper after API access ended ([Chapter 4](../projects/wlf-propaganda/wlf-paper-4-dataset.md)). A legal check of the terms of use and of data protection law (GDPR) is needed before the data are processed further. Not done yet.
- **Annotators.** Annotators read hostile and violent content, and some may have family in Iran. They work under pseudonyms, are never named without consent, and can stop at any time.
- **Third-party processors.** Sending tweets to a commercial AI service moves personal data to another company. This needs the ethics and legal checks above; an open-weight model run locally avoids it.

## 7. Deliverables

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

## 8. Cost estimate

| Item | Low | High | Source and date |
|---|---|---|---|
| Labelling (recommended option: trained student annotators plus an expert adjudicator) | €3,504 | €7,287 | [Labelling proposal](wlf-labelling.md), section 8; German state guideline for student assistant pay, checked 2026-12-09 |
| LLM pre-labelling of the 3,000-tweet sample (optional) | \$4 | \$17 | Claude API price list, checked 2026-12-09 (see the labelling proposal) |
| Secure server for code-to-data, 12 months (optional) | €108 | €198 | Hetzner cloud price list (CX33 €8.99, CX43 €16.49 per month, excluding VAT), checked 2026-12-09; the page showed these plans as "currently unavailable" |
| Researcher time (analysis and writing) | not estimated | not estimated | The author's time is unpaid so far |
| Re-running the pipeline on 1 billion tweets | not estimated | not estimated | The thesis ran it with Spark NLP; its compute cost was not recorded |
| Ethics review and legal check | not estimated | not estimated | Depends on the institution |
| **Total of estimated items** | **about €3,600 + \$4** | **about €7,500 + \$17** | Excludes all "not estimated" items and employer costs |

## 9. Risks

- **The groups may not hold up.** That is a result, not a failure: M1 is designed to find it out.
- **Labels may disagree.** Low agreement on some techniques means they cannot be measured reliably in tweets. The report says so per technique.
- **Legal limits** may stop further processing of scraped data. Then only aggregated results already produced can be used.
- **Harm to people.** If any output could identify a person, it is withdrawn, and the incident is recorded in the open without the identifying detail.

## 10. Open questions

- Which ethics board can review this, given that the author's thesis institution may not be the host?
- Should the thesis's group names (Islamic Republic, Monarchy, MEK) be kept, or described by their hashtags only, to avoid labelling people?
- Is a code-to-data server worth it before anyone outside has asked for access?

These are not yet recorded as records. The labelling questions are in [the labelling proposal](wlf-labelling.md).

**Related:** addresses [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · part of [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) · contains [Label the WLF tweet dataset](wlf-labelling.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 36](https://ososcience.duckdns.org/provenance-files/prompts/36-opus-knowledge-graph-content-schema.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/proposals/wlf-research-methodology.md) · [AI provenance](../provenance.md)*
