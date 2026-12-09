---
title: "Data annotation"
license: CC-BY-SA-4.0
options:
  provenance:
    made_by: "Wikipedia contributors (quoted lead summary); AI: claude-opus-5-5 (plain version, page assembly)"
    prompt: provenance/prompts/40-opus-wiki-import-proposal-seed.md
    human_reviewed: false
  wiki:
    source: "https://en.wikipedia.org/w/index.php?title=Data_annotation&oldid=1389244513"
    source_licence: CC-BY-SA-4.0
    fetched: "2026-12-09T21:58:20Z"
    data: "data/wiki/data-annotation.json"
    topic: "topic/data-annotation"
---

# Data annotation

**People adding labels to data, such as marking which technique a text uses, so it can be studied or used to train models.** This page quotes Wikipedia's summary, gives a plain version and shows where the topic connects to OSOS.

## From Wikipedia

> Data annotation is the process within a dataset of adding relevant metadata labels or tags to enable machines to interpret the data in line with its intended use. Data is a fundamental component in the development of artificial intelligence (AI). Data annotation allows AI models to interpret data. For example, it may inform the model that a particular set of pixels is a picture of a bicycle, or that a particular structure of sentence should be interpreted as a mathematical formula. Training AI models, particularly in computer vision and natural language processing, requires large volumes of annotated data. Annotation choices determine how machine learning algorithms recognize patterns and also drive the predictions they make.

*Source:* "Data annotation", Wikipedia, [revision 1389244513](https://en.wikipedia.org/w/index.php?title=Data_annotation&oldid=1389244513) (2026-12-02) by [Wikipedia contributors](https://en.wikipedia.org/w/index.php?title=Data_annotation&action=history). Text from Wikipedia, not written by OSOS; quoted unchanged from Wikipedia's page summary. Licence: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). This page is therefore CC BY-SA 4.0 too, not CC-BY like the rest of OSOS.

## In plain words

*AI draft (claude-opus-5-5) based on the summary above; not yet checked by a person ([osos/Q-011](../decisions.md#q-011)).*

Data annotation means people adding labels to data, for example marking what an image shows or which technique a text uses. Labelled data is used to train and test AI models and to study the data itself.

## Connections in OSOS

- **Broader topics:** [Machine learning](wiki-machine-learning.md) · [Research methods](https://ososcience.duckdns.org/explore/#/map?focus=topic/research-methods)
- **Narrower topics:** [Inter-annotator agreement](wiki-inter-annotator-agreement.md)
- **Proposals:** [Label the WLF tweet dataset](https://ososcience.duckdns.org/explore/#/map?focus=proposal/wlf-labelling)
- **Ideas, questions and decisions:** [wlf-propaganda/P-001 The WLF tweet data are not labelled](https://ososcience.duckdns.org/explore/#/map?focus=wlf-propaganda/P-001)
- [Show this topic and its neighbours in OSOS Explorer](https://ososcience.duckdns.org/explore/#/map?focus=topic/data-annotation)

## Go deeper

- [Data annotation on Wikipedia](https://en.wikipedia.org/wiki/Data_annotation): the full article, its sources and its talk page
- Da San Martino et al. (2020): [SemEval-2020 Task 11: Detection of Propaganda Techniques in News Articles](https://doi.org/10.18653/v1/2020.semeval-1.186)
- Piskorski et al. (2023): [SemEval-2023 Task 3: Detecting the Category, the Framing, and the Persuasion Techniques in Online News in a Multi-lingual Setup](https://doi.org/10.18653/v1/2023.semeval-1.317)

Next: [all wiki topics](../wiki.md) · [how OSOS imports from Wikipedia](../proposals/wiki-import/wiki-import.md)
