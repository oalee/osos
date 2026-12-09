---
title: "Label the WLF tweet dataset: proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Label the WLF tweet dataset

**Have trained people label a sample of Persian tweets for ideology and persuasion technique, measure how well they agree, and test whether AI pre-labelling helps.**

**Status:** proposal (not started) · **ID:** `proposal/wlf-labelling` · **Part of:** [Research methodology for the WLF dataset](wlf-research-methodology.md) · **Addresses:** [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=proposal/wlf-labelling) · Funding: none yet

This is an open proposal (CC-BY 4.0), drafted by AI from the author's direction and the 2023 thesis. No person has reviewed it yet. All prices were checked on 2026-12-09 and are public list prices; they change often.

## 1. Summary

No tweet in the Woman Life Freedom dataset has a human label ([wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001)). The author wrote: "I could then have a proposal to label data, cost x, as part of a methodology proposal to conduct research on dataset". This proposal labels a stratified sample of 3,000 tweets, three times each, after a 300-tweet pilot. It compares four ways to get the labels and gives their costs.

## 2. Why labels are needed

- To check the thesis's hashtag-based group labels against the tweets themselves (research question M2 of the [methodology](wlf-research-methodology.md)).
- To measure persuasion techniques in tweets, not only in hashtags (M3).
- To test models on real Persian tweets (M5). The thesis tested models only on news paragraphs in six European languages ([Method](../projects/wlf-propaganda/wlf-method.md)).
- An earlier attempt labelled about 350 tweets in three weeks with a ChatGPT-assisted tool and was dropped, because several labellers must agree and there were not enough resources ([Method](../projects/wlf-propaganda/wlf-method.md)).

## 3. Annotation scheme

Each tweet gets three layers. Layer 2 uses the taxonomy the thesis already uses, so results can be compared with its Chapter 6.

1. **Stance and group.** Which group the tweet supports, if any: Islamic Republic, Monarchy, MEK, other, none, or unclear. These are the groups found in the thesis ([Chapter 7](../projects/wlf-propaganda/wlf-paper-7-discussion.md)).
2. **Persuasion techniques.** Any of the 23 techniques of SemEval-2023 Task 3, in six groups: attack on reputation, justification, simplification, distraction, call, and manipulative wording [@piskorski-etal-2023-semeval]. The detailed definitions are the published guidelines [@JRC132862]. A tweet can have several techniques or none. The thesis also found "Appeal to Time" and "Repetition" in hashtags; both are in the taxonomy.
3. **Targets (optional).** Who is shown positively, who negatively, and the aim of the message, as in the thesis's proposed annotation for explanations ([Chapter 6](../projects/wlf-propaganda/wlf-paper-6-explaining-persuasion.md)).

A short guideline in Persian and English, with examples, is written in the pilot and versioned in Git.

## 4. Sample

- **Pilot:** 300 tweets, to test the guideline and measure the time per tweet.
- **Main set:** 3,000 tweets, stratified by group (from the thesis's assignment, plus unaffiliated users) and by period (before and after 14 September 2022). Rare techniques will still be rare; 3,000 is a budget choice, not a statistical target. Agreement is measured per technique, so the report shows which techniques have enough examples.
- **Three annotators per tweet.** Disagreements go to an adjudicator.

## 5. Who labels: options

Annotators must read Persian fluently, including slang, sarcasm and political references. The thesis notes, for example, a sarcastic slogan that calls for executing protesters ([Chapter 5](../projects/wlf-propaganda/wlf-paper-5-propaganda-analysis.md)).

| Option | Strengths | Risks |
|---|---|---|
| **A. Trained students** (Persian native speakers, social science or linguistics), paid as university student assistants, with an expert adjudicator | Can be trained and kept for the whole project; good for agreement | Recruiting enough Persian speakers at one university |
| **B. Freelance experts** (translators or Iran specialists) | Strong language and context knowledge | Hard to verify skills; rates vary widely; less control over safety |
| **C. Crowd platform** (Prolific; Amazon Mechanical Turk closed on 30 September 2026 according to its own [pricing page](https://www.mturk.com/pricing), checked 2026-12-09) | Fast | Unknown number of Persian speakers; little training; tweets leave the project's control; workers' locations and safety unknown |
| **D. AI pre-labelling** with human review | Cheap per tweet; consistent | Errors in Persian; may anchor annotators to its answer; sends data to a company unless run locally |

**Safety for annotators.** Annotators work under pseudonyms and see pseudonymised tweets. Nobody inside Iran is recruited for this work, because handling opposition and state content could put them at risk. Annotators are told about violent and abusive content before they start and can stop at any time.

**Recommendation:** A for the gold-standard labels, with D tested against them. C only for a non-sensitive pilot of the guideline, if at all.

## 6. Agreement

- Krippendorff's alpha per layer and per technique, with each technique treated as a yes/no decision. A review of agreement measures in computational linguistics recommends reporting chance-corrected coefficients and discusses thresholds [@artstein2008inter].
- Planned thresholds, to be fixed in the pre-registration: alpha of at least 0.8 counts as reliable; 0.67 to 0.8 is reported as tentative; below 0.67 the technique is not used for conclusions.
- After the pilot, the guideline is revised once and the pilot tweets are re-labelled.

## 7. AI pre-labelling (option D)

A large language model gets the guideline and a tweet and proposes labels with a one-line reason. Annotators then see either the proposal or nothing.

- **Validation:** 1,000 of the 3,000 tweets are labelled without the AI proposal (blind). The AI's labels are compared with these human labels (F1 per technique, and alpha as if the AI were a fourth annotator).
- **Anchoring check:** compare agreement with the AI on blind and AI-assisted tweets. If annotators agree with the AI much more when they see its proposal, the AI is steering them. The thesis discusses research that found this kind of influence in AI-assisted annotation ([Chapter 6](../projects/wlf-propaganda/wlf-paper-6-explaining-persuasion.md)).
- **Data protection:** a commercial API is used only after the ethics and legal checks in the [methodology](wlf-research-methodology.md). The alternative is an open-weight model run locally; its cost is GPU time, not estimated here.

## 8. Cost estimate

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

AI labels do not replace the human gold standard. They are only used for a larger set if they pass the validation in section 7.

### Summary

| Plan | Low | High |
|---|---|---|
| **Recommended: A + D (Sonnet, batch)** | **€3,504 + \$4** | **€7,287 + \$17** |
| A only | €3,504 | €7,287 |
| B only | \$3,285 | \$20,790 |
| C + adjudicator | \$3,360 + €631 | \$7,240 + €1,577 |

Not included in any option: the author's time to write the guideline and run the project, ethics review, legal check, and employer costs.

## 9. Deliverables

| # | Deliverable | Measure | Due | Status |
|---|---|---|---|---|
| 1 | Guideline v1 (Persian and English) | in Git, with 20 worked examples | month 1 | not started |
| 2 | Pilot report | 300 tweets; time per tweet; alpha per layer | month 2 | not started |
| 3 | Labelled main set | 3,000 tweets × 3 labels, adjudicated | month 4 | not started |
| 4 | Agreement report | alpha per layer and per technique | month 4 | not started |
| 5 | AI pre-labelling evaluation | F1 per technique on 1,000 blind tweets; anchoring check | month 5 | not started |

The labels are published only as aggregates and as code. The labelled tweets themselves stay private, under the project's [release policy](../projects/wlf-propaganda/wlf-data.md).

## 10. Open questions

- Is three annotators per tweet enough for the rare techniques, or should the budget go to fewer tweets with five annotators?
- Should layer 3 (targets and aims) wait until layers 1 and 2 reach good agreement?
- Which university or organisation employs the annotators?

**Related:** part of [Research methodology for the WLF dataset](wlf-research-methodology.md) · addresses [wlf-propaganda/P-001](../decisions.md#wlf-propaganda-p-001) · project [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 36](https://ososcience.duckdns.org/provenance-files/prompts/36-opus-knowledge-graph-content-schema.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/proposals/wlf-labelling.md) · [AI provenance](../provenance.md)*
