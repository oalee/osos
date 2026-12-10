---
title: "Digital democracy under dictatorship: Iran: details"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/36-opus-knowledge-graph-content-schema.md
    human_reviewed: false
---

# Digital democracy under dictatorship: Iran: deliverables, cost, risks and claims

**This page gives the measurable deliverables, the cost, the risks, the open questions and the claims with sources behind the [proposal](digital-democracy-iran.md).** The reasoning is in the [explanation](digital-democracy-iran-explanation.md).

## Safety and ethics first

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

## Deliverables

| # | Deliverable | Measure | Due | Status |
|---|---|---|---|---|
| 1 | Literature review | report and annotated bibliography, at least 40 sources | month 3 | not started |
| 2 | Threat model and safety case | published; reviewed by at least two people with security experience | month 4 | not started |
| 3 | Ethics approval | written approval | month 5 | not started |
| 4 | Pilot | 100 to 300 participants; opinion map; manipulation check | month 7 | not started |
| 5 | Report and open data | report; aggregated data in Git | month 8 | not started |

## Cost estimate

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

## Open questions

- Who hosts the project and its ethics review?
- Can a pilot be safe enough at all, or should the project stop at the literature review and the threat model?
- Should the first question be chosen by diaspora groups, and how are those groups chosen fairly?
- How can deliberation be protected against the coordinated campaigns the WLF project studies, without excluding real participants?

## Claims {#claims}

Each claim is one sentence with its source and what speaks against it, and is a node on the map that supports this proposal. All claims are AI drafts: no person has checked them yet. Source links were fetched on 2026-12-10.

| ID | Claim | Source | Counter-claims and limits | Map |
|---|---|---|---|---|
| C1 | Pol.is scales deliberation by mapping high-dimensional opinion spaces, so large groups can see where they agree. | [Small et al. 2021](https://doi.org/10.6035/recerca.5516) | Built for and described in democratic settings; safety under surveillance is not shown. | [claim/polis-opinion-mapping](https://ososcience.duckdns.org/explore/#/map?focus=claim/polis-opinion-mapping) |
| C2 | vTaiwan used online tools in open consultations with the Taiwanese government, in four stages from proposal to legislation. | [Hsiao et al. 2018](https://doi.org/10.31235/osf.io/xyhft) | A democracy with free media; what carries over to an authoritarian state is research question RQ4. | [claim/vtaiwan-open-consultation](https://ososcience.duckdns.org/explore/#/map?focus=claim/vtaiwan-open-consultation) |
| C3 | Authoritarian states use digital technology for surveillance, censorship and manipulation of social media. | [Feldstein 2021, record](https://api.crossref.org/works/10.1093/oso/9780190057497.001.0001); [Deibert 2019](https://doi.org/10.1353/jod.2019.0002) | General accounts; neither is about Iran alone. | [claim/digital-repression-and-unfreedom](https://ososcience.duckdns.org/explore/#/map?focus=claim/digital-repression-and-unfreedom) |
| C4 | The Pol.is code is published as open source under the AGPL-3.0 licence. | [Pol.is repository](https://github.com/compdemocracy/polis) | Whether it can run without any login is still to be checked in its code. | [claim/polis-open-source-agpl](https://ososcience.duckdns.org/explore/#/map?focus=claim/polis-open-source-agpl) |
| C5 | The #MahsaAmini movement on Twitter has been described as activism in times of computational propaganda. | [Kermani 2023, record](https://api.crossref.org/works/10.1080/14742837.2023.2180354) | One scholarly account. | [claim/kermani-mahsaamini-twitter](https://ososcience.duckdns.org/explore/#/map?focus=claim/kermani-mahsaamini-twitter) |

**Related:** addresses [osos/I-015](../decisions.md#i-015) · relates to [osos/I-007](../decisions.md#i-007) (deliberative digital democracy), [osos/I-003](../decisions.md#i-003) (Pol.is-style deliberation) and the [Woman Life Freedom propaganda](../projects/wlf-propaganda/wlf-overview.md) project

**Next:** back to the [overview](digital-democracy-iran.md) or the [explanation](digital-democracy-iran-explanation.md).
