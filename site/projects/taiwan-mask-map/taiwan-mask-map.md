---
title: "COVID mask map and open data"
project:
  slug: taiwan-mask-map
  status: active
  kind: case study
  part_of: taiwan-digital-democracy
  topics:
    - open-data
    - civic-tech
    - public-health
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

# COVID mask map and open data

In February 2020 masks were scarce in Taiwan. The government rationed them (**two masks per person per seven days**, bought with the health insurance card at pharmacies) and published **how many masks every pharmacy had left**, as open data updated every few minutes. Volunteers and companies turned that data into more than 100 maps and apps within weeks, so people could see where to go before queueing.

**Status:** case study, part of [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md) · **Slug:** `taiwan-mask-map`

:::{note}
**AI draft, not reviewed.** Sources read on 2026-12-10. Popular accounts say the data refreshed "every 30 seconds"; the only measured figure found is **every three minutes** (Yuan et al. 2020). The 30-second figure is not confirmed.
:::

## Timeline

| Date (2020) | What happened | Source (accessed 2026-12-10) |
|---|---|---|
| early February | A software engineer in Tainan built a map where people reported which shops had masks; it drew wide attention. A g0v account says the government then announced pharmacy sales and official stock data. | [Google blog](https://blog.google/around-the-globe/google-asia/25-covid-mask-map) (search summary); [g0v × WIRED notes](https://g0v.hackmd.io/WNGkzWvTSs6CGck2jr_fdA) |
| 6 February | Name-based rationing starts: two masks per resident per seven days, with the National Health Insurance (NHI) card. Audrey Tang announced the stock data platform on the same day. | [Yuan et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7199767); search summaries |
| February–March | The NHI Administration publishes real-time sales and stock for contracted pharmacies and some health centres "at an interval of three minutes". | Yuan et al. 2020 |
| by 15 March | The government's digital innovation office had recorded **134** apps; 110 were analysed: 67 websites, 21 social-network tools, 19 mobile apps, 3 others; made by 70 individuals, 37 companies, 2 governments, 1 NGO. | Yuan et al. 2020 |
| 12 March | **eMask** ("name-based mask distribution 2.0"): order online with the NHI card or citizen digital certificate, pay, and pick up at a convenience store; the first round was a trial for about 2.33 million people. | MOHW and NHI pages, Taiwan News, Taipei Times (search summaries) |
| 22 April | Version 3.0: order at kiosks in over 10,000 convenience stores. Versions 2.0 and 3.0 ended on 24 October 2021. | [NHI Administration](https://www.nhi.gov.tw/en/cp-294-dc8aa-8-2.html) (search summary) |

The academic source is: Yuan, Hsu, Lee, Chen, Chou and Hwang, "Where to buy face masks? Survey of applications using Taiwan's open data in the time of coronavirus disease 2019", *Journal of the Chinese Medical Association* 83(6):557–560, 2020 ([PMC7199767](https://pmc.ncbi.nlm.nih.gov/articles/PMC7199767), accessed 2026-12-10).

## How the open data was built

- The datasets were the **remaining mask count per NHI-contracted pharmacy**, combined with the list of pharmacies and clinics and their opening hours, released on a "Mask Supply and Demand Information Platform"; Audrey Tang worked with the NHI Administration to prepare them ([data.gov.tw news](https://data.gov.tw/en/news/13242), accessed 2026-12-10).
- g0v volunteers built a **pharmacies map** and **kept the cleaned data on GitHub "which can handle high traffic"**; another volunteer's app let users report wrong information, which was fed back into the shared data ([g0v × WIRED notes](https://g0v.hackmd.io/WNGkzWvTSs6CGck2jr_fdA)).
- The number of pharmacies differs between sources (about 5,860, 6,336 or 6,505), probably because they count at different dates or include health centres.

## How decisions were made and communicated

- Rationing was set by the Central Epidemic Command Center (CECC) (Yuan et al. 2020). The stock data was published on the day rationing started, not after.
- Feedback changed the design: eMask was added because working people and students had no time to queue (NHI Administration), and kiosks were added later.
- Tang later summarised the approach as "no lockdown" for the pandemic and "no takedown" for the infodemic, and said data "is about making the state transparent to the people, not the people transparent to the state" ([GovInsider, 2020](https://govinsider.asia/intl-en/article/audrey-tang-digital-minister-how-taiwan-used-memes-to-fight-pandemic-rumours), accessed 2026-12-10).

## What worked, and what is not shown

- **Worked:** within weeks there were many independent tools, built on one public dataset with no special permission. GovInsider quotes Tang that convenience-store partnerships gave over 95% of citizens access to masks (a claim, not independently checked).
- **Not shown:** Yuan et al. did not measure how much the apps were used or whether they made distribution fairer. Whether the map, as opposed to rationing itself, reduced queues was not measured in any source read.
- **Not everyone could use eMask easily:** foreign residents needed a registered NHI card and a card reader (Taipei Times, search summary).

## What Open Science can take from it

- **Publish the raw numbers early and let others build.** Open Science's finances pages and idea map are open data in Git in the same spirit; an API that others can build on is the next step.
- **Fix the data where people see the error**: a "report a correction" link on any number, routed back to the source file.

**Next:** [1922 SMS contact tracing](../taiwan-1922-sms/taiwan-1922-sms.md) · **Up:** [Taiwan's digital democracy](../taiwan-digital-democracy/taiwan-digital-democracy.md)

<!-- provenance-footer -->
---

*Made with AI (model claude-opus-5-5) from [prompt 52](https://ososcience.duckdns.org/provenance-files/prompts/52-taiwan-digital-democracy-case-study.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/taiwan-mask-map/commits/branch/main/site/projects/taiwan-mask-map/taiwan-mask-map.md) · [AI provenance](../../provenance.md)*
