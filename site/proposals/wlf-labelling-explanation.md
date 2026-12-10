---
title: "Label the WLF tweet dataset: explanation"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Label the WLF tweet dataset: the problem, the idea and how it would work

**This page explains in plain language why the proposal exists and how it would work.** Numbers in brackets like (C1) point to the claims in the [details](wlf-labelling-details.md).

## Summary

No tweet in the Woman Life Freedom dataset has a human label ([wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001)). The author wrote: "I could then have a proposal to label data, cost x, as part of a methodology proposal to conduct research on dataset". This proposal labels a stratified sample of 3,000 tweets, three times each, after a 300-tweet pilot. It compares four ways to get the labels and gives their costs.

## Why labels are needed

- To check the thesis's hashtag-based group labels against the tweets themselves (research question M2 of the [methodology](wlf-research-methodology.md)).
- To measure persuasion techniques in tweets, not only in hashtags (M3).
- To test models on real Persian tweets (M5). The thesis tested models only on news paragraphs in six European languages ([Method](../projects/wlf-propaganda/wlf-method.md)).
- An earlier attempt labelled about 350 tweets in three weeks with a ChatGPT-assisted tool and was dropped, because several labellers must agree and there were not enough resources ([Method](../projects/wlf-propaganda/wlf-method.md)).

## Annotation scheme

Each tweet gets three layers. Layer 2 uses the taxonomy the thesis already uses, so results can be compared with its Chapter 6.

1. **Stance and group.** Which group the tweet supports, if any: Islamic Republic, Monarchy, MEK, other, none, or unclear. These are the groups found in the thesis ([Chapter 7](../projects/wlf-propaganda/wlf-paper-7-discussion.md)).
2. **Persuasion techniques.** Any of the 23 techniques of SemEval-2023 Task 3, in six groups: attack on reputation, justification, simplification, distraction, call, and manipulative wording [@piskorski-etal-2023-semeval]. The detailed definitions are the published guidelines [@JRC132862]. A tweet can have several techniques or none. The thesis also found "Appeal to Time" and "Repetition" in hashtags; both are in the taxonomy.
3. **Targets (optional).** Who is shown positively, who negatively, and the aim of the message, as in the thesis's proposed annotation for explanations ([Chapter 6](../projects/wlf-propaganda/wlf-paper-6-explaining-persuasion.md)).

A short guideline in Persian and English, with examples, is written in the pilot and versioned in Git.

## Sample

- **Pilot:** 300 tweets, to test the guideline and measure the time per tweet.
- **Main set:** 3,000 tweets, stratified by group (from the thesis's assignment, plus unaffiliated users) and by period (before and after 14 September 2022). Rare techniques will still be rare; 3,000 is a budget choice, not a statistical target. Agreement is measured per technique, so the report shows which techniques have enough examples.
- **Three annotators per tweet.** Disagreements go to an adjudicator.

## Who labels: options

Annotators must read Persian fluently, including slang, sarcasm and political references. The thesis notes, for example, a sarcastic slogan that calls for executing protesters ([Chapter 5](../projects/wlf-propaganda/wlf-paper-5-propaganda-analysis.md)).

| Option | Strengths | Risks |
|---|---|---|
| **A. Trained students** (Persian native speakers, social science or linguistics), paid as university student assistants, with an expert adjudicator | Can be trained and kept for the whole project; good for agreement | Recruiting enough Persian speakers at one university |
| **B. Freelance experts** (translators or Iran specialists) | Strong language and context knowledge | Hard to verify skills; rates vary widely; less control over safety |
| **C. Crowd platform** (Prolific; Amazon Mechanical Turk closed on 30 September 2026 according to its own [pricing page](https://www.mturk.com/pricing), checked 2026-12-09) | Fast | Unknown number of Persian speakers; little training; tweets leave the project's control; workers' locations and safety unknown |
| **D. AI pre-labelling** with human review | Cheap per tweet; consistent | Errors in Persian; may anchor annotators to its answer; sends data to a company unless run locally |

**Safety for annotators.** Annotators work under pseudonyms and see pseudonymised tweets. Nobody inside Iran is recruited for this work, because handling opposition and state content could put them at risk. Annotators are told about violent and abusive content before they start and can stop at any time.

**Recommendation:** A for the gold-standard labels, with D tested against them. C only for a non-sensitive pilot of the guideline, if at all.

## Agreement

- Krippendorff's alpha per layer and per technique, with each technique treated as a yes/no decision. A review of agreement measures in computational linguistics recommends reporting chance-corrected coefficients and discusses thresholds [@artstein2008inter].
- Planned thresholds, to be fixed in the pre-registration: alpha of at least 0.8 counts as reliable; 0.67 to 0.8 is reported as tentative; below 0.67 the technique is not used for conclusions.
- After the pilot, the guideline is revised once and the pilot tweets are re-labelled.

## AI pre-labelling (option D)

A large language model gets the guideline and a tweet and proposes labels with a one-line reason. Annotators then see either the proposal or nothing.

- **Validation:** 1,000 of the 3,000 tweets are labelled without the AI proposal (blind). The AI's labels are compared with these human labels (F1 per technique, and alpha as if the AI were a fourth annotator).
- **Anchoring check:** compare agreement with the AI on blind and AI-assisted tweets. If annotators agree with the AI much more when they see its proposal, the AI is steering them. The thesis discusses research that found this kind of influence in AI-assisted annotation ([Chapter 6](../projects/wlf-propaganda/wlf-paper-6-explaining-persuasion.md)).
- **Data protection:** a commercial API is used only after the ethics and legal checks in the [methodology](wlf-research-methodology.md). The alternative is an open-weight model run locally; its cost is GPU time, not estimated here.

**Next:** the [details](wlf-labelling-details.md): deliverables with measures, cost, risks, open questions and claims. Or go back to the [overview](wlf-labelling.md).
