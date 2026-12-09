---
title: "Explaining propaganda: idea-stage proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/35-opus-write-real-project-proposals.md
    human_reviewed: false
---

# Explaining propaganda

**Plain explanations of what propaganda is and how it works, so that anyone can follow the propaganda research and recognise the techniques themselves.**

**Status:** idea (not started) · **Slug:** `explaining-propaganda` · **Repository:** not created yet · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=explaining-propaganda) · Funding: none yet

This is an idea-stage proposal, open under CC-BY 4.0. It says what the project would do and what is still unknown. Nothing here has been started.

## 1. Why this project

The research project [Propaganda on Twitter around Woman Life Freedom](../wlf-propaganda/wlf-overview.md) finds political groups on Persian Twitter and studies how they used propaganda techniques. Its results only make sense to a reader who already knows what "propaganda" and a "propaganda technique" mean. Most readers do not, and the word is used loosely in everyday talk. That is why `wlf-propaganda` **depends on** this project in the [map](https://ososcience.duckdns.org/explore/#/map?focus=explaining-propaganda): the paper can be written without it, but it cannot be understood by everyone without it, which is the OSOS requirement (design document, section 2, principle 3).

There is also a public reason. Teaching people to recognise propaganda has a long history: in the 1930s the Institute for Propaganda Analysis produced classroom materials that are seen as an early form of media literacy education [@hobbs2014teaching] ([DOI 10.23860/jmle-6-2-5](https://doi.org/10.23860/jmle-6-2-5)). People who live under heavy state and online propaganda, as in Iran, may benefit most.

## 2. What "explaining propaganda well" means

A good explanation would:

1. **Give one clear definition and say where it comes from.** A widely used one: propaganda is "the deliberate, systematic attempt to shape perceptions, manipulate cognitions, and direct behavior to achieve a response that furthers the desired intent of the propagandist" [@jowett2018propaganda]. The explanation should also say that definitions differ, and that critics find this one close to some definitions of public relations.
2. **Separate propaganda from persuasion, advertising and plain error.** Not every one-sided message is propaganda; intent and method matter.
3. **Show techniques with real, neutral examples.** Research uses named techniques; one widely used scheme labels text fragments with eighteen of them, such as loaded language, name calling and flag-waving [@EMNLP19DaSanMartino] ([DOI 10.18653/v1/D19-1565](https://doi.org/10.18653/v1/D19-1565)). Examples should come from several sides, not only from opponents of one view.
4. **Be understandable without background.** Plain language first, deeper on request (design document, section 8), in English and Farsi.
5. **Be honest about limits.** Spotting a technique in a sentence does not prove that the author is a propagandist, and automatic detection makes mistakes.
6. **Be tested.** Readers should be able to recognise a technique in a new example afterwards, not only remember the definition.

## 3. Possible deliverables

These are candidates; each needs a measure and a due date once the project becomes a proposal ([D-017](../../decisions.md#d-017)).

| Candidate | What it is | Possible measure |
|---|---|---|
| Plain-language explainer | A wiki article: what propaganda is, how it differs from persuasion, the main techniques, with examples | Readers without background answer 4 of 5 recognition questions correctly |
| Technique cards | One short card per technique, with a neutral example and a counter-example | All eighteen techniques covered, in English and Farsi |
| Narrated video | A 60 to 90 second video made with the [Video explanations](../video-explanations/video-explanations.md) pipelines | Same learning test as the explainer |
| Link into the paper | Every technique named in the WLF paper links to its card | No technique in the paper without a link |

## 4. Cost

Not estimated yet. Writing the explainer is mainly the author's time (in-kind). A video would use the costs measured by the video project, which estimates between about \$0.21 and \$21 per finished minute depending on the pipeline.

## 5. Risks

- **Political misuse or bias.** Examples taken only from one side would turn an explainer into propaganda itself. Examples need a balance check by a second person.
- **Harm to people.** Real posts can identify people. Examples are paraphrased or taken from public institutional accounts, never from private individuals.
- **Over-simplification.** A short explanation can make people see propaganda everywhere. The explainer says what the techniques do not prove.

## 6. Open questions

- Which definition, or which combination of definitions, should OSOS use? Not recorded.
- Which examples are fair and safe to use, especially for Farsi readers? Not recorded.
- Who reviews the explainer: a propaganda researcher, a media-literacy teacher, or both? Not recorded.
- How is "understood" measured without collecting personal data? Related to the learning pilot of the video project.

**Related projects:** supports [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md); supported by [Video explanations](../video-explanations/video-explanations.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from from [prompt 35](https://ososcience.duckdns.org/provenance-files/prompts/35-opus-write-real-project-proposals.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/projects/explaining-propaganda/explaining-propaganda.md) · [AI provenance](../../provenance.md)*
