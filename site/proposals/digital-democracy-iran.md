---
title: "Digital democracy under dictatorship: Iran as a case study (proposal)"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Digital democracy under dictatorship: Iran as a case study

**Can people who live under a dictatorship, or who fled one, deliberate online and find common ground without putting themselves in danger? A safety-first research proposal, starting with Iran.**

**Status:** idea, written as a proposal (not started) · **ID:** `proposal/digital-democracy-iran` · **Addresses:** [osos/I-015](../decisions.md#i-015) · **Related:** [osos/I-007](../decisions.md#i-007) deliberative digital democracy · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=proposal/digital-democracy-iran) · Funding: none

This is an open proposal (CC-BY 4.0), drafted by AI from one sentence of the author: "or do digital democracy research in context of dictatorships, case study Iran". No person has reviewed it yet. Everything below is a first draft to be challenged.

## 1. Summary

Deliberative democracy asks that decisions come from reasoned discussion among the people affected [@bachtiger2018oxford]. Online tools such as Pol.is let thousands of people state positions, vote on each other's statements, and see where they agree [@small2021polis]. In Taiwan, the vTaiwan process used such tools in open consultations with the government [@hsiao2018vtaiwan]. Those are democracies. Under a dictatorship, the same tools meet surveillance, censorship and organised manipulation [@feldstein2021rise; @deibert2019road]. This project asks what digital deliberation can do there, and how to make it safe. It starts with a literature review and a threat model, and only then, if the safety case holds, a small pilot with people from the Iranian diaspora.

## 2. Why Iran

- **The author's case.** The OSOS project on [propaganda around Woman Life Freedom](../projects/wlf-propaganda/wlf-overview.md) already studies Iranian online discourse, so the project has language skills, context and data on propaganda in this setting.
- **A contested online space.** Research describes Iranian Twitter activism as taking place "in times of computational propaganda" [@kermani2023mahsaamini], and the WLF thesis found coordinated ideological groups using the same movement hashtags for opposite aims ([Chapter 7](../projects/wlf-propaganda/wlf-paper-7-discussion.md)). Any deliberation tool here must expect manipulation.
- **A large diaspora** that discusses Iran's future in public, often under pseudonyms. Its size and composition are not estimated here.

## 3. Research questions

- **RQ1 Literature.** What is known about online deliberation and participation under authoritarian rule: what has been tried, what harmed participants, what worked?
- **RQ2 Safety.** What threat model and safeguards make online deliberation safe enough for participants and their families? What must never be collected?
- **RQ3 Feasibility.** In a pilot with diaspora participants, do people take part, does the opinion map show groups and statements that bridge them, and does manipulation appear?
- **RQ4 Comparison.** What carries over from deliberation in democracies (for example vTaiwan) to authoritarian settings, and what does not? Cases are chosen in the literature review.

## 4. Safety and ethics first

No data are collected until this section is done, reviewed by people with security experience, and approved by an ethics board.

**Threat model (draft).**

| Who could cause harm | What they might do | Main safeguard |
|---|---|---|
| State security services | Identify participants or their families; pressure them | Collect no identifying data; no participants inside Iran in the pilot |
| Organised propaganda networks | Flood the discussion, fake consensus, discredit the process | Moderation rules published in advance; analysis of vote patterns for coordination, as studied in the WLF project |
| Other participants | Expose or harass someone | Pseudonyms only; no direct messages; statements are moderated |
| The platform host or a data breach | Leak logs | Self-hosting; no IP address or e-mail stored; minimum retention; published deletion date |

**Rules.**

- **Pseudonymity.** Participants never give a real name, e-mail, phone number or social media account. Whether Pol.is can run without any login is to be checked in its code (it is open source under the AGPL-3.0 licence, [repository](https://github.com/compdemocracy/polis), checked 2026-12-09).
- **No identifying data.** No IP addresses, device fingerprints or location are stored. Demographic questions are limited to broad categories and are optional.
- **No participants inside Iran** in the first pilot. Any later step inside Iran needs a separate safety case.
- **Informed consent in Persian and English**, saying plainly what is stored, who can see it, and the remaining risks.
- **Only aggregates are published:** groups, statements and vote shares, never individual voting records.
- **Stop rules.** The pilot stops if there are signs of infiltration, doxxing or threats, and the reason is published.

## 5. Method options

1. **Literature review** (RQ1, RQ4). A structured review of research on digital repression, online deliberation and participation in authoritarian contexts, starting from the cited works. Output: a report and an annotated bibliography in the OSOS citation tree.
2. **Threat model and safety case** (RQ2). Written with security practitioners and people from the diaspora; published.
3. **Diaspora deliberation pilot** (RQ3). One Pol.is-style conversation on a question chosen with diaspora groups (for example, which principles should guide a future constitution, linking to [osos/I-008](../decisions.md#i-008)), in Persian and English, with 100 to 300 participants, moderated by Persian speakers.
4. **Comparative case study** (RQ4), if the review finds suitable cases.

## 6. Deliverables

| # | Deliverable | Measure | Due | Status |
|---|---|---|---|---|
| 1 | Literature review | report and annotated bibliography, at least 40 sources | month 3 | not started |
| 2 | Threat model and safety case | published; reviewed by at least two people with security experience | month 4 | not started |
| 3 | Ethics approval | written approval | month 5 | not started |
| 4 | Pilot | 100 to 300 participants; opinion map; manipulation check | month 7 | not started |
| 5 | Report and open data | report; aggregated data in Git | month 8 | not started |

## 7. Cost estimate

| Item | Low | High | Price source and date |
|---|---|---|---|
| Literature review: 80 h at €15.20 / 160 h at €21.03 (research assistant) | €1,216 | €3,365 | German states' guideline for student and graduate assistant pay (TdL, 30 March 2026; [PDF, University of Siegen](https://www.uni-siegen.de/files/default/media/documents/2026-04/2026-04-01__rl__tdl_arbeitsbedingungen_whk_shk_april_2026.pdf)), checked 2026-12-09 |
| Self-hosted Pol.is server, 6 months (CX33 €8.99 / CX43 €16.49 per month, excluding VAT) | €54 | €99 | [Hetzner cloud price list](https://www.hetzner.com/cloud/cost-optimized), checked 2026-12-09; the page showed these plans as "currently unavailable" |
| Persian moderation and translation, 40 to 80 h at \$15 to \$25 | \$600 | \$2,000 | Indicative only: web search of Upwork rates for Persian work on 2026-12-09; the pages refused automated access, so **not verified** |
| Participant compensation, 100 to 300 people × 30 minutes at \$12 per hour, recruited directly / through Prolific (+33.3% fee) | \$600 | \$2,400 | [Prolific pricing help article](https://researcher-help.prolific.com/en/articles/445239-what-is-your-pricing) (recommended at least \$12 per hour; 33.3% academic platform fee), checked 2026-12-09; whether Prolific reaches the Iranian diaspora was **not checked** |
| Security review | not estimated | not estimated | |
| Ethics review | not estimated | not estimated | Depends on the institution |
| Researcher time | not estimated | not estimated | |
| **Total of estimated items** | **€1,270 + \$1,200** | **€3,464 + \$4,400** | Excludes all "not estimated" items |

## 8. Open questions

- Who hosts the project and its ethics review?
- Can a pilot be safe enough at all, or should the project stop at the literature review and the threat model?
- Should the first question be chosen by diaspora groups, and how are those groups chosen fairly?
- How can deliberation be protected against the coordinated campaigns the WLF project studies, without excluding real participants?

**Related:** addresses [osos/I-015](../decisions.md#i-015) · relates to [osos/I-007](../decisions.md#i-007) (deliberative digital democracy), [osos/I-003](../decisions.md#i-003) (Pol.is-style deliberation) and the [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) project

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 36](https://ososcience.duckdns.org/provenance-files/prompts/36-opus-knowledge-graph-content-schema.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/proposals/digital-democracy-iran.md) · [AI provenance](../provenance.md)*
