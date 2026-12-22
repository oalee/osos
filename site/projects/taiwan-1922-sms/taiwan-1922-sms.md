---
title: "1922 SMS contact tracing"
project:
  slug: taiwan-1922-sms
  status: active
  kind: case study
  part_of: taiwan-digital-democracy
  topics:
    - privacy
    - public-health
    - digital-democracy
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

# 1922 SMS contact tracing

From May 2021, people in Taiwan checked in at shops and restaurants by scanning a QR code that opened a ready-made text message to the number **1922**; they only pressed "send". No app, no form. The phone company kept the venue code and time with the phone number for **28 days**, for contact tracers only. It was quick and used billions of times, but a judge's report that police had used the data started a real dispute about trust.

**Status:** case study, part of [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md) · **Slug:** `taiwan-1922-sms`

:::{note}
**AI draft, not reviewed.** Sources read on 2026-12-10. The government's account and the human-rights group's account disagree on police use; both are given.
:::

## How it was designed

From Audrey Tang and Sheau-Tyng Peng, "The Gold Standard: 1922 SMS", PDIS blog, 26 August 2021 ([pdis.nat.gov.tw](https://pdis.nat.gov.tw/en/blog/%E7%9C%81%E5%8A%9B%E5%AE%89%E5%BF%83%E7%9A%84%E7%B0%A1%E8%A8%8A%E5%AF%A6%E8%81%AF%E5%88%B6/), accessed 2026-12-10):

- **No app**: the phone camera opens a text message; anyone with any phone can use it.
- **Data stays with the phone company**, not in a central government database.
- Contact tracers request records for a number through a "Contact Tracing Assistance Platform"; records "can only be accessed online and never saved"; logs are deleted after 28 days.
- **Anyone can check** whether tracers looked up their number in the last 28 days (an access-record service, from 4 August 2021).
- Principle: "Data can only be appropriately used if it's appropriately sourced."

## Scale and end

- Launched 19 May 2021 under the nationwide level 3 alert ([Taipei Times, 22 June 2021](https://taipeitimes.com/News/taiwan/archives/2021/06/22/2003759599), accessed 2026-12-10).
- More than **4.77 billion** texts over its lifetime according to Taiwan's CDC; a legislator cited NT\$0.1 per text and said a NT\$300 million budget was not enough; the requirement was announced to end on 27 April 2022 ([Wikipedia: COVID-19 contact tracing in Taiwan](https://en.wikipedia.org/wiki/COVID-19_contact_tracing_in_Taiwan), which cites the CDC and United Daily News; accessed 2026-12-10).

## The dispute about police access

| Who | What they said | Source (accessed 2026-12-10) |
|---|---|---|
| A Taichung District Court judge (June 2021) | Wrote in a newspaper that the Criminal Investigation Bureau had used 1922 data to track a suspect, citing a warrant application he reviewed | [Taipei Times, 22 June 2021](https://taipeitimes.com/News/taiwan/archives/2021/06/22/2003759599) |
| National Communications Commission (20 June 2021) | The service "has never been used in criminal investigations"; only the CECC can request data; telecoms must delete messages after 28 days | Taipei Times, same article |
| Deputy Interior Minister | Police stations had been reminded to exclude 1922 messages from criminal investigations | Taipei Times, same article |
| Tang and Peng (August 2021) | After the judge's concern, the Ministry of Justice concluded 1922 SMS "does not constitute a private communication" under the surveillance law, and operators and judicial authorities were preparing to exclude it from law-enforcement surveillance | PDIS blog |
| Taiwan Association for Human Rights (January 2022) | Police had used 1922 data obtained from a telecom; the CDC broke its promise of pandemic-only use; criticised the centralised design and the "fuzzy" legal basis; also criticised phone-location "electronic fences" and the tagging of over 150,000 people as "high-risk" after the Wanhua outbreak without consent | [TAHR](https://www.tahr.org.tw/en/news/3126/) |

**Reading the dispute.** The NCC denied police use; the later government blog does not repeat the denial but describes steps to close the gap the judge found; TAHR states that police use happened. The sources read do not settle the facts of the single case. What is clear: the promise "only for disease control" rested on practice, not on a specific law, and that is what TAHR asked to fix: "Disease control and privacy do not need to be a zero-sum game."

## What Open Science can take from it

- **Collect the minimum and say who holds it.** 1922 stored three fields with a deletion date. Open Science's privacy rules (pseudonyms, no IP addresses, deletion dates) follow the same idea.
- **Let people check who looked at their data.** The access-record service is a good pattern for any Open Science data about participants.
- **Promises need rules, not only goodwill.** For Open Science, and above all for Iranian participants, a privacy promise must be backed by design (data that does not exist cannot be handed over), not only by policy.

**Next:** [Cofacts and "humour over rumour"](../taiwan-cofacts/taiwan-cofacts.md) · **Up:** [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 52](https://ososcience.duckdns.org/provenance-files/prompts/52-taiwan-digital-democracy-case-study.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/taiwan-1922-sms/commits/branch/main/site/projects/taiwan-1922-sms/taiwan-1922-sms.md) · [AI provenance](../../provenance.md)*
