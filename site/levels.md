---
title: How we choose levels
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/25-w1-navigation-decisions-levels.md
    human_reviewed: false
---

# How we choose levels

:::{important}
Interim decision [D-001](decisions.md#d-001); validation not yet done. We are testing this method. It can change after real readers try it.
:::

## Why we need a method

OSOS explains each project at several depths so that more people can read it. Until now the levels were chosen by feel: "no background", "child", "teenager", "adult", "expert". Honestly, that was arbitrary. Nobody had checked what a "teenager" level means, or whether a reader can really use it. This page replaces that guess with a method, and says what is still unproven.

## The method: one difficulty axis

We use one axis of difficulty, from easiest to hardest to read. We anchor it to two outside standards.

- **OECD PIAAC adult literacy levels.** PIAAC is an international survey of adult reading skills. It describes what readers at each proficiency level can do with a text ([PIAAC measures](https://nces.ed.gov/surveys/piaac/measure.asp)).
- **ISO 24495-1:2023 plain language.** This standard says a plain-language text lets readers find what they need, understand it, and use it ([ISO 24495-1](https://www.iso.org/standard/78907.html)).

Readability formulas (counting syllables or sentence length) are only warning signals. They are a weak guide for Farsi, as work on Persian readability shows ([arXiv 1810.06639](https://arxiv.org/abs/1810.06639)). The real test is a person doing a task with the text.

## The levels

The single source of the levels is the file `levels.yml` in the site folder. A check script compares it with the explainer tabs and the Learn view on every build.

(level-easy)=
### Easy

Anchored to PIAAC levels 1 to 2 and ISO 24495-1 plain language. About 15 words per sentence, everyday words, terms shown by example, at most 300 words. A variant for children (about age 10) follows the same rules with child-friendly examples.

(level-standard)=
### Standard

Anchored to PIAAC level 3. Newspaper style, terms defined, at most 600 words.

(level-informed)=
### Informed

Anchored to PIAAC levels 4 to 5: an educated reader who is not a specialist. It explains how things work, what the limits are, and gives numbers with their uncertainty.

(level-expert)=
### Expert

For specialists: methods, citations and caveats.

(level-research)=
### Research

This is not a text. It is the paper, the method, the data and the code, so that a reader can check or reproduce the work.

An explainer has at most four text levels (easy, standard, informed, expert), plus the children variant of easy where it helps.

## Test readers, not versions

We describe seven test-reader profiles. They are used to **validate** the levels. They are not separate versions of the text.

| Profile | Reader |
| --- | --- |
| P1 | Older adult with low literacy and low digital skills |
| P2 | Child, 10 to 12 years old |
| P3 | Digitally native teenager |
| P4 | Passive-supporter adult |
| P5 | Critically interested adult |
| P6 | Researcher from a neighbouring field |
| P7 | Expert |

The profiles follow the four audience segments found in research on how the public relates to science ([four science audiences, University of Zurich](https://www.ikmz.uzh.ch/en/research/divisions/science-crisis-and-risk-communication/news/new-publication-four-audiences.html)).

## Validation plan

This has not been done yet.

- Five readers per level, per language.
- Each reader does find, understand and use tasks: find a fact, say what it means in their own words, use it to answer a question. Each reader gets four tasks.
- A level passes when at least 80% of readers get 3 of 4 tasks right.
- Readers give consent first. We collect no personal data.
- Testing with children is deferred.

## Limits

- Iran did not take part in PIAAC, so we have no local reference for Farsi. Calibration for Farsi is deferred; for now the Farsi levels follow the English ones.
- An AI model drafts every level, and a person reviews it. Most pages are still waiting for that review. See [AI provenance](provenance.md).
- The method is a decision, not a result. See [D-001](decisions.md#d-001) and [Q-001](decisions.md#q-001).

## Next

Back to [how it works](how-it-works.md), or read the [decisions record](decisions.md).
