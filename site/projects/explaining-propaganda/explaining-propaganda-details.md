---
title: "Explaining propaganda: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/51-restructure-proposals-with-claims.md
    human_reviewed: false
---

# Explaining propaganda: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](explaining-propaganda.md).** The reasoning is in the [explanation](explaining-propaganda-explanation.md).

## Possible deliverables

These are candidates; each needs a measure and a due date once the project becomes a proposal ([D-017](../../decisions.md#d-017)).

| Candidate | What it is | Possible measure |
|---|---|---|
| Plain-language explainer | A wiki article: what propaganda is, how it differs from persuasion, the main techniques, with examples | Readers without background answer 4 of 5 recognition questions correctly |
| Technique cards | One short card per technique, with a neutral example and a counter-example | All eighteen techniques covered, in English and Farsi |
| Narrated video | A 60 to 90 second video made with the [Video explanations](../video-explanations/video-explanations.md) pipelines | Same learning test as the explainer |
| Link into the paper | Every technique named in the WLF paper links to its card | No technique in the paper without a link |

## Cost

Not estimated yet. Writing the explainer is mainly the author's time (in-kind). A video would use the costs measured by the video project, which estimates between about \$0.21 and \$21 per finished minute depending on the pipeline.

## Risks

- **Political misuse or bias.** Examples taken only from one side would turn an explainer into propaganda itself. Examples need a balance check by a second person.
- **Harm to people.** Real posts can identify people. Examples are paraphrased or taken from public institutional accounts, never from private individuals.
- **Over-simplification.** A short explanation can make people see propaganda everywhere. The explainer says what the techniques do not prove.

## Open questions

- Which definition, or which combination of definitions, should Open Science use? Not recorded.
- Which examples are fair and safe to use, especially for Farsi readers? Not recorded.
- Who reviews the explainer: a propaganda researcher, a media-literacy teacher, or both? Not recorded.
- How is "understood" measured without collecting personal data? Related to the learning pilot of the video project.

(explaining-propaganda-claims)=
## Claims

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | Jowett and O'Donnell define propaganda as "the deliberate, systematic attempt to shape perceptions, manipulate cognitions, and direct behavior to achieve a response that furthers the desired intent of the propagandist". | [Propaganda & Persuasion (Open Library)](https://openlibrary.org/works/OL21068850W) | Definitions differ, and critics find this one close to some definitions of public relations. | [claim/propaganda-definition-jowett](https://ososcience.duckdns.org/explore/#/map?focus=claim/propaganda-definition-jowett) |
| C2 | Classroom materials made by the Institute for Propaganda Analysis in the 1930s are seen as an early form of media literacy education. | [Hobbs and McGee 2014](https://doi.org/10.23860/jmle-6-2-5) | A historical account; it does not show that such teaching works today. | [claim/ipa-early-media-literacy](https://ososcience.duckdns.org/explore/#/map?focus=claim/ipa-early-media-literacy) |
| C3 | A widely used research scheme labels text fragments with eighteen propaganda techniques, such as loaded language, name calling and flag-waving. | [Da San Martino et al. 2019](https://doi.org/10.18653/v1/D19-1565) | Spotting a technique in a sentence does not prove the author is a propagandist, and automatic detection makes mistakes. | [claim/eighteen-propaganda-techniques](https://ososcience.duckdns.org/explore/#/map?focus=claim/eighteen-propaganda-techniques) |
| C4 | Short videos that explain manipulation techniques improved people's recognition of those techniques in six randomised studies and a field study on YouTube. | [Roozenbeek et al. 2022, record](https://doi.org/10.1126/sciadv.abo6254) | Measured recognition of techniques, not later behaviour. | [claim/prebunking-works](https://ososcience.duckdns.org/explore/#/map?focus=claim/prebunking-works) |

**Related projects:** supports [Woman Life Freedom propaganda](../wlf-propaganda/wlf-overview.md); supported by [Video explanations](../video-explanations/video-explanations.md).

**Next:** [Propose an idea or a project](../../start-a-project.md)

**Next:** back to the [overview](explaining-propaganda.md) or the [explanation](explaining-propaganda-explanation.md).
