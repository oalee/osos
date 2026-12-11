---
title: "OSOS ideas: a shared idea bank with profiles: proposal"
proposer: "the author"
answers:
  - ref: requirement/public-open-science
    label: "Open science: citizens take part"
  - ref: requirement/pragmatic-open-science
    label: "Open science: research is done together"
  - ref: requirement/democratic-open-science
    label: "Open science: everyone can access and understand research"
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
    amount: 140
    currency: EUR
    state: committed
    at: "2026-12-11"
    note: "Per month: the existing AI subscription, already counted once for the platform. No extra money for this project."
consultation:
  open: true
  blocking: false
  where: "the Say box on the project page"
---

# Proposal: a shared idea bank with profiles

**AI draft (claude-fable-5-2), written on 2026-12-11 from the author's instructions of that day. Not reviewed by a person.** The full plan, with the comparison of forums and the build order, is `docs/PLAN-2026-12-11-PROFILES-IDEAS.md` in the repository.

## The problem and the requirements it answers

- **Open science asks that citizens take part** (requirement: citizens take part). Today nobody but the author can add an idea, a criticism or a proposal: the message box is closed on the live site and there are no accounts (open question: how can anyone be heard while sign-up is closed?).
- **Open science asks that research is done together** (requirement: research is done together). Each tool knows a person differently: the Git host by an account, the editor by an invite link, the reply box by another link. Nothing shows one person's work in one place.
- **Open science asks that everyone can understand** (requirement: everyone can access and understand research). The author's ideas sit in a decisions log of more than 1,500 lines and in a map of 318 items. The author: the pages are "not good to see my ideas".

## Motivation

In the author's words, 2026-12-11 (close to verbatim): "I and everyone need a profile, shared across the platforms we have, connected to the same content (Git, the editor, the docs, the idea bank), so people can see my ideas about different things and go in depth, and other ideas connected to science, civic tech, digital democracy." An invited expert "can add her ideas to the platform, projects, proposals, and we can discuss somewhere". "The platform of ideas is a project too." And: "all are users who see different UIs, dimensions of the platform"; "my mom needs Farsi".

## Method

1. **Reuse, do not install.** The Git host that already runs gives accounts, two-factor login and a thread per topic. The Explorer app gives the interactive view. The profile data, the random names, the invite links and the reply queue exist. No forum and no new service is added now.
2. **Everyone is a user of one platform, seen from a different side.** Three personas first, each with a first screen and a success measure, described as data: a layman (the author's mother, in Farsi), a contributor (a digital-democracy expert) and an academic (the supervisor). A social scientist later.
3. **One step, then a person.** A step for a persona starts only after a real person has used the step before it. A rehearsal by an agent that has not read the plan comes before each real person.
4. **The public record stays moderated.** A new idea, a proposal or a public reply appears only after the author approves it. People are shown under a random name; no real name, e-mail or phone is stored.
5. **Safety before accounts.** No account is made for another person before the Git host is on a supported release, backed up off the machine and covered by a one-page threat model the author has signed.

## What will be made

The seven deliverables in the table on the [project page](osos-ideas.md): personas and ideas as data; the ideas view with profiles; the layman screen in Farsi, tested with one layman; the OSOS project page that opens with vision, why, motivation, method and ideas; an invited person adds an idea, a criticism or a proposal; one account across the tools; discussion threads under an idea.

## How it is judged

By the acceptance criteria in the deliverables table, each tested and approved by a person. Three of them end with a real person other than the author: the layman says what OSOS is for; the expert adds something the author calls useful within 15 minutes; a member and the author hold a short discussion under an idea. If the first or the second fails twice, building stops and the plan is rethought.

## Cost

No extra money. AI runs inside the 140 EUR a month subscription, already counted once for the platform. The cost is the author's time; no estimate of hours is given yet, and the real hours go to the ledger.

## Limits

Three people show gross failures; they measure nothing. Every role except the three readers is the author. A thread in the Git host's issues is flat and has no categories: enough for a handful of people, not for many. The server is at a home address, which limits who can safely be given an account.
