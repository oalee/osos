---
title: "Levels of depth: from 30 seconds to the paper"
project:
  slug: levels-of-depth
  status: proposal
  topics:
    - education
    - open-science
  opened: 2026-12-11
  opened_by: "the author"
  reviewed: false
---

# Levels of depth: from 30 seconds to the paper

Every explanation on OSOS is offered as a ladder: the idea in 30 seconds, then one step deeper and harder at a time, down to the paper and the technical record. Going deeper is one click and is never required. The author asked for this on 2026-12-11.

**Status:** proposal · **Opened:** 2026-12-11 · **Slug:** `levels-of-depth` · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=levels-of-depth)

This project was just opened. Everything on this page can change; every change is kept in Git.

## What is wanted and why

Every explanation on OSOS is offered as a ladder: the idea in 30 seconds, then one step deeper and harder at a time, down to the paper and the technical record. Going deeper is one click and is never required. The author asked for this on 2026-12-11.

## How it relates to other projects

- [Video explanations with AI](../video-explanations/video-explanations.md) is the pipeline that makes the videos. This project says which videos are needed, at which level, and where they are shown.
- It tries two ways of the map: linear learning paths (W-3) and narrated video (W-2).
- The proposal is in [the proposal](levels-of-depth-proposal.md). AI draft, not reviewed by a person.

## Deliverables

<!-- deliverables:table -->
| ID | Deliverable | Acceptance criterion | Meets | Status |
|---|---|---|---|---|
| D1 | The ladder on the landing page | From the landing page a visitor reaches every rung (30 seconds, 1 minute, 5 minutes, the paper, the technical record) by following only the 'Go deeper' links, with no dead end, on a phone and on a desktop; a rung without a video shows text and no empty player | Open science, everyone understands (explanations that start with the idea and go deeper on request) | Ready to test, AI draft, not checked by a person |
| D2 | One short video per school of open science | Five videos of 45 to 60 seconds, one per school, each showing the real part of OSOS on screen, with captions and the same words as text on the page; made with the Video explanations pipeline; a person has listened to each | Open science, everyone understands (narrated video at the 5-minute rung) | Ready to test, AI draft, not checked by a person |
| D3 | The ladder on project pages | Every project page shows the same ladder, built from the project's own package (idea, 1 minute, 5 minutes, details, paper, records, code); no project name or id is written in the code; a project with a missing level shows the levels it has | Open science, everyone understands (the same depth ladder for every project) | Ready to test, AI draft, not checked by a person |
| D4 | A measure of whether people understand | A test with at least 5 people who are not the author: after the 30-second rung each says in their own words what OSOS is, after the 1-minute rung each names 3 of the 5 things open science asks for; the result is published per rung, failures included | Open science, everyone understands (a published check that people understand) | Planned |

0 of 4 approved by a person.

:::{admonition} D1: The ladder on the landing page
:class: deliv-block
:name: deliverable-D1

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Open science, everyone understands (explanations that start with the idea and go deeper on request)

**Criterion:** From the landing page a visitor reaches every rung (30 seconds, 1 minute, 5 minutes, the paper, the technical record) by following only the 'Go deeper' links, with no dead end, on a phone and on a desktop; a rung without a video shows text and no empty player

**Test it** (about 3 minutes): in the workbench on the author's computer (not on the public site)

1. Open the landing on a phone and tap only the Go deeper buttons from the top
2. Check you reach The technical record with no dead end

**Evidence:** screenshot `dev/shots/2026-12-11/pm/ladder/ladder-375-full.png`

**Delivered by:** claude-sonnet-5-5 (AI agent)

:::

:::{admonition} D2: One short video per school of open science
:class: deliv-block
:name: deliverable-D2

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Open science, everyone understands (narrated video at the 5-minute rung)

**Criterion:** Five videos of 45 to 60 seconds, one per school, each showing the real part of OSOS on screen, with captions and the same words as text on the page; made with the Video explanations pipeline; a person has listened to each

**Test it** (about 6 minutes): in the workbench on the author's computer (not on the public site)

1. Play each of the five videos from the list under The five, one at a time
2. Listen: do the words match the screen and the page text?

**Evidence:** screenshot `video/out/school-3-infrastructure-en.mp4`

**Delivered by:** claude-sonnet-5-5 (AI agent)

:::

:::{admonition} D3: The ladder on project pages
:class: deliv-block
:name: deliverable-D3

**Status:** Ready to test, AI draft, not checked by a person

**Meets:** Open science, everyone understands (the same depth ladder for every project)

**Criterion:** Every project page shows the same ladder, built from the project's own package (idea, 1 minute, 5 minutes, details, paper, records, code); no project name or id is written in the code; a project with a missing level shows the levels it has

**Test it** (about 3 minutes): in the workbench on the author's computer (not on the public site)

1. Open the OSOS project page and the Levels of depth project page on a phone
2. Check each shows only the levels it has

**Evidence:** screenshot `dev/shots/2026-12-11/pm/ladder/project-ladder-osos-375.png`

**Delivered by:** claude-sonnet-5-5 (AI agent)

:::
<!-- /deliverables -->
