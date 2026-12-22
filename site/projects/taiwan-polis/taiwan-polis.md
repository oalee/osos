---
title: "Pol.is and opinion mapping"
project:
  slug: taiwan-polis
  status: active
  kind: case study
  part_of: taiwan-digital-democracy
  topics:
    - polis
    - deliberative-democracy
    - consensus-measurement
    - taiwan
  opened: 2026-12-10
  opened_by: "the author"
  reviewed: false
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/52-taiwan-digital-democracy-case-study.md
    human_reviewed: false
---

# Pol.is and opinion mapping

Pol.is is a website where many people react to short statements: **agree, disagree or pass**. They can add their own statements but cannot reply to each other, so there is nothing to fight over. The software groups people who vote alike and shows which statements **every group** supports. Those statements are the common ground.

**Status:** case study, part of [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md) · **Slug:** `taiwan-polis`

:::{note}
**AI draft, not reviewed.** Sources read on 2026-12-10.
:::

## How it works, step by step

1. Organisers write a question and 10–20 **seed statements** in plain language. In the Uber case, the vTaiwan community first "interpreted legal jargon to write the topic description and then posted default statements in plain language" ([Hsiao et al. 2018](https://doi.org/10.31235/osf.io/xyhft), accessed 2026-12-10).
2. Participants see one statement at a time and vote. They may add a statement; moderators approve it before others see it.
3. The software places each person on a map by their votes and finds groups. The 2018 paper names the methods: principal component analysis and k-means clustering. A peer-reviewed description is Small et al., *Polis: Scaling deliberation by mapping high dimensional opinion spaces* (2021), already in the Open Science map as `work/small2021polis`.
4. A live report shows the groups, what divides them, and the statements with broad agreement across groups.
5. Because people see the map while voting, many write statements that might win the other side. In the Uber case this produced a short list of points nearly everyone accepted, such as rider safety and insurance ([MIT Technology Review, 2018](https://www.technologyreview.com/2018/08/21/240284/the-simple-but-ingenious-system-taiwan-uses-to-crowdsource-its-laws/), accessed 2026-12-10).

## Example: Uber, 2015

Four groups first appeared (taxi drivers, Uber drivers, Uber passengers, non-Uber passengers) and merged into two. 87% of group 1 agreed that the ministry should "actively outlaw unlicensed passenger vehicles"; 93% of group 2 took the opposite side (Hsiao et al. 2018). The agreed statements later shaped the regulation described on the [vTaiwan page](../taiwan-vtaiwan/taiwan-vtaiwan.md).

## Who makes it and the licence

- Pol.is was created in Seattle in 2011 (MIT Technology Review, 2018) and is maintained by the Computational Democracy Project, a US non-profit ([compdemocracy.org](https://compdemocracy.org/), accessed 2026-12-10).
- The code is open source under "AGPLv3 with additional permission under section 7", and self-hosting is documented ([github.com/compdemocracy/polis](https://github.com/compdemocracy/polis), accessed 2026-12-10). The repository README did not say whether participants can join with no login at all; that still needs checking in the code (the [Iran proposal](../../proposals/digital-democracy-iran-details.md) lists the same open question).
- The project calls vTaiwan "the longest-running national-scale use of Polis" ([compdemocracy.org case study](https://compdemocracy.org/Case-studies/2014-vtaiwan/), accessed 2026-12-10).

## Newer developments (2023–2026)

- **LLM summaries.** vTaiwan now uses Pol.is to map groups and large language models to explain what separates them, with a person checking every AI summary. They report that AI is less reliable in Traditional Chinese and once "polished" a statement so that an ambiguous term changed meaning ([People Powered, 2025](https://www.peoplepowered.org/news-content/digital-participation-case-study-taiwan), accessed 2026-12-10).
- **Talk to the City**, an open-source tool from the AI Objectives Institute, uses an LLM to extract arguments from free text and cluster them; it was used with Pol.is in Taiwan from 2023 (moda transcript, [November 2023](https://moda.gov.tw/press/background-information/8857), accessed 2026-12-10). Its developers describe results as "accurate but not precise" because of LLM errors (seen in a search summary only; not read in full).
- **Polis 2.0.** A conference write-up says Polis 2.0 was launched at TICTeC 2025. The Computational Democracy Project home page and GitHub README read on 2026-12-10 did **not** mention a 2.0 release, so this is **not confirmed**.

## Limits

- **Self-selection.** Whoever turns up votes; results describe participants, not the population.
- **Seeding and moderation shape the map.** Which statements are seeded and which are approved matters. Open Science's Q&A design already says every result must state self-selection and record seeds and moderation ([docs/QA.md §4.2](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/QA.md)).
- **Manipulation.** Coordinated accounts could vote in blocks. This is the Open Science [bug "people can be manipulated"](https://ososcience.duckdns.org/explore/#/map?focus=bug/manipulation) in a new place.
- **Hosting.** The hosted pol.is service sees participants' network data; for sensitive topics only a self-hosted instance after a threat model is acceptable (Open Science Q&A design, §6).

**Next:** [Join, participation officers and the Presidential Hackathon](../taiwan-join/taiwan-join.md) · **Up:** [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 52](https://ososcience.duckdns.org/provenance-files/prompts/52-taiwan-digital-democracy-case-study.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/taiwan-polis/commits/branch/main/site/projects/taiwan-polis/taiwan-polis.md) · [AI provenance](../../provenance.md)*
