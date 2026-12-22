---
title: "Human knowledge tree: proposal"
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
    covers: "Phase 1 only: the one subproject 'Knowledge tree: education science and open science'"
    note: "Own unpaid time; hours are estimated from Git history by tools/finances.py, not typed here"
  - funder: "the author"
    what: money
    amount: null
    currency: EUR
    state: committed
    at: "2026-12-11"
    covers: "Phase 1 only"
    note: "The existing AI subscription and server, already counted once for the platform; no extra amount stated yet"
  - funder: null
    what: money
    amount: null
    currency: EUR
    state: sought
    at: "2026-12-11"
    covers: "Phases 2 to 4; ranges in section 8"
    note: "No funder yet. These phases do not start until their cost is covered."
parts:
  - phase: 1
    project: knowledge-tree-education-open-science
    title: "A branch towards education science and open science: a few sample topics"
    funding_state: committed
    funder: "the author"
  - phase: 2
    project: null
    title: "Two fields"
    funding_state: sought
  - phase: 3
    project: null
    title: "History and a third field"
    funding_state: sought
  - phase: 4
    project: null
    title: "Breadth"
    funding_state: sought
consultation:
  open: true
  blocking: false
  where: "the Say box on the project page"
---

# Human knowledge tree: a scientific proposal

**AI draft (claude-fable-5-2), written on 2026-12-11 from the author's instruction of that day. Not reviewed by a person. Every reference was checked today against Crossref, DataCite or OpenAlex, or comes from the repository's own checked bibliographies; section 11 says which, and marks what could not be checked.**

**Status: partly funded, 1 of 4 parts; the rest paused.** The author's clarification of 2026-12-11: the tree starts only as a branch towards education science (what the Open Science videos need) and open science, with a few sample topics. The author funds that one subproject, Phase 1 ([its own project](../knowledge-tree-education-open-science/knowledge-tree-education-open-science.md)), with his time and money. Each part is funded separately, with its own funder, amount and state. Phases 2 to 4 start only when someone pays their cost. This document says what would be built, why, how it would be tested and what it costs. It does not build it.

## Abstract

A person who wants to understand a scientific idea needs four things that today sit in different places or nowhere: an explanation at her level, the sources behind each statement, what she must know first, and how the idea came to be accepted, including what was tried and rejected. We propose a tree of topics in which each topic has two versions (plain and expert), each claim is tied to a source that a person or a recorded check has compared with the claim, and topics are joined by prerequisite links and historical links that carry a status: proposed, accepted or rejected. AI writes drafts; no draft is shown as knowledge until it has been checked against its sources, because in our own check today an AI's recalled summaries of 24 sources were confirmed for only 10. The tree is judged by whether real learners understand, not by its size. Phase 1 makes three to five sample topics. Whether more is worth building is an open question that Phase 1 and Phase 2 are designed to answer.

## 1. Problem and motivation

1. **Access is not understanding.** Open science asks that everyone can reach knowledge; the "democratic school" in Fecher and Friesike's (2014) five schools says so directly, and the UNESCO Recommendation (2021) makes it policy. A paper that is free to download is still unreadable to most people.
2. **The best open encyclopedia is hard to read.** Lucassen, Dijkstra and Schraagen (2012) ran a reading-ease test over all English Wikipedia articles: 75 percent scored below the desired level, and Simple English Wikipedia, though better, was still too hard for its intended readers.
3. **Explanations rarely say what you need first.** Help that works for beginners can stop working, or harm, for experienced learners (the expertise reversal effect; Kalyuga et al., 2003), and new information must pass through a working memory limited in capacity and duration (Sweller, van Merriënboer and Paas, 2019). One text for everyone fits no one; a learner without the prerequisites is overloaded.
4. **Knowledge is shown as finished.** Encyclopedias and textbooks mostly present the accepted result. How it was reached, and which ideas lost, is in separate history articles or not there. A learner who never sees a rejected idea cannot see how science corrects itself.
5. **AI can write explanations fast, and gets sources wrong.** On 2026-12-11 we checked a plan whose 24 source rows had been summarised by an AI from recall. Compared with the abstracts: 10 confirmed, 12 needed correction, 2 could not be checked (`dev/handoff/evidence-check-2026-12-11.md`). An AI-written knowledge base without a check against sources would spread such errors with confidence.

**Why here.** Open Science already keeps topics, sources, claims and typed links in one graph (`site/map/graph.yml`), a wiki seed of about 100 topics, and a rule that a topic page has a plain and an expert version (DESIGN section 8, "the science base"). The tree is that rule carried out properly, not a new system.

**Why paused.** The author decided on 2026-12-11 (D-025) that the full vision, all human knowledge at every level in every language, is not feasible with current means. Our own critique of the same day says Open Science is already "four products with one name" and produces fast without any signal from a real reader. This proposal accepts both. It is therefore limited to: one small funded part with a few sample topics, a test with real readers inside that part, and a costed plan for the rest that waits for a funder and for evidence.

## 2. State of the art and related work

Marks: **[A]** bibliographic record and abstract read today; **[R]** record confirmed today, abstract not available, so our description of the content is not checked; **[repo]** from the repository's bibliographies, checked on 2026-12-11 in the evidence check or earlier; **[not checked]** stated from general knowledge, no source read today.

| Resource | What it is | What it does not do (for our purpose) |
|---|---|---|
| **Wikipedia** | A free encyclopedia; text under CC BY-SA 4.0 (see the [Wikipedia import proposal](../../proposals/wiki-import/wiki-import.md), claims C1, C2). | One text per topic and language; overall readability is poor (Lucassen et al., 2012 [A]). Sources are cited per article, with no recorded check of each claim against its source. History is prose in separate articles. |
| **Wikidata** | A collaboratively edited knowledge base that gives structured data to Wikipedia and to anyone else (Vrandečić and Krötzsch, 2014 [A]). Its structured data is in the public domain under CC0 (Wikidata:Licensing, read today). | Data, not explanations. It is not built to teach or to order topics for a learner. |
| **Scholia** | A web service that builds scholarly profiles on the fly from Wikidata through its query service: researchers, organisations, journals, single works and topics, with publication lists, co-author and topic networks and citation graphs (Nielsen, Mietchen and Willighagen, 2017 [A]). | A view of bibliographic data. It shows who wrote what about a topic, not what the topic means. |
| **Open Research Knowledge Graph (ORKG)** | Infrastructure that records scholarly knowledge in machine-actionable form instead of only as documents, by combining crowdsourcing and automated methods; the paper reports a first user evaluation (Jaradeh et al., 2019 [A]). | Made for researchers comparing papers. No plain versions; no learner prerequisites. |
| **Semantic Scholar** | A website and open data platform with an academic graph of more than 200 million papers, built from public and proprietary sources with automatic extraction, summaries and embeddings (Kinney et al., 2023 [A]; Ammar et al., 2018 [R]). | A literature graph: papers and citations. Its API licence asks for attribution (licence page seen today; full terms not read). |
| **OpenAlex** | A fully open scientific knowledge graph launched to replace Microsoft Academic Graph: about 209 million works, with 65 thousand Wikidata concepts attached to works by an automatic classifier (Priem, Piwowar and Orr, 2022 [A]). | Metadata about works. Concepts are labels, not explanations. Licence said to be CC0 [not checked]. |
| **Khan Academy knowledge map** | A map that showed Khan Academy's exercises with their prerequisites [not checked: no source read today; whether it still exists is not known to us]. | Covers school subjects taught by one organisation; no sources per claim, no history. |
| **Knowledge space theory** | A formal theory of which sets of items a learner can master given prerequisite relations (Doignon and Falmagne, 1985 [R]). | A theory for assessment, not a public body of explanations. |
| **Prerequisites found by machine** | Prerequisite relations between concepts can be estimated from Wikipedia links (Liang et al., 2015 [A]) and from course material in MOOCs (Pan et al., 2017 [A]). | The output is a candidate list with errors. Someone must accept or reject each link, which is what our link status records. |
| **Concept maps** | Node-and-link diagrams used for learning. A meta-analysis of 55 studies (5,818 participants) found their use associated with better retention, with effects from small to large depending on how they were used and what they were compared with, and much variation between studies (Nesbit and Adesope, 2006 [A]; a later meta-analysis: Schroeder et al., 2018 [R]). | Evidence for maps as a learning aid in classrooms, not for a public tree of this size. |
| **History and study of science** | Kuhn's account of how accepted theories are replaced (Kuhn, 1962/1996 [R]); Merton's norms of science (1942 [repo]); the "science of science", which studies science with large-scale data on its output (Fortunato et al., 2018 [A]); the IsisCB bibliography of the history of science [not checked]. | Scholarship about history, not linked topic by topic to explanations a beginner can read. |

**The gap.** In the resources above we did not find one that joins all five of: explanations at two levels, a recorded check of each claim against its source, prerequisite links with a decision status, historical links that include rejected ideas, and a test with learners. This is a statement about what we read today, not the result of a systematic search; a systematic search is the first task of Phase 2, and it may show that the gap is smaller than we think.

## 3. Research questions

- **RQ1 (verification).** How often is a claim in an AI draft wrong when compared with its cited source, by kind of error (wrong finding, wrong size, wrong population, source says something else, source does not exist)? Does a claim-by-claim check bring the error rate found by an independent person below 1 in 20 claims?
- **RQ2 (two versions).** Do readers without a university background understand the plain version of a topic? Do experts judge the expert version accurate and complete enough to rely on?
- **RQ3 (prerequisites).** Does a learner who follows the prerequisite links first understand the target topic better than one who reads the target topic alone, at the same total reading time?
- **RQ4 (history).** Can two people, working apart, agree on the historical links and their status (proposed, accepted, rejected, superseded)? Do readers who see a topic's history better understand that knowledge changes?
- **RQ5 (cost).** What does one verified topic cost in person-hours and money, and how does that change with the field?

Hypotheses are written down and dated before each test (pre-registration in the project's Git history). RQ3 and RQ4 can fail; a failed one is published as such.

## 4. Method

### 4.1 Data model

No new system: records live in the existing graph and wiki (DESIGN section 8; D-025).

| Thing | Fields (main ones) |
|---|---|
| **Topic** | id, title, field, broader topic (at most two), plain version, expert version, review state of each version (AI draft, checked against sources, reviewed by a named kind of person), date |
| **Claim** | one sentence in our own words; the topic it belongs to; the source or sources; check verdict: confirmed, adjusted (with the corrected wording), cannot be checked; what was read (abstract, full text, secondary description); who checked (person or AI, named as such) and when; limits the source states (sample, setting, design) |
| **Source** | BibTeX entry with DOI or stable address; how its existence was confirmed (Crossref, DataCite, publisher); licence and whether the full text is open |
| **Prerequisite link** | "to understand A you need B"; who proposed it (person, AI, or a method such as link analysis); status: proposed, accepted, rejected; reason and who decided |
| **Historical link** | between ideas: came before, developed into, replaced by, refuted by; each idea carries its own status in science (proposed, accepted, rejected, superseded, disputed) with a date range and a source for that status |

A rejected prerequisite link and a rejected scientific idea are kept, with the reason. Deleting them would hide how the tree and the science were decided.

### 4.2 Two versions per topic

- **Plain:** default; everyday words, one concrete example, no citation marks in the text, a list of "you may want to read first" taken from accepted prerequisite links.
- **Expert:** each claim cited; effect sizes where the source gives them; limits and disputes; the historical links.
- One page, switched by the existing reader setting. Both versions are written from the same checked claims, so the plain version cannot say more than the sources support.

### 4.3 Writing and verification

1. **Sources first.** For each topic a person or an AI proposes sources. Each source's existence is confirmed by a registry lookup (Crossref, DataCite). A source that cannot be found is dropped, never cited.
2. **Claims from sources.** Claims are written with the abstract or open full text in front of the writer, not from recall.
3. **Check.** Each claim is compared with the source text by a checker that is not the writer (another model run or a person), which records a verdict in the form of the evidence check of 2026-12-11. Secondary descriptions are marked as such.
4. **Person audit.** A person with knowledge of the field audits a sample (in Phase 1 and Phase 2: every claim). The audit result is the measure for RQ1.
5. **Labels.** Every page shows what was checked, how, and by whom. "AI draft, checked against abstracts by AI, not read by a person" is a legal state for a page; it is shown, not hidden.

### 4.4 Links

Prerequisite links are proposed by the writer and, from Phase 2, also by link-based methods (Liang et al., 2015). A person accepts or rejects each. Historical links are entered only with a source for the status of the idea.

## 5. Evaluation

- **Participants.** Real learners who are not the author. Phase 1: two readers (enough to find gross failures, not to measure anything). Phase 2: 20 to 30 adults, at least half without a university degree, and where possible readers of Farsi, because most learning research uses samples from Western, educated, rich societies whose results may not carry over (Henrich, Heine and Norenzayan, 2010).
- **Understanding (RQ2).** After reading the plain version on their own phone, unhelped: (a) the reader says in her own words what the topic is; two raters score it against a rubric written beforehand, and their agreement is reported with a chance-corrected coefficient (Artstein and Poesio, 2008 [repo]); (b) four questions written before the test, each tied to one claim. Comparison: the lead section of the Wikipedia article on the same topic, readers assigned at random.
- **After a week.** The same questions again. An immediate test and a delayed test can give opposite results (Roediger and Karpicke, 2006), so both are reported.
- **Accuracy (RQ1, RQ2).** Errors per 100 claims found by an independent expert, by kind.
- **Prerequisites (RQ3).** Readers assigned at random to "target topic only" or "prerequisites, then target", equal reading time; same questions.
- **History (RQ4).** Agreement between two coders on link type and status; one open question to readers ("was this always believed?").
- **Cost (RQ5).** Hours per topic by step, from the project's ledger and Git history.
- **What counts as failure.** Phase 1: either reader cannot say what a topic is about, or the person audit finds an error in more than 1 of 20 claims. Then the method is changed before any further topic is written.
- **Limits of the evaluation.** Small samples; short texts; volunteers; one language at first. Phase 2 is a pilot that estimates effect sizes for a later, properly powered study; it cannot prove that the tree teaches better than alternatives.

## 6. Risks and limits

| Risk | What we do about it |
|---|---|
| **Scale.** English Wikipedia alone has over a million science-related articles (wiki-import proposal, C4). Full checking of everything is beyond any budget here. | The tree grows topic by topic, by field, only where funded. "All human knowledge" is a direction, not a deliverable, and is not costed. |
| **Licences.** Open Science text is CC BY 4.0. Wikipedia text is CC BY-SA 4.0: anything adapted from it must be shared under the same licence. Mixing the two on one page would force the page to CC BY-SA. | Topic pages are written in our own words from primary sources and are CC BY 4.0. Wikipedia text is never copied into them; it is linked. Wikidata statements (CC0) may be reused. Abstracts are copyrighted by publishers: we summarise, we do not copy. Each other source's licence is read before any import. A person checks this rule before Phase 2 (same open item as D2 of the wiki-import proposal). |
| **Bias.** Sources in English, Western history of science, learning research on Western students. AI models add their own. | Stated on each page under "limits". Phase 3 includes a history-of-science reviewer; Phase 2 recruits readers beyond students. This reduces bias; it does not remove it. |
| **Verification depth.** Abstracts leave out limits; full texts are often closed. Today 3 of 24 checks rested on secondary descriptions. | The verdict records what was read. Claims about effect sizes need the full text or are marked. |
| **Maintenance.** Science changes; pages rot. | Each claim has a check date. A yearly re-check of a share of topics is costed (section 8). Unfunded maintenance means pages are marked "last checked on". |
| **One person.** The author is proposer, funder, and at present the only human checker. He is not an expert in every field, and he cannot audit his own blind spots. | Phase 1 needs two outside readers. Phases 2 to 4 budget for independent checkers; without them those phases do not start. |
| **Speed without signal** (our critique of 2026-12-11). AI can produce a hundred pages in a day that nobody reads. | A hard order: no new topics after the three to five samples until two real readers have used them (D4 of the part). No new website surface. |
| **Authority.** A "tree of knowledge" can look more certain than it is, and statuses such as "rejected" can be wrong or contested. | Statuses carry sources and dates; "disputed" is a status; the Say box is open on every page. |

## 7. Ethics

- **Readers in tests** take part voluntarily, after a plain explanation of what is recorded. No names, no recordings without consent; results are published per task, not per person. Payment for Phase 2 readers is budgeted so that taking part does not depend on being able to give time for free. If the work is run with a university, its ethics review applies first.
- **AI authorship** is labelled on every page, with model and date, as everywhere on this site.
- **Credit.** Every claim names its source. Authors are credited; nothing is presented as ours that is not.
- **Rejected and disputed ideas** are described fairly, with the evidence that led to rejection. Living people are not labelled; ideas are.
- **Health, law and safety topics** are not in Phases 1 and 2. Wrong plain-language claims there can hurt people, and they need professional review that is not budgeted.
- **Open by default.** Text CC BY 4.0, data and code open, costs published in the ledger.

## 8. Phases, costs and what one funded phase delivers

**In short:** today the only money spent is the flat AI subscription, 140 EUR a month, shared by the whole platform; the token value used inside it is covered and never added. Everything else is the author's own time, shown in hours and valued at the author's rate so that phases can be compared and funded. Later phases list AI at per-token prices only in case a funder pays for it that way.

**Method of costing** (the one used in `site/finances/`): person time is hours times the author's derived rate, 5,600 EUR a month for 40 hours a week, which is 32.31 EUR an hour; AI is the list price per token where it is paid per token, or the flat subscription (140 EUR a month, counted once for the whole platform); servers at their real price. All figures are estimates, not quotes. The hours per topic (2 to 5 hours of a person's time to read the sources and audit both versions) are an assumption; measuring them is RQ5, and Phase 1 gives the first real number. Experts in other fields may cost more than this rate; that rate is not set.

| Phase | What is done | Size | Person time | AI | Other | Total (estimate) | Funding |
|---|---|---|---|---|---|---|---|
| **1. A branch, a few samples** (running; the subproject) | Data model; 3 to 5 sample topics in two versions from checked sources (open science and its five schools, multimedia learning, cognitive load first); prerequisite links; 2 readers | 3 to 5 topics | 6 to 20 h: 190 to 650 EUR | inside the existing subscription | 0 | **money: nothing extra**; **time: 6 to 20 h of the author's** (valued at 190 to 650 EUR) | **Funded.** The author: time and money, committed |
| **2. Two fields** | Systematic search of related work; education science and open science complete; every claim audited by a person; prerequisite links; pilot test with 20 to 30 readers; report on RQ1, RQ2, RQ5 | 60 to 100 topics | 120 to 500 h: 3,900 to 16,200 EUR | 12 to 200 USD at list prices (0.20 to 2 USD a topic, assumed) | readers 300 to 750 EUR (15 to 25 EUR each) | **about 4,200 to 17,100 EUR** | Not funded; sought |
| **3. History and a third field** | Historical links with statuses for the two fields; one field of natural science with an expert checker and a history-of-science reviewer; tests for RQ3 and RQ4 | 300 to 500 topics | 600 to 2,500 h: 19,400 to 80,800 EUR at the author's rate | 60 to 1,000 USD | readers 600 to 1,500 EUR | **about 20,000 to 83,000 EUR** | Not funded; sought |
| **4. Breadth** | The core topics of the sciences, the size of scope B of the Wikipedia import proposal; an editor role; independent checkers per field | about 5,000 topics | 10,000 to 25,000 h: 323,000 to 808,000 EUR | 1,000 to 10,000 USD | hosting 0 to 204 EUR a year | **about 0.3 to 0.8 million EUR**, several people over several years | Not funded; sought; only after Phases 2 and 3 report |
| **Upkeep** (each year after a phase) | Re-check 10 to 20 percent of topics | | 0.2 to 1 h a topic a year | small | | 6 to 32 EUR a topic a year | Sought with each phase |

**Each part is funded on its own.** A funder pays for one phase, which becomes a subproject with its own proposal, funder, amount, state, ledger and deliverables. The parent then reads "partly funded: n of 4 parts". Nobody has to fund the whole tree.

**What a funder gets for one phase.** A phase is a closed package: its topics, published and open; every claim with its source and verdict; a test report with real readers, failures included; the ledger of what was spent; and a written recommendation to continue, change or stop. Deliverables are listed in the project's `deliverables.yml`, tested and approved by a person who did not make them. If a phase's result says the method does not work, the next phase is not started.

**What is not promised.** That the tree will ever be complete; that readers will learn more than from existing resources (that is the question); dates for unfunded phases.

## 9. Relation to other Open Science work

- Ideas: [I-017](../../decisions.md#i-017) (a tree of science through time), [I-016](../../decisions.md#i-016) (Wikipedia import; its [proposal](../../proposals/wiki-import/wiki-import.md) has the cost analysis used above), [I-004](../../decisions.md#i-004) (a history of what we know, with certainty levels), [I-020](../../decisions.md#i-020) (prerequisites come with the topic).
- Decisions: [D-025](../../decisions.md#d-025) (the full vision is not feasible now; two levels), [D-026](../../decisions.md#d-026) (judge by a real-people understanding test).
- The part in progress: [Knowledge tree: education science and open science](../knowledge-tree-education-open-science/knowledge-tree-education-open-science.md).

## 10. Notes for the builder: funder and funding on a project page (specification, not built)

1. Source of truth: the `funding:` list in `<slug>-proposal.md`. No second copy.
2. Under the status line of every project page, one line: "Funding: <funder> (<what>), <state>", one item per funder, joined by commas.
3. States shown in plain words: committed = "committed"; paid = "paid"; pledged = "pledged"; sought = "looking for a funder".
4. When `amount` is null, show no number and no "0". When it is set, show amount and currency.
5. `what: time` is shown as "own time"; hours come from the finances page, linked, never typed twice.
6. A project whose status is `paused` and that has an entry in state `sought` shows a quiet notice: "Paused. Starts when its cost is covered. See the phases and costs", linking to the proposal's cost section.
7. A part shows "Part of <parent>" and its own funding line; the parent lists its parts with status and funding state.
8. `covers:` (free text, optional) is shown after the state: "committed, covers Phase 1 only".
9. The projects finder keeps its existing "looking for funding" filter; it is true when any entry is `sought` or the list is empty and status is proposal.
10. No payment, no button to pay. "Fund this" is a link to the Say box with the project preselected.
11. Funders are shown by the public name from config ("the author"), never an account name or e-mail.
12. `tools/check_project.py` warns when a project is `active` and no entry is `committed` or `paid`.
13. Text only, same typography as the status line; no badge colours beyond the existing status style.

### 10b. Parent and part funding: "partly funded" (specification, not built)

1. Each part (subproject) carries its own `funding:` list in its own proposal: funder, what, amount, currency, state. Nothing is inherited from the parent.
2. The parent's proposal lists its parts in `parts:` (phase, project slug or null when no project exists yet, title, funding_state).
3. A part counts as funded when its own proposal has an entry in state `committed` or `paid`; a part with no project counts as not funded.
4. The parent's status line shows the sum: "Partly funded: 1 of 4 parts" (0 of N: "Looking for a funder"; N of N: "Funded").
5. Under it, one row per part: phase, title (linked when the project exists), funder and state, amount when set; unfunded rows read "paused, looking for a funder" and link to the cost section.
6. The part's page shows "Part of <parent> (partly funded: 1 of 4 parts)" above its own funding line.
7. Money totals on the parent are the sum of its parts' ledgers; a parent has no costs of its own beyond its proposal.
8. In the projects finder a partly funded parent appears under both "in progress" and "looking for funding".
9. `tools/check_project.py` fails when a `parts:` entry names a project that does not exist or whose `part_of` is another parent.

## 11. References and how each was checked

Checked on 2026-12-11. **[A]** record and abstract read (Crossref, DataCite or OpenAlex). **[R]** record confirmed, abstract not available: what we say about the content is **unverified**. **[repo]** in `site/references-learning.bib` or `site/references-openscience.bib`, verdict from the evidence check where one exists. BibTeX for the new entries is in `references.bib` of this project.

- Ammar, W., et al. (2018). Construction of the Literature Graph in Semantic Scholar. *Proceedings of NAACL-HLT 2018, Volume 3 (Industry Papers)*, 84–91. https://doi.org/10.18653/v1/N18-3011 **[R]**
- Artstein, R., and Poesio, M. (2008). Inter-coder agreement for computational linguistics. *Computational Linguistics*. **[repo]**, not re-checked today.
- Doignon, J.-P., and Falmagne, J.-C. (1985). Spaces for the assessment of knowledge. *International Journal of Man-Machine Studies*, 23(2), 175–196. https://doi.org/10.1016/S0020-7373(85)80031-6 **[R]**
- Fecher, B., and Friesike, S. (2014). Open Science: One Term, Five Schools of Thought. In *Opening Science*, 17–47. Springer. https://doi.org/10.1007/978-3-319-00026-8_2 **[repo]**
- Fortunato, S., et al. (2018). Science of science. *Science*, 359(6379). https://doi.org/10.1126/science.aao0185 **[A]**
- Henrich, J., Heine, S. J., and Norenzayan, A. (2010). The weirdest people in the world? *Behavioral and Brain Sciences*. https://doi.org/10.1017/S0140525X0999152X **[repo]**, confirmed in the evidence check.
- Jaradeh, M. Y., Oelen, A., Farfar, K. E., Prinz, M., D'Souza, J., Kismihók, G., Stocker, M., and Auer, S. (2019). Open Research Knowledge Graph: Next Generation Infrastructure for Semantic Scholarly Knowledge. *Proceedings of the 10th International Conference on Knowledge Capture*, 243–246. https://doi.org/10.1145/3360901.3364435 **[A]**
- Kalyuga, S., Ayres, P., Chandler, P., and Sweller, J. (2003). The expertise reversal effect. *Educational Psychologist*. https://doi.org/10.1207/S15326985EP3801_4 **[repo]**, confirmed in the evidence check.
- Kinney, R., et al. (2023). The Semantic Scholar Open Data Platform. arXiv:2301.10140. https://doi.org/10.48550/arXiv.2301.10140 **[A]** (preprint)
- Kuhn, T. S. (1996). *The Structure of Scientific Revolutions* (3rd ed.; first published 1962). University of Chicago Press. https://doi.org/10.7208/chicago/9780226458106.001.0001 **[R]** (book, not read today)
- Liang, C., Wu, Z., Huang, W., and Giles, C. L. (2015). Measuring Prerequisite Relations Among Concepts. *Proceedings of EMNLP 2015*, 1668–1674. https://doi.org/10.18653/v1/D15-1193 **[A]**
- Lucassen, T., Dijkstra, R., and Schraagen, J. M. (2012). Readability of Wikipedia. *First Monday*. https://doi.org/10.5210/fm.v0i0.3916 **[A]**
- Merton, R. K. (1942). A note on science and democracy. **[repo]**, not re-checked today.
- Nesbit, J. C., and Adesope, O. O. (2006). Learning With Concept and Knowledge Maps: A Meta-Analysis. *Review of Educational Research*, 76(3), 413–448. https://doi.org/10.3102/00346543076003413 **[A]**
- Nielsen, F. Å., Mietchen, D., and Willighagen, E. (2017). Scholia, Scientometrics and Wikidata. In *The Semantic Web: ESWC 2017 Satellite Events*, 237–259. Springer. https://doi.org/10.1007/978-3-319-70407-4_36 **[A]**
- Pan, L., Li, C., Li, J., and Tang, J. (2017). Prerequisite Relation Learning for Concepts in MOOCs. *Proceedings of ACL 2017 (Volume 1)*, 1447–1456. https://doi.org/10.18653/v1/P17-1133 **[A]**
- Priem, J., Piwowar, H., and Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. arXiv:2205.01833. https://doi.org/10.48550/arXiv.2205.01833 **[A]** (preprint)
- Roediger, H. L., and Karpicke, J. D. (2006). Test-enhanced learning. *Psychological Science*. https://doi.org/10.1111/j.1467-9280.2006.01693.x **[repo]**, confirmed in the evidence check.
- Schroeder, N. L., Nesbit, J. C., Anguiano, C. J., and Adesope, O. O. (2018). Studying and Constructing Concept Maps: a Meta-Analysis. *Educational Psychology Review*, 30(2), 431–455. https://doi.org/10.1007/s10648-017-9403-9 **[R]**
- Sweller, J., van Merriënboer, J. J. G., and Paas, F. (2019). Cognitive architecture and instructional design: 20 years later. *Educational Psychology Review*. https://doi.org/10.1007/s10648-019-09465-5 **[repo]**, confirmed in the evidence check.
- UNESCO (2021). *UNESCO Recommendation on Open Science*. **[repo]**, not re-checked today.
- Vrandečić, D., and Krötzsch, M. (2014). Wikidata: a free collaborative knowledgebase. *Communications of the ACM*, 57(10), 78–85. https://doi.org/10.1145/2629489 **[A]** (the abstract is one sentence)

**Not verified, and marked so in the text:** the Khan Academy knowledge map; the IsisCB bibliography; the licence of OpenAlex; the full licence terms of Semantic Scholar and ORKG; the content of the four **[R]** sources (Ammar 2018, Doignon and Falmagne 1985, Kuhn 1996, Schroeder 2018), and of Vrandečić and Krötzsch (2014) beyond its one-sentence abstract.
