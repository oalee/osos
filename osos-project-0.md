# OSOS: Open Source Open Science platform (project #0)

Dec 9, 2026 · ali · Live doc: https://claude.ai/artifact/4RiU61Q8v9g6aPcu1AqTf7

## Summary

OSOS is a platform where research is written, reviewed, explained and reproduced in the open, assembled from existing open-source tools rather than built from scratch. It has two faces: a **collaborative workspace** for researchers, and a **public education site** where anyone can learn from the same work at the depth they choose.

- **Neutral start.** OSOS begins as a general open-science platform. Civic and democracy work (Openroot) can come later, built on top of it.
- **Project #0 is the platform itself.** Its design, decisions and code live on OSOS and follow the same open process. Project #1 is the thesis paper: an analysis of propaganda on Twitter around the Woman Life Freedom movement.
- **It is treated as science.** Hypothesis: writing, reviewing and recording research in the open improves its quality and makes it more understandable to the public. The platform's own history is the evidence, and a methodology paper reports it.
- **Credit is explicit.** Contributors can become co-authors. Reviewers are acknowledged, and resolving a problem counts for more than finding it.

## OSOS as open science

OSOS puts into practice the [UNESCO Recommendation on Open Science](https://aalto.fi/en/open-science-and-research/unesco-recommendation-on-open-science) (2021), the first internationally agreed definition of open science. It treats open science as making scientific knowledge openly available, accessible and reusable for everyone, and opening the process itself to society.

| UNESCO pillar | What it means | How OSOS does it |
| --- | --- | --- |
| Open scientific knowledge | Open-access publications, open data, open-source code, open educational resources | Papers, explainers, code and data are free to read and reuse under open licences (such as CC BY), each version with a DOI |
| Open science infrastructures | Shared infrastructure, ideally not-for-profit, with permanent and unrestricted access | Built from open-source tools that anyone can self-host; archived on Zenodo; no single owner |
| Open engagement of societal actors | Citizens, practitioners and policymakers take part: citizen science, crowdsourcing, crowdfunding | Public learners ask questions and flag errors; the ladder of participation; crowdfunded proposals; deliberation |
| Open dialogue with other knowledge systems | Including marginalised scholars, local communities and Indigenous knowledge, with fair sharing of benefits | Several languages, Persian first; pseudonymous participation; safe ways for people inside Iran to contribute |

OSOS also opens the **process**, not only the results. UNESCO lists transparency, scrutiny, critique and reproducibility among open science values. On OSOS that means open review, a public process log, and experiments anyone can rerun.

- **FAIR outputs.** Data and results follow the [FAIR principles](https://www.go-fair.org/fair-principles/): findable (DOIs and rich metadata), accessible, interoperable (standard formats such as JATS, LaTeX and notebooks) and reusable (clear licences and provenance). Private data stays private, but its metadata and code-to-data access are open.
- **Accessible to everyone.** No paywall, plain-language explainers at several levels and in several languages, and pages that work on phones and slow connections.
- **Collaborative by design.** Anyone can contribute, from a comment to co-authorship, and every contribution is credited.

## Who it is for

OSOS has four kinds of user. The public are not an afterthought: the education site is the main way most people will meet the work.

| Persona | What they want | Where they work | Account needed |
| --- | --- | --- | --- |
| **Author** (you, at first) | Write the paper, run experiments, decide on suggestions, publish versions | Workspace editor and experiment pages | Yes |
| **Co-author / supervisor** | Write and edit alongside the author, guide the method | Workspace editor | Yes: email or ORCID, never GitHub |
| **Reviewer** (academics in the field) | Comment, report problems, propose fixes, and get credit for them | Workspace editor, comments and suggestions | Yes: email or ORCID |
| **Public learner** (students, journalists, curious readers) | Understand what was found and why it matters, in plain language, then go deeper if they like | Public education site | No: reading is open. Optional account to ask questions or flag errors |

The public use case shapes the design from day one:

- Every project publishes a **plain-language explainer**, reviewed by a human before release.
- Readers choose their depth, from a one-line summary to the raw data and process log.
- Readers can see how the work was made: who reviewed it, which problems were found, and how they were fixed.
- Readers can **ask a question or flag an error** on the explainer. Good questions flow back to the authors as input.

## The layers of an idea

Every project on OSOS, including OSOS itself, is published as the same six layers. The public mostly reads layers 1 and 2; researchers work mainly in layers 3 to 6. Each layer links to the next, so anyone can go as deep as they want.

1. **One-liner:** the claim in a sentence.
2. **Explainer:** plain language with visuals, in English and later Farsi and other languages. This is the education site.
3. **Full paper:** written in the workspace editor and exported to the journal's LaTeX template.
4. **Method and experiments:** interactive results, parameter choices, sensitivity checks, and reproducible runs.
5. **Data and code:** open where possible. Where the data is private, outsiders send code that runs on it (code-to-data).
6. **Process log:** every suggestion, comment, problem, fix and decision, with who made it and when.

## User flows

A reviewer never needs to see Git, and a public reader never needs an account. Each flow ends with something recorded in the public log.

### Author

1. Writes a section in the editor, with citations from Zotero.
2. Links a figure to its experiment page, so readers can open the run behind it.
3. Invites a co-author or reviewers by email.
4. Accepts or rejects suggestions, replying to each so the reason is on record.
5. Publishes a version. It is exported to Git, archived on Zenodo with a DOI, and the public site and explainer are rebuilt.

### Co-author / supervisor

1. Opens the invite link and signs in with email or ORCID.
2. Edits directly, or switches to suggesting mode.
3. Comments on any passage, and resolves threads together with the author.

### Reviewer

1. Opens the invite link and signs in with email or ORCID.
2. Reads the paper, with experiment pages one click away.
3. Leaves comments, and tags each one as a problem, a question or a suggestion.
4. Proposes a fix as a suggested edit. A fix is credited above a report.
5. Sees their contribution listed in the process log and acknowledgements. A substantial contribution leads to an authorship conversation under the authorship rule.

### Public learner

1. Arrives from a share link, search, or a course reading list, with no sign-in.
2. Reads the one-liner and explainer, with visuals and examples.
3. Chooses to go deeper: full paper, interactive experiments, data and code.
4. Opens the process log to see how the work was reviewed and corrected.
5. Optionally signs in to ask a question or flag an error on the explainer. Authors answer in public, and a useful question can become an edit, credited to the reader.
6. Cites or shares a specific version using its DOI.

## Architecture

The editor is where people work; the Git repository is the public record; everything the public sees is built from that record. The only custom code is the glue: export on publish, the site build, and the experiment runs.

```mermaid
flowchart TD
    R["Authors, co-authors, reviewers<br/>account needed, never GitHub"] -->|write, comment, suggest| E["Workspace editor (Fidus Writer)<br/>co-writing, comments, suggestions<br/>sign in with email or ORCID"]
    E -->|export on publish| G["Public record (Git repository)<br/>every version, comment and decision"]
    X["Experiment runs<br/>notebooks rerun automatically (CI)<br/>code-to-data for private datasets"] -->|results| G
    G -->|rebuild site| S["Public education site<br/>built with MyST or Quarto<br/>explainer, paper, experiments, log"]
    G -->|release| Z["Zenodo archive<br/>a DOI for each released version"]
    S -->|read, ask questions| L["Public learners<br/>no account needed to read"]
```

- **Accounts** live in the editor (email, ORCID if supported), so nobody needs GitHub. Reading the public site needs no account.
- **A server is needed** for the self-hosted editor. Site builds and experiment runs can use free CI at first.
- **Backup:** the Git repository, Zenodo, and a local Markdown copy mean no single service holds the only copy.

## Governance and transparency

OSOS is run in the open from day one. Its decisions, rules, money and moderation are public, just like the research on it.

| Question | Now (MVP) | Later |
| --- | --- | --- |
| Who owns a project? | Its authors; the lead author is the maintainer | The same; a project can be handed over or forked |
| Who approves changes to a paper? | Authors accept or reject each suggestion, and the reason is recorded | A second reviewer signs off before a new version is published |
| Who approves an explainer? | The author plus one human reviewer, before release | A pool of subject reviewers |
| Who runs the platform? | The founder decides, under a published sunset clause | The community governs through proposals |
| Who moderates? | The founder, under a public code of conduct | Rotating or elected moderators, with appeals |

### Keeping papers up to date

- Papers are living documents. Each published version is frozen with its own DOI.
- A correction or new result becomes a new version, with a changelog entry saying what changed and why.
- Older versions show a notice that a newer one exists, and errata are flagged in place.
- The journal version is linked as a fixed point, and the living version can keep improving after it.
- Rejected fixes stay visible as open objections, and anyone can fork a paper they disagree with.
- Authors name successors. A paper whose authors go inactive passes to a stewardship group in its field.

### Moderation

- A public code of conduct covers what is allowed and what happens if it is broken. The rules are themselves a document on the platform, changed through the same open process.
- Moderate behaviour, not opinions: insults, threats, doxxing and spam are removed; unpopular positions are not.
- Hide, don't delete: moderated content is collapsed with a reason, so anyone can check whether moderation was fair.
- AI assists, people decide: AI can flag spam, insults and duplicates, but every removal or penalty needs a human.
- Every moderation action is logged in public: what was done, why, and by which role. Personal data is left out.
- Anyone affected can appeal. Appeals go to someone other than the original moderator, later a random panel, and are logged too.
- No real names are required, and private information posted by mistake is removed.

### Transparency of the platform itself

- The platform's code, design documents (this one is project #0) and decision log are public. Each decision links back to where it was made.
- Costs, donations and spending appear in a public ledger from the first euro.
- Platform metrics, including the ones in this document, are published.
- AI use is disclosed: every AI-assisted artifact says so, and the AI conversations that shaped a design are part of the record, after a privacy pass. Transparency covers the ideas, not the person.

## Tool choices

Fidus Writer is the leading candidate for the editor, and MyST or Quarto for the public site; both are still to be tested hands-on. The findings below come from desk research in December 2026.

| Tool | Role | What fits | Concerns | Verdict |
| --- | --- | --- | --- | --- |
| [Fidus Writer](https://www.fiduswriter.org/) | Workspace editor | Open source and self-hosted. Real-time co-writing, threaded comments, suggested edits, Zotero/BibTeX citations. Exports LaTeX, JATS, PDF, DOCX. [Version 4.1](https://www.fiduswriter.org/2026/06/11/fidus-writer-4-1-everything-that-was-still-missing/) (June 2026) pushes documents to [GitHub, GitLab, Forgejo or Gitea](https://www.fiduswriter.org/2026/06/16/from-books-to-any-document-git-repository-export-in-fidus-writer-4-1/) | LaTeX export quality untested. ORCID login unconfirmed. Self-hosting needs maintenance | Lead candidate |
| [MyST (mystmd)](https://mystmd.org/guide) | Public site, experiment pages | Backed by Project Jupyter. Turns Markdown and notebooks into websites, LaTeX and PDF, with [templates for over 400 journals](https://pypi.org/project/mystmd/) | No collaborative editor | Candidate for the public face |
| Quarto | Public site, experiment pages | Mature, widely used; interactive figures and journal formats | Overlaps with MyST; pick one | Alternative to MyST |
| [Overleaf](https://docs.overleaf.com/getting-started/free-and-premium-plans/premium-features) | LaTeX-only co-authors | Familiar to academics | Track changes is paid on overleaf.com; the self-hosted Community Edition appears to lack comments | Optional, not the core |
| [PubPub](https://www.knowledgefutures.org/updates/2025-06-update/) | Was a whole-platform option | Built for open science communities | Legacy becomes read-only after 31 Dec 2026; hosted Platform paused ([FAQ](https://help.knowledgefutures.org/migration-faq)) | Ruled out |
| [Oleafly](https://github.com/Oleafly/Oleafly) | Editor alternative | Open source, live collaboration and comments, LaTeX, Quarto, Markdown | New; maturity unknown | Watch |
| Zenodo | Archive | Free DOIs for each version, linked to Git releases | None significant | Adopt |

## MVP and test plan

The MVP is done when the supervisor has reviewed a draft of the thesis paper inside the editor, and a public explainer of it is live. Almost everything is configuration of existing tools; the only custom work is the glue between them.

### Step 1: hands-on test of Fidus Writer (local, Docker)

- [ ] Write one section of the paper, with citations and an equation.
- [ ] A second account comments and suggests edits; the author accepts and rejects them.
- [ ] Export to LaTeX with a journal template and compile it.
- [ ] Export the document to a Git repository.
- [ ] Check whether ORCID login can be enabled.

If Fidus Writer fails a test that matters, try Oleafly next, then a custom editor built on Tiptap and Yjs.

### Step 2: the MVP

- [ ] Self-host the editor with email login, plus ORCID if Step 1 confirms it works.
- [ ] Put project #0 (this design) and project #1 (the Woman Life Freedom propaganda paper) in it.
- [ ] Public repo for each project, filled from the editor's Git export.
- [ ] Public site built with MyST or Quarto: one-liner, explainer, paper, experiment pages, process log.
- [ ] Zenodo linked to the repo, so each release gets a DOI.
- [ ] A "How to contribute" page with the authorship and credit rule.
- [ ] Invite the supervisor, then two or three academics in the field.

**Gate:** the supervisor completes one review round in the editor, and at least one reader outside academia says the explainer makes sense.

## What to measure

These metrics test project #0's hypothesis, so they are logged from the first review round. They become the evidence for the methodology paper.

| Area | Metric |
| --- | --- |
| Review | Suggestions made, accepted and rejected; time from suggestion to decision |
| Contribution | Problems reported versus problems resolved, per contributor |
| Quality | Errors found before versus after publication |
| Reproducibility | Share of figures linked to a run that can be repeated |
| Public learning | Visitors by layer reached (one-liner to data), questions asked, questions that led to an edit |
| Reviewer experience | Short survey after each review round: was it easier or harder than email, Word or Overleaf? |

## Vision and extensions

In the long run, OSOS becomes a public commons for thinking, deciding and acting together, owned by no single company or state. Everything below is direction, not an MVP promise. Each extension starts only after the previous gate is met and a cheap test shows people need it.

### Linked knowledge

- **A graph, not a library.** Items have types: problem, idea, claim, evidence, paper, plan, action. Links have types: *addresses*, *supports*, *contradicts*, *relies on*, *forks from*, *implements*. Items are linked rather than forced into one pipeline: an idea can stand alone and later be tagged as addressing a problem.
- **Evidence bank.** Every claim shows how strong its support is now, rated with an existing standard such as GRADE. A claim with no evidence is visibly marked as unsupported. When new evidence arrives, everything that relies on that claim is flagged for review.
- **Living consensus pages.** Community-kept "state of knowledge" pages, modelled on Cochrane living reviews, that cite original papers and change as evidence changes. Minority views stay visible.
- **Facts and values stay apart.** Evidence can say what a policy will likely cause; it cannot say what people should want. Value questions go to deliberation.
- **Public Q&A** on every paper and project. Repeated questions show where an explainer is weak, and a strong unanswered question can become a new problem.

### The history of what we know

OSOS shows science as it really works: provisional and self-correcting. Every claim has a visible history, so anyone can see when a new argument or criticism appeared, when it was answered or accepted, and how certain we are today.

- **Claim timeline.** Each claim lists its events in order: first proposed, evidence added, criticism raised, criticism answered or accepted, certainty changed. Each event links to its source and to the people who made it.
- **A certainty rating, modelled on the IPCC.** The IPCC rates findings on two separate scales, [evidence and agreement](https://www.ipcc.ch/site/assets/uploads/2017/08/AR5_Uncertainty_Guidance_Note.pdf). Evidence is limited, medium or robust; agreement is low, medium or high. Together they give a confidence level from very low to very high. Where the evidence allows numbers, a likelihood is added: *likely* means at least 66%, *very likely* at least 90%, *extremely likely* at least 95%, *virtually certain* at least 99%.
- **Every rating is traceable.** It shows who assessed it, when, and why: the IPCC calls this a traceable account. A rating can be challenged like any other claim.
- **Three measures, never mixed.**
    - *Certainty:* how strong the evidence is, assessed by reviewers.
    - *Expert agreement:* how many researchers in the field agree, from surveys or signed positions.
    - *Public opinion:* how many people agree, from Pol.is rounds.

    Popularity never changes a certainty rating. A gap between experts and the public is itself useful: it shows where explainers are needed.
- **Open questions stay open.** Contested claims show both sides and what evidence would settle them.
- **A view per field:** what is known, what is contested and what is still open, and how that has changed over time.

Climate change shows what such a timeline looks like. The IPCC's statement on human-caused warming grew stronger as evidence accumulated ([Carbon Brief](https://www.carbonbrief.org/ipcc-how-the-ar6-wg1-summary-for-policymakers-compares-to-its-predecessor), [Axios](https://www.axios.com/2021/08/10/ipcc-climate-report-global-warming-climate-change)):

| Year | IPCC report | Human influence on warming |
| --- | --- | --- |
| 2021 | AR6 | "Unequivocal" |
| 2013 | AR5 | Extremely likely the dominant cause (at least 95%) |
| 2007 | AR4 | Very likely the main cause (at least 90%) |

### Deliberative democracy

The aim is deliberation, not debate: working out the best answer together rather than winning. People climb a **ladder of participation**, and the interface shows more only as they climb:

1. **Learn:** read, listen to or watch an explainer at your level.
2. **React:** agree, disagree or pass on short statements, Pol.is-style. One tap each.
3. **Comment:** write your own statement, question or objection.
4. **Deliberate:** join live discussions, in text or small video groups, linked to the item being discussed.
5. **Co-author:** suggest edits, fork an idea, review others' changes.
6. **Act:** take on a task in a plan, or fund it, and report the outcome back.

Three tools each do a different job:

| Tool | Job | How it works |
| --- | --- | --- |
| Inline comments and suggested edits | Improve the wording | Comments on a passage; edits reviewed by authors |
| Pol.is opinion mapping | Show who agrees | Short statements, agree, disagree or pass, no replies. Voters are clustered into opinion groups. A statement counts as common ground only when **every** group broadly agrees, so no camp can outvote the others and a brigade cannot fake consensus |
| Argument maps | Show why | Each point attaches as a reason for or against a specific claim, as on Kialo. People write freely and AI suggests where the point fits; the writer confirms or moves it |

Ideas rise by **bridging** (support from people who usually disagree), not by raw likes.

Every decision follows the same cycle, adapted from vTaiwan, and each step leaves a public record.

```mermaid
flowchart LR
    F["1 Frame problem<br/>neutral wording"] --> M["2 Map opinion<br/>Pol.is, common ground"] --> P["3 Propose<br/>forkable ideas, evidence"] --> D["4 Deliberate<br/>argument maps, bridging"] --> C["5 Decide<br/>adopt what all groups support"]
    C --> A["6 Act<br/>funded proposal, money by milestone"] --> R["7 Review<br/>publish results, failures included"]
    C -.->|no broad agreement| P
    R -->|lessons feed the next round| F
```

Where no solution wins broad agreement across groups, the reasons are published and the problem goes back to proposals.

### Funding and delivering ideas

Democracy here means taking responsibility: people with skills volunteer to carry out a solution, and people without the time or skills fund it.

- **Proposals** link to an idea and state the goal, team, budget lines, dated deliverables and measurable KPIs.
- **Judge the plan, not the result.** Following the registered-report approach, reviewers approve the plan before money moves. A deliverable is "carried out the agreed plan and published everything", null results included. This makes uncertain R&D verifiable.
- **Money in tranches.** Funds are released milestone by milestone. Funders vote on whether visible deliverables showed up. Two or three paid, randomly drawn reviewers, who declare conflicts of interest, check the method. Each signed review gets a DOI.
- **OSOS never holds money.** A fiscal host such as Open Collective Europe holds funds and keeps the public ledger; OSOS's milestone check is what approves each payout. This avoids becoming a regulated payment service.
- **Quadratic funding**, so how many people back a project counts more than how much each gives. It needs proof that each backer is a unique person.
- **Code-to-data runs** as small proposals: anyone can fund a script run on a private dataset, and only checked, aggregated results come back.
- **Organisation profiles**, so verified labs and NGOs can run transparent projects.

### Trust and safety at scale

- **One person, one voice, without revealing who.** Vouching by trusted members or zero-knowledge credentials. Stronger proof for higher-stakes actions such as funding and final votes.
- **Random panels** (sortition) of trusted members handle appeals, audits and conflicts, so no faction can capture oversight.
- **Reputation** comes from long-term constructive contribution.
- **Security:** encrypted data hosted in the EU, minimal data kept, regular independent audits, open-source code.

### Civic tech: Openroot (Hamrisheh)

- The platform stays neutral infrastructure that every camp can use. A separate **transparent organisation** is one actor on it, openly working for democracy in Iran.
- That organisation is open about what it does and how, and private about who does it. Records too dangerous to publish now are sealed. The key is split among trustees in different countries, and the release condition is agreed in advance (delayed transparency).
- Roles, not rulers: clear roles with term limits and rotation, and no single leader.
- **First pilot:** Iranians in the EU run the decision cycle on one concrete, less divisive question, to reduce polarisation by building on shared ground. Outputs are proposals, never decisions for Iranians inside Iran.
- Legal review for sanctions comes before any project touches Iran.

### Reach

- Explainers in several levels (child, teenager, adult, expert), formats (text, audio, video) and languages (Persian, English and Dutch first).
- Mobile first: read without an account, language follows the device, light pages that load over VPNs, and share cards for Telegram and Instagram.
- The site explains itself: the first thing a visitor meets is project #0, the platform's own design, through the same explainers.

### Where it could go

The same graph can carry almost any shared project:

- writing a constitution in the open, one article at a time
- government planning, such as Dutch housing
- living maps of what each scientific field knows and disputes
- bold hypotheses with a home, open to experts and amateurs
- education, with explainers at every level and curricula that teachers fork
- cities, cooperatives and unions deciding together
- global problems such as climate, pandemics and migration

### Sustainability

- Grants first: NLnet now. Later, SIDN fonds, EU CERV, and Horizon Europe with a university consortium.
- Later revenue: a small fee on funded projects, paid private workspaces for universities and NGOs, and AI explainers at cost.
- Legal form is decided as an open proposal on the platform: a Dutch stichting, vereniging or coöperatie. In the long term, federation, so no single owner controls it.

## Open questions

- [ ] **Citations:** can a reader cite a single section or experiment, not just a version? Should a substantial review get its own DOI, as open peer review journals do?
- [ ] **Authorship rule:** what contribution turns a reviewer into a co-author? Base it on CRediT roles and publish it before inviting anyone.
- [ ] **Journal policy:** do the target journals accept a public draft (preprint) and an open review history? Check before the draft goes public; until then, keep the workspace private and the public site limited to project #0.
- [ ] **ORCID login:** does Fidus Writer's login system support it as configured?
- [ ] **Identity:** the pseudonym plan in the Openroot roadmap still applies. How does a pseudonymous author fit with ORCID and journal authorship?
- [ ] **Hosting:** where does the server run, who pays, and what is the backup plan?
- [ ] **Certainty ratings:** who assigns them, how are raters chosen, and how is the rating protected from gaming and from pressure by any camp?
- [ ] **Name:** keep OSOS as the working name, or choose a public name now?

## Sources

- UNESCO Recommendation on Open Science (2021): [Aalto University summary](https://aalto.fi/en/open-science-and-research/unesco-recommendation-on-open-science); [ITC open science page](https://itc.nl/research/way-of-working/open-science/open-science); [UNESCO page](https://en.unesco.org/science-sustainable-future/open-science/recommendation)
- [FAIR principles (GO FAIR)](https://www.go-fair.org/fair-principles/); [FAIR data (Wikipedia)](https://en.wikipedia.org/wiki/FAIR_data)
- [Fidus Writer](https://www.fiduswriter.org/); [4.1 release notes](https://www.fiduswriter.org/2026/06/11/fidus-writer-4-1-everything-that-was-still-missing/); [Git repository export](https://www.fiduswriter.org/2026/06/16/from-books-to-any-document-git-repository-export-in-fidus-writer-4-1/)
- [MyST guide](https://mystmd.org/guide); [mystmd on PyPI](https://pypi.org/project/mystmd/)
- [Overleaf premium features](https://docs.overleaf.com/getting-started/free-and-premium-plans/premium-features)
- [Knowledge Futures June 2025 update](https://www.knowledgefutures.org/updates/2025-06-update/); [PubPub migration FAQ](https://help.knowledgefutures.org/migration-faq)
- [Oleafly](https://github.com/Oleafly/Oleafly)
- Earlier design docs: [Openroot: vision and roadmap](https://claude.ai/artifact/RWBTGvNGTvkSZzfkQabE7F); [Openroot: System Design and Roadmap](https://claude.ai/artifact/QWHGdXuy1kLvV6dqqGKhmi); [Openroot: user flows by persona](https://claude.ai/artifact/PhCppd97NDQbttUprRK31H); [Open Idea Bank: Platform Design v0.1](https://claude.ai/artifact/XtEMimiFmGZyrcrzrfwQXs); [Open Idea Bank: design decisions](https://claude.ai/artifact/4zNAppHgu64ESqFXt3Dhvp); [Transparent Organisation: System Design](https://claude.ai/artifact/XxL84U1cwiULRqF1PsKz2z)
- IPCC: [AR5 guidance note on uncertainties](https://www.ipcc.ch/site/assets/uploads/2017/08/AR5_Uncertainty_Guidance_Note.pdf); [Carbon Brief: AR6 vs AR5](https://www.carbonbrief.org/ipcc-how-the-ar6-wg1-summary-for-policymakers-compares-to-its-predecessor); [Axios: from "probable" to "unequivocal"](https://www.axios.com/2021/08/10/ipcc-climate-report-global-warming-climate-change)
