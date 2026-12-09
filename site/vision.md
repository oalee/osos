---
title: Vision
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5; section \"Bringing the schools of open science together\" written by claude-opus-5-5 from the author's direction of 2026-12-09"
    prompt: provenance/prompts/21-write-the-vision-page.md
    human_reviewed: false
---

# Vision

**A world where anyone can see how we know what we know, check it, and help improve it.**

OSOS aims for a public commons for thinking, deciding and acting together, owned by no single company or state. Research is written, reviewed and explained in the open. Anyone can follow how an answer was reached, how sure we are today, and how that has changed. Most of this is direction, not a promise. This page says which parts exist now and which do not.

## Bringing the schools of open science together

People mean different things by "open science". Researchers have grouped them into five schools of thought [@fecher2014open]. Most projects pursue one or two. **OSOS is built to implement all five.** The platform is not a tool that happens to be open; it is open science in practice, and it is open itself. Anyone can see how every part was made, and when someone finds an error, it can be corrected in the open:

| School | What it asks for | How OSOS answers it | Status |
|---|---|---|---|
| **Democratic** | Access to knowledge | Free to read without an account, and explained so that **everyone can understand it**: at several levels, in people's own languages, in text, pictures and video | Exists in early form |
| **Pragmatic** | Collaborative research | Anyone can review, suggest fixes, or become a co-author, with credit for every contribution | Planned: contribution opens after testing |
| **Infrastructure** | Open tools | Built from open-source tools; papers stay **updatable** like software, with a **full version history** of every change | Exists in early form |
| **Public** | Citizens taking part in science | Questions, problems and ideas from anyone; later, deliberation that finds common ground | Questions and decisions exist; participation planned |
| **Measurement** | New ways to show value | Every idea and proposal has **deliverables** that can be checked, so progress is **measurable** | Direction |

The hardest of these is the democratic one: making sure everyone understands, not just that everyone can open the file. That is why levels of knowledge are chosen with a method ([how audience levels are chosen](decisions.md#d-001)), and tested with real readers before they count.

(living-knowledge)=
## The heart of it: the living state of what we know

**The idea:** papers stay alive, and together they show the latest knowledge of humankind, including how it got there and how sure we are.

Today a paper is frozen the day it is published. Criticism, corrections and new evidence live elsewhere, if they are written down at all. A reader cannot easily see whether a finding still holds, who disputes it, or whether the field has moved on. On OSOS, the scientific community works in the open, so all of that becomes visible:

- **Papers live.** A paper is updated like software, with a full version history. You can open any earlier version and see exactly what changed and why.
- **Claims have a history.** Each main claim shows when it was proposed, when evidence was added, when a **counter-claim** was raised, how it was **argued and addressed**, and when, if ever, it was **accepted**.
- **Arguments are mapped.** For each claim you see the strongest arguments and counter-arguments side by side, each linked to its evidence. Minority views stay visible.
- **Consensus is measured, not assumed.** You see how many researchers in the field have assessed a claim, how many accept or reject it, and **their reasons**. Statistics show whether there is a consensus, how strong it is, and how it has changed over time.
- **Certainty is stated honestly.** Strength of evidence, agreement among experts, and public opinion are shown as three separate things. Popularity never changes a certainty rating. Certainty follows calibrated language, as the IPCC does: "likely" means at least 66%, "extremely likely" at least 95%.
- **It works for contested topics too.** This matters most where feelings run high and information is fought over, for example the war in Gaza. OSOS would not take a side. It would show transparently what the claims are, what evidence supports or contradicts each one, what the counter-arguments are, how many researchers accept what, and how their positions have changed. Contributors' safety comes first: people can take part under a pseudonym.

Climate change shows what this looks like. The IPCC's statement on human influence on warming grew stronger as evidence accumulated: "extremely likely" the dominant cause in 2013 (AR5), "unequivocal" in 2021 (AR6). A claim page would let you watch that happen, and see that what we know is subject to change.

**Building on what exists, not reinventing it:** living systematic reviews, which are updated as new studies appear; structured research knowledge graphs such as the [Open Research Knowledge Graph](https://orkg.org); machine-readable claims ([nanopublications](https://nanopub.net)); citation analysis that shows whether later papers support or contrast a finding; argument-mapping formats; and established ways of measuring expert agreement, such as structured expert surveys and the Delphi method.

**Status: direction.** Today OSOS already keeps the version history of every page and a public record of questions, ideas and decisions. Claims, counter-claims and consensus measurement are not built yet.

:::{note}
**Verification is not in place yet.** While we are testing, AI drafts much of the text, and nothing here has been checked by a person unless it says so. Before real use, OSOS needs a verification process: human and expert review of AI-made content, checks against sources, and bug reports. It is tracked as an open question on the [ideas and decisions](decisions.md) page.
:::

## The problem

Knowledge-making is mostly closed. Drafts, reviews and decisions happen out of sight, and readers usually see only the finished result. Many papers sit behind paywalls and are written for specialists, so most people cannot read them.

That matters because you are asked to take someone's word for it. Science is provisional and self-correcting, but the finished page rarely shows it. You cannot easily see when a new argument or criticism appeared, when it was accepted, or how many experts agree. Open science, "transparent and accessible knowledge that is shared and developed through collaborative networks" [@vicentesaez2018open], is the answer to this, and the UNESCO Recommendation on Open Science [@unesco2021recommendation] is the shared definition OSOS builds on. See [what open science is](what-is-open-science.md).

## What we want to make possible

### Research anyone can follow and join

**The idea:** the whole process is open, not only the result, and readable at every level and in your own language.

**For a reader:** you open a paper and can also see its drafts, reviews and decisions. You pick an explanation at your level, from child to expert, in text, audio or video. If you spot a problem, you can say so. If you want to help, you can review or become an author, and your contribution is credited.

**Status: exists now, in early form.** The public record of changes, pages that show how they were made, and the first explainers are in place. The shared writing editor and the first real readers are the next steps. See the [roadmap](roadmap.md).

:::{figure} projects/osos/media/grid-en.png
:alt: The grid of levels of knowledge and artifacts that every OSOS project shows.
Every project offers levels of knowledge and formats, so you choose how deep to go.
:::

### Living knowledge

The centrepiece of the vision is described above, under [the state of what we know](#living-knowledge). It brings together the living history of claims, linked knowledge and measured consensus.

### An idea bank and open proposals

**The idea:** anyone can propose a research question, and good ideas get discussed, funded and delivered in public.

**For a reader:** you post an idea. People discuss it openly. If it becomes a proposal, it states its goal, team, budget, dated deliverables and measurable targets. Reviewers approve the plan before money moves, and money is released step by step as the public deliverables appear, including null results. OSOS itself never holds the money: an outside fiscal host does, with a public ledger.

**Status: direction.** Transparent funding is listed on the [roadmap](roadmap.md) as a later phase. The first step, proposing a project, is open now: see [start a project](start-a-project.md).

### Deliberation that finds common ground

**The idea:** work out the best answer together instead of arguing to win.

**For a reader:** you react to short statements with agree, disagree or pass, in the style of Pol.is, a tool that groups people by how they vote. A statement counts as common ground only when every opinion group broadly agrees, so no camp can outvote the others. Ideas rise by support from people who usually disagree, not by raw likes. Participation is a ladder: learn, react, comment, deliberate, co-author, act. The interface shows more only as you climb.

Every decision follows the same public cycle. If no solution wins broad agreement, the reasons are published and the problem goes back to proposals.

:::{figure} projects/osos/media/decision-cycle-en.png
:alt: The decision cycle: frame the problem, map opinion, propose, deliberate, decide, act, review.
The decision cycle: each step leaves a public record.
:::

This matters most where speaking openly is risky. The plan is to allow one person, one voice without revealing who, through vouching or privacy-preserving credentials, and safe ways to contribute for people living under censorship. Outputs of the first pilot are proposals, never decisions for people inside Iran. How to do this safely is still being worked out.

**Status: direction.** Deliberative decisions appear on the [roadmap](roadmap.md) as later work.

### Civic tech: Openroot

**The idea:** a later, separate effort that uses the platform for democracy work.

**For a reader:** the platform stays neutral infrastructure that every camp can use. A separate transparent organisation, Openroot, would be one actor on it, working openly for democracy in Iran: open about what it does and how, private about who does it. A legal review for sanctions comes before any project touches Iran.

**Status: direction.** OSOS starts as a neutral open-science platform. Openroot comes only after the research platform works.

### Reach: education at every level, in many languages

**The idea:** the public face of OSOS is an education platform.

**For a reader:** explainers at several levels (child, teenager, adult, expert), in text, audio and video, in Persian and English first, with Dutch planned. Pages work on a phone and over a slow connection, and you can read without an account. The site explains itself: the first project you meet is OSOS itself.

**Status: exists now in part,** with English and Farsi pages and explainers being added. More levels, formats and languages are being built.

:::{figure} projects/osos/media/card-pillars-en.png
:alt: The four pillars of OSOS: Transparent, Accessible, Shared, Collaborative.
The four pillars OSOS is built on.
:::

## Principles we won't trade away

- **Transparent.** The whole process is visible: every draft, review, decision, translation and AI prompt, with its history.
- **Accessible.** Free to read, easy to understand, at every level and in your language.
- **Shared.** Open licences, open data where safe, and code-to-data where not.
- **Collaborative.** Anyone can review, suggest or become an author, and every contribution is credited.
- **Safe, and pseudonymous where needed.** Open about what is done, private about who does it. Data is minimal, encrypted and hosted in the EU, with independent audits.
- **Independent and sustainable.** Built from open-source tools anyone can self-host, with the code, rules, moderation and money in public. The aim is no single owner: grants first, later paid options such as private workspaces for universities and NGOs, and in the long term a federation.

## How we get there

Each extension starts only after the previous step works and a cheap test shows people need it.

- See what is done and what is next: the [roadmap](roadmap.md).
- Read the research and the first projects: [projects](projects.md).
- Bring your own idea: [start a project](start-a-project.md), or [contribute](contribute.md) by reviewing, translating or testing.

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 21](/provenance/prompts/21-write-the-vision-page.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/vision.md) · [AI provenance](provenance.md)*
