---
title: "What Open Science can learn from Taiwan"
project:
  slug: taiwan-lessons-for-osos
  status: active
  kind: case study
  part_of: taiwan-digital-democracy
  topics:
    - digital-democracy
    - deliberative-democracy
    - platform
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

# What Open Science can learn from Taiwan

Open Science wants a democratic layer: people raise a problem, see who shares it, discuss it, and get to proposals that answer it. Taiwan has run versions of this for ten years. This page sorts what transfers to Open Science, what does not, and what must change for Iranian participants, who may need to stay anonymous.

**Status:** case study, part of [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md) · **Slug:** `taiwan-lessons-for-osos`

:::{note}
**AI draft, not reviewed.** These are suggestions drawn from the other pages of this case study, not findings. The design options are in [docs/VTAIWAN-FOR-OSOS.md](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/VTAIWAN-FOR-OSOS.md) and in the dev dashboard as option set O-015.
:::

## What transfers

| From Taiwan | Why it fits Open Science | Already in Open Science? |
|---|---|---|
| Four stages: proposal → opinion → reflection → decision ([vTaiwan](../taiwan-vtaiwan/taiwan-vtaiwan.md)) | Matches the planned thread problem → discussion → proposal | partly: problems, proposals and the idea map exist; the opinion and reflection steps do not |
| **Accountability gate**: no case without someone who must answer | Stops "openwashing": asking for views nobody acts on | no |
| **Plain-language interpretation** before voting | Open Science writes plain explanations first | yes, as a principle |
| **Opinion map** of agree/disagree statements ([Pol.is](../taiwan-polis/taiwan-polis.md)) | Finds common ground without debate threads | planned (`osos/I-003`), Pol.is runs locally as a trial |
| **Threshold that forces an answer** ([Join](../taiwan-join/taiwan-join.md)) | Simple and fair for "me too" counts | no |
| **Everything documented** | Git keeps every version | yes |
| **Open data first** ([mask map](../taiwan-mask-map/taiwan-mask-map.md)) | Others can build on this site's data | partly: data in Git, no public API yet |
| **Minimum data, deletion dates, "who looked at my data"** ([1922 SMS](../taiwan-1922-sms/taiwan-1922-sms.md)) | Needed for participant safety | partly: privacy gate and pseudonyms |
| **Random invitation** ([Alignment Assemblies](../taiwan-alignment-assemblies/taiwan-alignment-assemblies.md)) | Resists coordinated flooding | no |

## What does not transfer

- **Scale.** vTaiwan reported about 200,000 participants over its life; Join reached millions. Open Science starts with tens of people. A Pol.is map with 20 voters shows little; the process must be useful at small numbers.
- **Government commitment.** vTaiwan worked when ministries agreed to answer and faded when they stopped. Open Science has no ministry. The "competent authority" in Open Science is the project owner or the person who can change a page; the promise can only be: a named person answers in public by a date.
- **A free, safe public sphere.** Taiwanese participants use real phone numbers and meet in public. Iranian participants, inside Iran or with family there, can be identified and punished. For them:
  - no phone number, e-mail or real name; pseudonyms only; no IP addresses stored;
  - only aggregate results published, never individual votes;
  - self-hosted tools only, after the threat model of the [Iran proposal](../../proposals/digital-democracy-iran-details.md);
  - expect organised manipulation, as the [WLF study](../../projects/wlf-propaganda/wlf-overview.md) found on Persian Twitter.
  These rules conflict with some Taiwanese defences against manipulation (verified phone numbers, random invitations by text). That trade-off has no clean answer and must be tested.
- **Trust in one person's office.** Much of Taiwan's model ran through one minister's office. Open Science has one maintainer; that is the same risk.

## Open questions

- Can a self-hosted Pol.is run with no login and still resist ballot stuffing?
- At what number of participants is an opinion map meaningful?
- Who is the "accountable authority" for a problem that no Open Science project owns?

**Up:** [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 52](https://ososcience.duckdns.org/provenance-files/prompts/52-taiwan-digital-democracy-case-study.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/taiwan-lessons-for-osos/commits/branch/main/site/projects/taiwan-lessons-for-osos/taiwan-lessons-for-osos.md) · [AI provenance](../../provenance.md)*
