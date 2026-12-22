---
title: "Knowledge tree: education science and open science: proposal"
proposer: "the author"
answers:
  - ref: requirement/democratic-open-science
    label: "Open science, everyone understands"
  - ref: goal/accessible-knowledge
    label: "Accessible knowledge"
answers_indirectly: []
funding:
  - funder: "the author"
    what: time
    amount: null
    currency: null
    state: committed
    at: "2026-12-11"
    note: "Own unpaid time; hours are estimated from Git history by tools/finances.py"
  - funder: "the author"
    what: money
    amount: null
    currency: EUR
    state: committed
    at: "2026-12-11"
    note: "The existing AI subscription and server, already counted once for the platform; no extra amount stated yet"
consultation:
  open: true
  blocking: false
  where: "the Say box on the project page"
---

# Proposal: a knowledge tree for education science and open science

**AI draft (claude-fable-5-2), written on 2026-12-11 from the author's instruction of that day. Not reviewed by a person.**

## What is wanted

The author: "start the knowledge-db tree project for educational sciences and open science." The author's clarification of the same day: the tree starts only as a branch towards education science (what the Open Science videos need) and open science, with a few samples, not as full projects. This is Phase 1 of the [Human knowledge tree](../human-knowledge-tree/human-knowledge-tree-proposal.md) and its only funded part (the parent is partly funded: 1 of 4 parts). The author pays for this part alone, with his time and money.

## Why these two fields, and why so small

- Open Science decisions already rest on them: the rules for videos rest on learning research, and the platform's purpose rests on what open science means. The sources for both were checked today (`dev/handoff/evidence-check-2026-12-11.md`, `site/references-learning.bib`, `site/references-openscience.bib`).
- That check found that an AI's recalled summaries of 24 sources were confirmed for only 10. So the first thing to prove is the method, not the size.
- Our critique of 2026-12-11 warns against producing pages that nobody reads. This part is three to five sample pages and ends with two real readers. Nothing more is written before they have read.

## What will be made

1. **A short topic list and the data model** for the branch: the topics the Open Science videos rest on and the open science topics next to them, which broader topic each belongs to, and the fields for topics, claims, sources, prerequisite links and historical links (parent proposal, section 4.1). Stored in the existing map and wiki; no new system.
2. **Three to five sample topic pages**, each in a plain and an expert version, written with the sources open, each claim with a recorded check. The first three are required; the last two are made only if the budget below allows:
   - open science and its five schools of thought (Fecher and Friesike, 2014);
   - multimedia learning (Mayer and Moreno, 2003; the Cambridge Handbook, cited per chapter);
   - cognitive load (Sweller, van Merriënboer and Paas, 2019; Sweller and Cooper, 1985; Kalyuga et al., 2003);
   - (optional) segmenting and the testing effect (Fiorella and Mayer, 2018; Mayer and Chandler, 2001; Roediger and Karpicke, 2006; Szpunar, Khan and Schacter, 2013);
   - (optional) video in learning (Noetel et al., 2021; Guo, Kim and Rubin, 2014, which measures attention, not learning).
3. **Prerequisite links** among the samples, each proposed, then accepted or rejected with a reason.
4. **A check with two real readers** who are not the author.

Historical links are left to Phase 3 of the parent, except where a source in hand already gives them.

## How it is judged

By the acceptance criteria in the deliverables table on the [project page](knowledge-tree-education-open-science.md), tested and approved by a person. The method counts as failed, and is changed before any further topic, if a reader cannot say what a topic is about or if a person finds an error in more than 1 of 20 claims.

## Cost

No extra money: AI runs inside the 140 EUR a month subscription, already counted once for the platform. The cost is the author's time, about 6 to 20 hours (valued at 190 to 650 EUR at the rate derived in `site/finances/settings.yml`, 32.31 EUR an hour) and AI use inside the existing subscription. These are estimates; the real hours go to the ledger and give the first measured cost per topic.

## Limits

Two readers show gross failures; they measure nothing. The checker of the expert versions is, for now, the author, who funds and proposes the work as well; the pages will say so. Sources are in English and the studies behind them mostly used university students in Western countries (Henrich, Heine and Norenzayan, 2010).

## References

All are in `site/references-learning.bib` or `site/references-openscience.bib`, with DOIs; the verdict for each is in the evidence check of 2026-12-11. Not checked there: Fecher and Friesike (2014), which is in the repository bibliography with its DOI (https://doi.org/10.1007/978-3-319-00026-8_2) and is read in full as part of D2. The Cambridge Handbook's abstract names no single principle, so D2 cites it by chapter or not at all.
