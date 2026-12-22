---
title: "Import scientific knowledge from Wikipedia: proposal"
options:
  provenance:
    made_by: "AI: claude-opus-5-5"
    prompt: provenance/prompts/40-opus-wiki-import-proposal-seed.md
    human_reviewed: false
---

# Import scientific knowledge from Wikipedia

**Fill the Open Science wiki and map with Wikipedia's scientific articles, add plain versions and learning material on top, and know what each size of import costs before anyone starts.**

**Status:** queued, not started (a small showcase seed exists) · **ID:** `proposal/wiki-import` · **Part of:** [Open Science](../../projects/osos/osos-overview.md) · **Addresses:** [osos/I-016](../../decisions.md#i-016) · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus=proposal/wiki-import) · Funding: none yet; the author pays for now

This is an open proposal, drafted by AI from the author's direction of 2026-12-09. No person has reviewed it yet. The proposal text is CC-BY 4.0; pages imported from Wikipedia are CC BY-SA 4.0 and are marked as such. Every key statement is a numbered claim (C1, C2, ...) with its source, listed in the [details](wiki-import-details.md#claims), and each claim is a node on the map.

## In short

The author wants one part of Open Science to work like a wiki, filled with everything scientific from Wikipedia, so that the map has topics to connect to and learners have something to read. Wikipedia's text may be reused under CC BY-SA 4.0 if Open Science credits it, says what it changed and shares its changes under the same licence (C1, C2). English Wikipedia has about 7.3 million articles (C3), of which roughly 1.1 to 1.8 million are about science, society, education or philosophy, by Wikipedia's own topic labels (C4). Copying the text costs nothing. What costs money is the work Open Science adds: AI-written plain versions, learning material, hosting at scale and, above all, people checking that the plain versions are right.

- **Read the plain explanation:** [What this proposal is about, for everyone](wiki-import-explanation.md)
- **Read the method, budget and risks:** [Details](wiki-import-details.md)
- **See the showcase:** the [wiki](../../wiki.md) already has about 100 main topics, made as a sample of scope A.

## Three sizes, at a glance

| Scope | What | Articles | AI tokens (low to high) | Hosting per year | Review hours | Engine |
|---|---|---|---|---|---|---|
| **A** | Main topics and the disciplines they belong to | about 100 | \$2 to \$33 | €0 (current server) | 42 to 83 h | MyST pages, as now |
| **B** | A science subset chosen from Wikidata and Wikipedia's vital articles | about 5,000 (C5, C6) | \$32 to \$1,010 | €0 to €204 | 210 to 420 h (10 % sample) | Pages generated from data, not MyST |
| **C** | All science and scholarly articles | 1.1 to 1.8 million (C4) | \$5,700 to \$334,000 if done for all; far less if made on demand | €204 to €1,026 | 190 to 5,900 h (0.1 to 1 % sample) | On-demand rendering or a wiki engine |

Getting the text from Wikipedia is free in every scope, through its public API or its database dumps (C7, C8). AI prices are Anthropic's list prices checked on 2026-12-09 (C9); hosting prices are Hetzner's (C12). Review hours are times; the hourly rate is **not yet set**. All figures are estimates, not quotes. How they were worked out is in the [details](wiki-import-details.md#budget).

**Recommendation:** finish scope A (done as a seed, waiting for review), then do scope B only after the verification process ([osos/Q-011](../../decisions.md#q-011)) exists. Scope C should not copy everything: it should show Wikipedia's text on demand and add Open Science layers only where people actually read or ask.

## Deliverables

| ID | Deliverable | Acceptance criterion | Scope | Status |
|---|---|---|---|---|
| D1 | Seed of main topics | About 100 topic pages, each with the quoted Wikipedia summary, exact revision, licence, plain version, connections and further reading; map nodes link to them | A | Done as a draft, 2026-12-09; not reviewed |
| D2 | Licence and attribution rules | A written rule for CC BY-SA pages next to CC-BY pages, checked by a person against Wikipedia's licence terms | A | Not started |
| D3 | Review of the seed | Every plain version checked against its source by a person, with a recorded verdict | A | Not started; needs Q-011 |
| D4 | Sync and diff | A script that refetches each page, shows what changed on Wikipedia since the last import, and commits the change in Git | A, B | Not started |
| D5 | Scope B pipeline and engine | 5,000 topic pages generated from data in under 10 minutes on the current server, with the map neighbourhood of each | B | Not started |
| D6 | Scope C design | A tested prototype of on-demand pages with caching, and a measured cost per 1,000 page views | C | Not started |

**Next:** [read the plain explanation](wiki-import-explanation.md), or go straight to the [details](wiki-import-details.md).
