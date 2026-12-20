---
title: "Label the WLF tweet dataset: proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Label the WLF tweet dataset

No tweet in the Woman Life Freedom dataset has a human label, so no one can check the study's claims. We want trained Persian speakers to label 3,000 tweets for ideology and persuasion technique, measure how well they agree, and test whether AI pre-labelling saves effort without steering them.

**Status:** proposal, not started · **Cost:** €3,504 + \$4 to €7,287 + \$17 (recommended plan, estimate); other options \$3,285 to \$20,790

**ID:** `proposal/wlf-labelling` · **Part of:** [Research methodology for the WLF dataset](wlf-research-methodology.md) · **Addresses:** [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=proposal/wlf-labelling) · Funding: none yet

This is an open proposal (CC-BY 4.0), drafted by AI from the author's direction and the initial study. No person has reviewed it yet.

## Deliverables at a glance

- **Guideline v1** in Persian and English, with 20 worked examples (month 1)
- **Pilot report:** 300 tweets, time per tweet, agreement (month 2)
- **Labelled main set:** 3,000 tweets, three labels each, adjudicated (month 4)
- **Agreement report** per layer and per technique (month 4)
- **AI pre-labelling evaluation** on 1,000 blind tweets (month 5)

## Read on

- **Explanation:** [the problem, the idea and how it would work](wlf-labelling-explanation.md)
- **Details:** [deliverables with measures, cost, risks, open questions and claims](wlf-labelling-details.md)

## What this rests on

Key claims (AI drafts, each with a source and counter-claims in the [details](wlf-labelling-details.md#wlf-labelling-claims)):

- **C1** SemEval-2023 Task 3 defines 23 persuasion techniques in six groups, the scheme used here.
- **C2** Annotation agreement should be reported with chance-corrected coefficients such as Krippendorff's alpha.
- **C3** Prolific requires at least \$8 per hour, recommends \$12, and charges academics 33.3%.
- **C4** Amazon Mechanical Turk is closed, so it is not an option.
- **C5** German state guidelines cap student assistant pay at €15.20 and graduate assistant pay at €21.03 an hour.
- **C6** The AI pre-labelling cost uses Anthropic's public list prices.

**Related:** part of [Research methodology for the WLF dataset](wlf-research-methodology.md) · addresses [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · project [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 36](https://ososcience.duckdns.org/provenance-files/prompts/36-opus-knowledge-graph-content-schema.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/proposals/wlf-labelling.md) · [AI provenance](../provenance.md)*
