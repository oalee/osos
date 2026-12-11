---
title: "Knowledge tree: education science and open science"
project:
  slug: knowledge-tree-education-open-science
  status: active
  kind: subproject
  part_of: human-knowledge-tree
  topics:
    - educational-sciences
    - open-science
    - multimedia-learning
    - cognitive-load
    - knowledge-graphs
  opened: 2026-12-11
  opened_by: "the author"
  reviewed: false
---

# Knowledge tree: education science and open science

The first, small part of the [Human knowledge tree](../human-knowledge-tree/human-knowledge-tree.md): a branch towards education science (what the OSOS videos need) and open science, with three to five sample topics, each in a plain and an expert version, written only from sources that were checked, joined by what you need to know first, and read by two real people.

**Status:** active; the topic list, the data model and five sample topics are drafted and wait for the author's check · **Funding:** the author (own time and money), committed · **Opened:** 2026-12-11 · **Slug:** `knowledge-tree-education-open-science` · **Repository:** [osos/knowledge-tree-education-open-science](https://ososcience.duckdns.org/git/osos/knowledge-tree-education-open-science) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=knowledge-tree-education-open-science)

**Part of** [Human knowledge tree](../human-knowledge-tree/human-knowledge-tree.md) (partly funded: 1 of 4 parts; this is its Phase 1 and the only funded part).

:::{note}
**AI draft (claude-fable-5-2), not reviewed by a person.** Five sample topics are drafted and are on the preview only until a person has approved them.
:::

## What is wanted and why

Before anyone pays for a large tree, a small one must show that the method works: sources first, claims checked against them, two versions, and a real reader who understands. The two fields are the ones OSOS already rests on: how people learn, and what open science is.

The plan is in [the proposal](knowledge-tree-education-open-science-proposal.md).

## How a project adds a topic

Any OSOS project can add to the tree. When a project decides something on the basis of research, it writes one file `site/projects/<its slug>/research/<topic-id>.yml` with at least an id, a title, `from_project` (its own slug), a one-sentence summary, and one or more claims, each with a source (a BibTeX key) and a verdict that says what was actually read: confirmed, adjusted or cannot be checked. Under `grounds` it names the record that rests on the topic (for example `osos/D-026`), and under `needs` the topics a reader needs first, with the status proposed. `python3 tools/tree.py check` validates the file, and the next build collects all projects' topics into one tree (`api/tree.json`) and gives each a page. The fields are described in `tree.yml` in this project; `research/cognitive-load.yml` is the worked example. No claim is written from memory: open the abstract or the text first, and say which.

## Deliverables

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Meets | Status |
|---|---|---|---|---|
| D1 | Short topic list and data model for the branch | A short list of the topics the OSOS videos rest on and the open science topics next to them, each with its broader topic, marking the three to five that this part writes; and a written data model (topic, claim, source, prerequisite link, historical link, with the statuses proposed, accepted, rejected) with one worked example, stored in the existing map and wiki with no new system | Open science, everyone understands (the structure that lets a reader find a topic and what comes before it) | Ready to test, AI draft, not checked by a person |
| D2 | Three to five sample topic pages in two versions from checked sources | At least three pages (open science and its five schools; multimedia learning; cognitive load) and at most five (then also segmenting and the testing effect; video in learning), each with a plain and an expert version on one page; every claim in the expert version names its source and carries a check verdict (confirmed, adjusted, cannot be checked) and what was read; no claim rests on recall alone; every page is labelled as an AI draft with who checked what | Open science, everyone understands (explanations at two levels whose claims can be checked) | Ready to test, AI draft, not checked by a person |
| D3 | Prerequisite links among the sample topics | Every pair of the sample topics has been considered; each proposed 'you need this first' link is recorded with who proposed it and is accepted or rejected with a one-line reason; the plain version of each page lists its accepted prerequisites; the links show on the map | Open science, everyone understands (what to read first) | Planned (Not started) |
| D4 | A check with two real readers | Two people who are not the author and did not write the pages each read at least two plain versions on their own phone, unhelped, and then say in their own words what each topic is about and answer four questions written beforehand; the result is published per topic, failures included; at least one change to the pages or the method is recorded from what they said, or a written reason why none was needed | Open science, everyone understands (a published check that people understand) | Planned (Not started) |

0 of 4 approved by a person.

:::{admonition} D1: Short topic list and data model for the branch
:class: deliv-block
:name: deliverable-D1

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Open science, everyone understands (the structure that lets a reader find a topic and what comes before it)

**Criterion:** A short list of the topics the OSOS videos rest on and the open science topics next to them, each with its broader topic, marking the three to five that this part writes; and a written data model (topic, claim, source, prerequisite link, historical link, with the statuses proposed, accepted, rejected) with one worked example, stored in the existing map and wiki with no new system

**Test it** (about 8 minutes): in the workbench on the author's computer (not on the public site)

1. Read 'Topics written' and 'Planned in this branch': is this the right short list, and are the five written ones the right five?
2. Read 'Data model' and the worked example: do topic, claim, source, prerequisite link and historical link carry the fields you want (statuses proposed, accepted, rejected)?
3. Read 'How a project adds a topic': would another project know what to do? Topics from osos-ideas are already listed.
4. Note: the data is YAML in the project (tree.yml, research/*.yml) and api/tree.json, not yet in the map, because site/map/graph.yml was being edited by others.

**Evidence:** screenshot `site/projects/knowledge-tree-education-open-science/tree.yml`, screenshot `site/projects/knowledge-tree-education-open-science/research/cognitive-load.yml`, screenshot `tools/tree.py`, screenshot `dev/shots/2026-12-11/pm/tree/tree-index-375.png`

**Delivered by:** claude-fable-5-2 (AI agent)

:::

:::{admonition} D2: Three to five sample topic pages in two versions from checked sources
:class: deliv-block
:name: deliverable-D2

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Open science, everyone understands (explanations at two levels whose claims can be checked)

**Criterion:** At least three pages (open science and its five schools; multimedia learning; cognitive load) and at most five (then also segmenting and the testing effect; video in learning), each with a plain and an expert version on one page; every claim in the expert version names its source and carries a check verdict (confirmed, adjusted, cannot be checked) and what was read; no claim rests on recall alone; every page is labelled as an AI draft with who checked what

**Test it** (about 20 minutes): in the workbench on the author's computer (not on the public site)

1. On your phone or a narrow window, read the plain version of Cognitive load: could a grandparent follow it? Is the example right?
2. Press 'Reading: Plain', choose Expert: every claim shows its source, the check verdict and what was read. Pick two claims, open the DOI and compare with the abstract.
3. Do the same for at least two of: /en/tree/open-science/, /en/tree/multimedia-learning/, /en/tree/segmenting-and-testing/, /en/tree/video-in-learning/.
4. Know the limits: an AI checked abstracts, not full texts; Ginns 2005, Tversky 2002 and the effect size of Hoeffler 2007 rest on secondary descriptions; Fecher and Friesike was read in its 2013 working-paper version.
5. Decide: approve, or send back with the claim number that is wrong. The pages stay on the preview until tree.yml says live: true.

**Evidence:** screenshot `site/projects/knowledge-tree-education-open-science/research/`, screenshot `dev/handoff/evidence-check-2026-12-11.md`, screenshot `dev/shots/2026-12-11/pm/tree/cognitive-load-layman-375.png`, screenshot `dev/shots/2026-12-11/pm/tree/cognitive-load-expert-375.png`

**Delivered by:** claude-fable-5-2 (AI agent)

:::
<!-- /deliverables -->
