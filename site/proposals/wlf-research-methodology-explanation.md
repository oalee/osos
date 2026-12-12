---
title: "Research methodology for the WLF dataset: explanation"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Research methodology for the WLF dataset: the problem, the idea and how it would work

**This page explains in plain language why the proposal exists and how it would work.** Numbers in brackets like (C1) point to the claims in the [details](wlf-research-methodology-details.md).

## Summary

The [WLF project](../projects/wlf-propaganda/wlf-overview.md) has a large dataset: 464,712 users and about 1 billion tweets, collected in April 2023 (not all of them were analysed; the author is checking how many were) ([Data and code](../projects/wlf-propaganda/wlf-data.md)). The 2023 thesis found three ideological groups and described their propaganda techniques from hashtags. Its method was built for data without labels, and its author already listed changes to make it stronger ([Method](../projects/wlf-propaganda/wlf-method.md)). This proposal turns those changes into one research plan, adds human-labelled tweets as a check, and puts the safety of people in Iran first.

## Problem

- **No labelled tweets.** Only a few hundred hashtags were labelled, by one person. No tweet has a human label ([wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001)).
- **Choices made by hand.** The number of hashtags in the clustering and the usage threshold were set by hand until the clusters "looked clearly separate" ([Method](../projects/wlf-propaganda/wlf-method.md)). Nobody knows how much the group sizes depend on them.
- **Biased sampling.** Users were found with three search phrases. One of them, "Men Homeland Prosperity", is itself a partisan slogan, so the user pool may over-represent one group.
- **Real people at risk.** The tweets come from people who protested or were targeted by a state that punishes dissent. Any published detail that helps identify them is a danger.

## Research questions

The thesis asked who the groups are (RQ1), how they use hashtags and propaganda techniques (RQ2), which strategies they use over time and which influenced public discourse (RQ3), and how language models can help counter propaganda (RQ4) ([Chapter 1](../projects/wlf-propaganda/wlf-paper-1-introduction.md)). This plan keeps those questions and adds checks:

- **M1 Robustness.** How much do the group proportions (Islamic Republic 4.1%, Monarchy 3.5%, MEK 0.2% in the thesis, [Chapter 7](../projects/wlf-propaganda/wlf-paper-7-discussion.md)) change with neutral sampling terms, other thresholds, other numbers of hashtags and other clustering resolutions?
- **M2 Validity.** Do the hashtag-based labels agree with what trained people see in the tweets themselves?
- **M3 Techniques in tweets.** Which persuasion techniques does each group use in tweets, not only in hashtags, before and after September 2022?
- **M4 Timing.** When do bursts of a slogan start, and which group starts them? (The thesis traced "Men Homeland Prosperity" to the Monarchy group by hand.)
- **M5 Models.** Can a model trained or prompted with the labelled tweets find techniques in Persian tweets well enough to help, and how far are its labels from human labels?

## Background

Computational propaganda is the use of algorithms, automation and human curation to spread misleading information on social media [@woolley2017computational]. Detecting it automatically depends on labelled data, and labelling is hard because annotators must judge intent and techniques change [@martino2020survey]. The thesis used the persuasion technique taxonomy of SemEval-2023 Task 3, with 23 techniques in six groups [@piskorski-etal-2023-semeval], which extends the earlier propaganda technique task [@da-san-martino-etal-2020-semeval]. Kermani described the #MahsaAmini movement as Twitter activism in times of computational propaganda [@kermani2023mahsaamini].

## Method

Each step lists the thesis's own planned change it implements ([Method](../projects/wlf-propaganda/wlf-method.md), "Planned revisions").

1. **Neutral core sample** (revisions 1–3). Define the analysed population by neutral event terms, such as "Mahsa Amini" and the Persian slogan for Woman Life Freedom. Partisan slogans are used only for labelling. Reconstruct the lost search terms from the data.
2. **Group assignment by share** (revision 4). Assign a user to a group by the share of their tweets with that group's hashtags, not by a flat count.
3. **Sensitivity grid** (revisions 5–6). Re-run clustering and assignment over a grid of thresholds, numbers of top hashtags and clustering resolutions. Report how group proportions move, and score cluster contamination.
4. **Human labels** (revision 8). A stratified sample of tweets is labelled by trained people: see [Label the WLF tweet dataset](wlf-labelling.md). This answers M2 and M3 and gives a test set for M5.
5. **Bursts** (revision 7). Detect bursts with a standard method (Kleinberg's algorithm) and compare which group's users start them.
6. **Models** (M5). Compare a fine-tuned open-weight model, as in the thesis, and a prompted large language model against the human test set, with F1 per technique.
7. **Pre-registration.** Before steps 3 to 6, write the analysis plan and thresholds into the Git repository with a date, so later changes are visible.

**Next:** the [details](wlf-research-methodology-details.md): deliverables with measures, cost, risks, open questions and claims. Or go back to the [overview](wlf-research-methodology.md).
