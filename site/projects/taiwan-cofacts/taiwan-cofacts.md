---
title: "Cofacts and humour over rumour"
project:
  slug: taiwan-cofacts
  status: active
  kind: case study
  part_of: taiwan-digital-democracy
  topics:
    - disinformation
    - civic-tech
    - prebunking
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

# Cofacts and "humour over rumour"

Two answers to false rumours. **Cofacts** is a chatbot on LINE, the chat app most people in Taiwan use: you forward a doubtful message, and volunteers' fact-checks come back, automatically if the message was checked before. **"Humour over rumour"** is the government's way: answer a trending rumour within hours with a short, funny picture that spreads further than the rumour, instead of deleting posts.

**Status:** case study, part of [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md) · **Slug:** `taiwan-cofacts`

:::{note}
**AI draft, not reviewed.** Sources read on 2026-12-10. The Cofacts "about" page refused automated access; Cofacts facts come from Nieman Lab (2018) and search summaries.
:::

## Cofacts in more depth

- **What it is.** "Collaborative fact-checking", built by the g0v community. Users forward suspicious LINE messages to the bot; they go into a public database; volunteer editors write replies; repeat messages get earlier replies instantly. If editors disagree, several replies are sent and the user judges ([Nieman Lab, 21 August 2018](https://www.niemanlab.org/2018/08/line-is-another-chat-app-rife-with-spam-scams-and-bad-information-the-volunteer-supported-cofacts-is-fact-checking-them-in-the-open/), accessed 2026-12-10).
- **Why LINE matters.** Rumours circulate in closed family groups, where they are "convenient to forward, but not easy to rebut", and outsiders never see them (Nieman Lab).
- **Numbers (2018).** Over three months, more than 46,000 messages received, 35,180 answered automatically; about 250 new messages a week; fewer than 12 active editors (Nieman Lab). Later figures (over 20,000 inquiries a month; the project began at a 2016 g0v hackathon and went live in 2017) come from search summaries and were not read in a primary source.
- **Open data.** The database is published as a dataset (on Hugging Face as `Cofacts/line-msg-fact-check-tw`), under CC BY-SA 4.0 with a data user agreement (search summary of [github.com/cofacts/opendata](https://github.com/cofacts/opendata)).
- **Limits** named in 2018: a rogue editor could hijack the open model; few editors mean long waits; Cofacts cannot see rumours among users who do not use it; rumours keep circulating after a reply (Nieman Lab). A 2023 article reports Cofacts was never adopted by government as a key anti-disinformation tool ([Daily Beast via Yahoo](https://ca.news.yahoo.com/taiwan-tried-digitize-democracy-huge-084810185.html)).

## Humour over rumour in more depth

- **The rule.** Audrey Tang described a "triple-two" principle: within **two hours**, release **two pictures**, each under **200 characters**, so the clarification spreads further than the rumour and people link the topic with humour rather than outrage ([Tang interview, 3 November 2020, archive.tw](https://archive.tw/speech/440478), accessed 2026-12-10). A moda transcript says "200 words" instead of characters, and some secondary sources say "20 minutes"; the 20-minute version has no primary source found and is probably wrong.
- **Earlier target.** In 2019 Tang said each ministry had a team that must produce "an equally or more convincing narrative" within an hour of detecting a campaign, and that flagged posts stay up with a warning: "definitely not a notice and takedown system" ([CPJ, May 2019](https://cpj.org/2019/05/qa-taiwans-digital-minister-on-combatting-disinfor/), accessed 2026-12-10).
- **Example.** In February 2020 a rumour said toilet paper would run out because its pulp was used for masks. Within hours the Premier posted a cartoon of himself wiggling his bottom, a pun on the Mandarin words for "stockpile" and "bum", with a table showing the pulp came from elsewhere ([GovInsider, 2020](https://govinsider.asia/intl-en/article/audrey-tang-digital-minister-how-taiwan-used-memes-to-fight-pandemic-rumours), accessed 2026-12-10). The health ministry also explained distancing in units of Shiba Inu dogs (GovInsider).
- **Evidence.** The sources read give examples, not measurements. No study was found that measures whether humour-over-rumour reduced belief in rumours.

## What Open Science can take from it

- Open Science's [propaganda research](../../projects/wlf-propaganda/wlf-overview.md) studies manipulation; Cofacts shows a **public, open database of reported claims with replies** that people can query. Open Science claims with sources and counter-claims are a similar structure.
- Fast, plain, friendly corrections fit Open Science's plain-language principle and its [Explaining propaganda](../../projects/explaining-propaganda/explaining-propaganda.md) project. Whether humour works for Persian-speaking audiences facing state propaganda is untested.

**Next:** [Alignment Assemblies on AI](../taiwan-alignment-assemblies/taiwan-alignment-assemblies.md) · **Up:** [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 52](https://ososcience.duckdns.org/provenance-files/prompts/52-taiwan-digital-democracy-case-study.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/taiwan-cofacts/commits/branch/main/site/projects/taiwan-cofacts/taiwan-cofacts.md) · [AI provenance](../../provenance.md)*
