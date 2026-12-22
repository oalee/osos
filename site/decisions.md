---
title: Ideas, questions and decisions
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/25-w1-navigation-decisions-levels.md
    human_reviewed: false
---

# Ideas, questions and decisions

This page is the public record of what OSOS has asked, decided and tried. A record has a kind: **Q** question, **P** problem, **I** idea, **D** decision. IDs belong to a project, so `osos/D-001` is decision 1 of project `osos`, and they never change. Every record also has an audience: **general** (ideas, questions, principles), **feature** (something a reader sees or does on the platform) or **technical** (how it is built: libraries, hosting, build tools). Technical records are hidden by default on the map. Every decision shows its claim, the options considered, the reasons, how it was decided and by whom, its consequences, its dated status history and its links. Where the record does not say, the entry says "Not recorded". The format is defined in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 4.

Only the author can add entries. Which editor will keep this record is still open ([Q-002](#q-002)). This page is written by hand for now.

While we are testing, nothing on this site has been verified by a person unless it says so.

(explorations-log)=
## Explorations: what we tried

Besides questions, problems, ideas and decisions, OSOS records its **explorations**: what was tried, what came of it, and what was dropped. Each has an ID with the letter **E**, such as `osos/E-005`, and an outcome: kept, changed, dropped or in progress. Dropped features leave the site, but the attempt stays on record, because a failed attempt is knowledge too. Examples: the level tabs and the Learn view (dropped), the static idea-map pictures (dropped for OSOS Explorer), the hand-copied Farsi site (dropped for translation files), and trials of MediaWiki and a custom reader for the wiki (in progress). Read them all in [Explorations: what we tried](explorations.md).

(project-osos)=
## OSOS platform: general

Questions, problems, ideas and decisions about the platform that are not technical. Technical records are in [OSOS engineering](#project-osos-engineering).

(q-001)=
### Q-001 · Question · answered (2026-12-09)

**Which method defines audience levels?**

`osos/Q-001` · audience: general · Answered by [D-001](#d-001) (interim). Validation not yet done.

- **Raised by:** The author, in the request relayed in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md): "Instead of the categories (child, etc.) — what's the methodology? This was arbitrary. I want to be able to change that." The original message is not in the instructions log.
- **Why it matters:** The first levels (no tech background, age 10, teenager, adult, expert) were chosen without a method. The author called them arbitrary.
- **Current answer:** Answered for now by [D-001](#d-001). A research-based scheme is in use; comprehension tests with real readers are still to do.
- **Status history:**
  - 2026-12-09T17:00:15 raised in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
  - 2026-12-09 answered by [D-001](#d-001) (interim)
  - 2026-12-09 [D-011](#d-011) turns levels into writing rules, not tabs
- **Links:**
  - Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
  - Implemented by: not implemented yet (see [D-001](#d-001))
  - Pages affected: [how it works](how-it-works.md)
  - Supersedes or revisits: answered by [D-001](#d-001); revisits [D-007](#d-007)

(q-003)=
### Q-003 · Question · open (2026-12-09)

**Citations**

`osos/Q-003` · audience: feature · Can a reader cite a single section or experiment, not just a version?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5) ([prompt 03-fill-osos-project-0-site-pages: Fill OSOS project 0 site pages](/provenance/prompts/03-fill-osos-project-0-site-pages.md)). The author said earlier: "will need to think about citations later too" ([author's instructions](/provenance/direction.md) (2026-12-09T12:35:09)).
- **Why it matters:** Papers are meant to stay alive and change. A citation must point to something that stays the same. Not recorded in more detail.
- **Current answer:** Open. The question also asks whether a substantial review should get its own DOI, as open peer review journals do. The design document adds a "cite this version" action on the paper view (D-015) but does not answer this.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md) (moved from its open questions list)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(q-004)=
### Q-004 · Question · open (2026-12-09)

**Authorship rule**

`osos/Q-004` · audience: general · What contribution turns a reviewer into a co-author?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). The author's idea behind it: "if they want to contribute they can become author, or even just review would be appreciated acknowledged" ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)).
- **Why it matters:** People need to know before they join how their work will be credited. The question says to publish the rule before inviting anyone.
- **Current answer:** Open. The suggested basis is the CRediT contributor roles. A draft rule exists on the [contribute page](contribute.md), marked as planned.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [contribute](contribute.md), [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(q-005)=
### Q-005 · Question · open (2026-12-09)

**Journal policy**

`osos/Q-005` · audience: general · Do the target journals accept a public draft and an open review history?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5).
- **Why it matters:** A public draft could count as prior publication. The question says to check before the draft goes public; until then the workspace stays private and the public site shows only the platform project.
- **Current answer:** Open. Which journals are targeted: Not recorded.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(q-007)=
### Q-007 · Question · open (2026-12-09)

**Identity**

`osos/Q-007` · audience: general · How does a pseudonymous author fit with ORCID and journal authorship?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). The author said: "author would be a random name until its published" ([author's instructions](/provenance/direction.md) (2026-12-09T13:07:18)).
- **Why it matters:** The author is pseudonymous. ORCID and journals expect a real, identifiable author. The pseudonym plan from the earlier Openroot roadmap still applies.
- **Current answer:** Open.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(q-009)=
### Q-009 · Question · open (2026-12-09)

**Certainty ratings**

`osos/Q-009` · audience: general · Who assigns them, how are raters chosen, and how is the rating protected from gaming and from pressure by any camp?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). It follows from the author's idea of a certainty metric: "Maybe a metric like how certain we are?" ([author's instructions](/provenance/direction.md) (2026-12-09T12:45:36)).
- **Why it matters:** Certainty ratings are central to living knowledge ([I-004](#i-004), [I-006](#i-006)). A rating that can be gamed would damage trust in the whole platform.
- **Current answer:** Open. Nothing is built.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: related to [I-004](#i-004), [I-006](#i-006)

(q-010)=
### Q-010 · Question · open (2026-12-09)

**Name**

`osos/Q-010` · audience: general · Keep OSOS as the working name, or choose a public name now?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). The name came from the author: "maybe thats a better name" ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)).
- **Why it matters:** Not recorded.
- **Current answer:** Open. OSOS stays the working name for now.
- **Status history:**
  - 2026-12-09 recorded as open
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(q-011)=
### Q-011 · Question · open (2026-12-09)

**How is content verified before it counts as reviewed?**

`osos/Q-011` · audience: general · There is no verification process yet. [I-005](#i-005) proposes one.

- **Raised by:** The author: "there is not verification process yet, its ok for dev, but for actual yeah it needs, because of AI slop, and well, bugs" ([author's instructions](/provenance/direction.md) (2026-12-09T17:07:10)).
- **Why it matters:** AI drafts are useful but unreliable. Nothing may be called reviewed until a person has reviewed it. The design document makes this a principle (section 2, number 7).
- **Current answer:** Open. Until a process exists, every AI-made page says that no person has reviewed it.
- **Status history:**
  - 2026-12-09T17:07:10 raised by the author
  - 2026-12-09 added to this page by an AI worker (claude-sonnet-5-5) ([prompt 25-followup-1: Add verification question/idea entries](/provenance/prompts/25-followup-1.md))
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:07:10); [prompt 25-followup-1: Add verification question/idea entries](/provenance/prompts/25-followup-1.md)
  - Implemented by: not implemented yet
  - Pages affected: [AI provenance](provenance.md), [translating](translations.md)
  - Supersedes or revisits: none

(q-012)=
### Q-012 · Question · open (2026-12-09)

**How is OSOS governed democratically?**

`osos/Q-012` · audience: general · Who decides how the platform is run, once people other than the author take part?

- **Raised by:** The author, in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Why it matters:** OSOS wants to implement the Democratic and Public schools of open science. Today the author decides alone ([D-004](#d-004), [D-009](#d-009), [D-021](#d-021)). Beyond that: Not recorded.
- **Current answer:** Open. No governance exists. [I-007](#i-007) (research) and [I-008](#i-008) (a constitution) explore answers.
- **Status history:**
  - 2026-12-09 raised
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not applicable, still open
  - Pages affected: [vision](vision.md)
  - Supersedes or revisits: related to [I-003](#i-003), [I-007](#i-007), [I-008](#i-008)

(q-013)=
### Q-013 · Question · open (2026-12-09)

**How can anyone be heard or propose an idea on OSOS?**

`osos/Q-013` · audience: general · Anyone can sign up for a free account with a pen name. No email is needed.

- **Raised by:** The author, in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). The question is also listed in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 14.
- **Why it matters:** The Public school of open science asks for citizens taking part. Only the author can add records (see the introduction).
- **Current answer:** In your first week, you can send up to 5 proposals, comments or replies per day in total. The author still records new ideas here with credit.
- **Status history:**
  - 2026-12-09 raised
  - 2026-12-09 interim answer: not open yet; ideas go to the author, who records them with credit
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not applicable, still open
  - Pages affected: [contribute](contribute.md)
  - Supersedes or revisits: related to [D-003](#d-003)

(q-014)=
### Q-014 · Question · open (2026-12-09)

**How are outside video pipelines and hand-made videos evaluated and credited?**

`osos/Q-014` · audience: general · People may offer a video or a pipeline for making videos. How is it judged and credited?

- **Raised by:** The author, in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). The design is in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3.
- **Why it matters:** Narrated video is the target format for explanations ([P-005](#p-005)). Fair judging and credit decide whether outside people can help.
- **Current answer:** Proposed answer in the design document: outside pipelines and hand-made videos are judged with the same rubric as the project's own pipelines and are credited. The rubric covers learning effect, accuracy, cost per minute, licences, Farsi quality, accessibility and provenance. It is not yet applied. Open.
- **Status history:**
  - 2026-12-09 raised, with a proposed answer in the design document
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3
  - Implemented by: not applicable, still open
  - Pages affected: none yet
  - Supersedes or revisits: related to [P-005](#p-005)

(q-015)=
### Q-015 · Question · open (2026-12-09)

**Is the shared-cost rule fair?**

`osos/Q-015` · audience: general · Shared costs are split by hours logged per project. Is that fair?

- **Raised by:** The author, in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). The rule is in [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10.
- **Why it matters:** Two or more projects share one AI subscription and one home server. How the cost is split decides what each project appears to cost.
- **Current answer:** Open. The current rule ([D-018](#d-018)): split each month in proportion to hours logged per project; equally across active projects if no hours were logged. Whether this is fair: Not recorded.
- **Status history:**
  - 2026-12-09 raised
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10
  - Implemented by: not applicable, still open
  - Pages affected: none yet
  - Supersedes or revisits: related to [D-018](#d-018)

(q-016)=
### Q-016 · Question · open (2026-12-09)

**Which text-to-speech gives acceptable Farsi narration?**

`osos/Q-016` · audience: general · Videos must be narrated in Farsi as well as English. Which voice is good enough?

- **Raised by:** The AI planner (claude-opus-5-5), in the research proposal of the [video explanations](projects/video-explanations/video-explanations.md) project (research question RQ4), written from the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Why it matters:** Narrated video is the target format for explanations ([P-005](#p-005)), and OSOS explains in English and Farsi. Most text-to-speech services publish language counts, not a quality rating for Farsi; the ElevenLabs price page, for example, lists no individual languages (checked 2026-12-09). Open-weight Farsi voices exist (Piper `fa_IR`, Meta MMS-TTS), with different licences.
- **Current answer:** Open. The video project plans ratings of intelligibility and naturalness by at least three native speakers per voice. No voice has been tested yet.
- **Status history:**
  - 2026-12-09 raised in the video explanations proposal
- **Links:**
  - Source: [video explanations proposal](projects/video-explanations/video-explanations.md); the author's instructions of 2026-12-09 (evening)
  - Implemented by: not applicable, still open
  - Pages affected: [video explanations](projects/video-explanations/video-explanations.md)
  - Supersedes or revisits: related to [P-005](#p-005), [Q-014](#q-014)

(q-017)=
### Q-017 · Question · open (2026-12-11)

**Moshkelat P1: how are users kept safe from surveillance?**

`osos/Q-017` · audience: general · Who could be identified, by what, and what can reduce it?

- **Raised by:** The author, on idea [I-021](#i-021) (Moshkelat), 2026-12-11: it "has problems, and perhaps solutions for those problems, that can be explored." Candidates below were written by the AI coordinator; each source was checked on 2026-12-11. Nothing is built or chosen.
- **Why it matters:** Under a dictatorship, being identified as someone who named a problem can mean prison. Identification can come from the network address, the timing of activity, writing style, the device, or from seizing the server; hosting at home exposes the host. No design is safe without a written threat model.
- **Candidate solutions to explore:** (1) Serve the site only as a Tor onion service: traffic stays inside Tor, hiding both visitor and server location; limit: Tor can be blocked, and traffic-correlation attacks by an observer of both ends exist (a 2024 flow-correlation paper reports them, [doi:10.1145/3663408.3665824](https://doi.org/10.1145/3663408.3665824)); [onion services](https://community.torproject.org/onion-services/), [Snowflake](https://snowflake.torproject.org/) for reaching Tor when blocked. (2) Follow SecureDrop's pattern (onion-only, no logs, separate hardened machines; [securedrop.org](https://securedrop.org/)); limit: built for a few sources, not mass use. (3) Defeat stylometry by rewriting or obfuscating text; Brennan, Afroz and Greenstadt show obfuscation works against current classifiers but is hard to do by hand ([doi:10.1145/2382448.2382450](https://doi.org/10.1145/2382448.2382450)); limit: effort, and attacks improve. (4) Peer-to-peer sync without a central server (Briar syncs by Bluetooth/Wi-Fi when the internet is down; [briarproject.org](https://briarproject.org/how-it-works/)); limit: small groups, phone seizure. Not verified: stylometry tools such as Anonymouth (page unreachable).
- **Current answer:** Open. Needs a threat model first ([I-021](#i-021) says so).
- **Status history:**
  - 2026-12-11 raised as an open problem of [I-021](#i-021)
- **Links:**
  - Implemented by: not applicable, still open
  - Supersedes or revisits: relates to [I-021](#i-021)

(q-018)=
### Q-018 · Question · open (2026-12-11)

**Moshkelat P2: how are people who share a problem counted without identities and without fake accounts?**

`osos/Q-018` · audience: general · A count is only worth showing if it cannot be inflated or used to unmask people.

- **Raised by:** The author, on idea [I-021](#i-021) (Moshkelat), 2026-12-11: it "has problems, and perhaps solutions for those problems, that can be explored." Candidates below were written by the AI coordinator; each source was checked on 2026-12-11. Nothing is built or chosen.
- **Why it matters:** The headline feature is "how many share this problem". With anonymous accounts, one person can make thousands (the Sybil attack, [doi:10.1007/3-540-45748-8_24](https://doi.org/10.1007/3-540-45748-8_24)); demanding identity defeats safety ([Q-017](#q-017)).
- **Candidate solutions to explore:** (1) Proof of personhood: one human, one credential, e.g. at in-person "pseudonym parties" ([Borge et al., doi:10.1109/EuroSPW.2017.46](https://doi.org/10.1109/EuroSPW.2017.46)); limit: gatherings are unsafe under surveillance. BrightID builds a social-vouching graph ([brightid.org](https://www.brightid.org/); page loads, its claims were not read here, so unverified). (2) Social-graph Sybil defences such as SybilGuard use that attackers have few real trust links to honest users ([doi:10.1145/1159913.1159945](https://doi.org/10.1145/1159913.1159945)); limit: the vouching graph itself reveals who knows whom. (3) Publish counts with differential privacy, so no single person's presence changes them noticeably ([Dwork et al., doi:10.1007/11681878_14](https://doi.org/10.1007/11681878_14); book [doi:10.1561/0400000042](https://doi.org/10.1561/0400000042)); limit: protects privacy, not against fakes, and noise hides small groups. (4) Show confidence levels, not exact numbers, and label counts as unverified.
- **Current answer:** Open. No scheme gives strong anonymity and strong Sybil resistance together; an honest design may report ranges.
- **Status history:**
  - 2026-12-11 raised as an open problem of [I-021](#i-021)
- **Links:**
  - Implemented by: not applicable, still open
  - Supersedes or revisits: relates to [I-021](#i-021)

(q-019)=
### Q-019 · Question · open (2026-12-11)

**Moshkelat P3: how is discussion kept from manipulation with no central moderator to trust?**

`osos/Q-019` · audience: general · Who moderates, and how, when any moderator can be coerced or captured?

- **Raised by:** The author, on idea [I-021](#i-021) (Moshkelat), 2026-12-11: it "has problems, and perhaps solutions for those problems, that can be explored." Candidates below were written by the AI coordinator; each source was checked on 2026-12-11. Nothing is built or chosen.
- **Why it matters:** State-run accounts and coordinated groups can flood or derail discussion; yet a central moderation team is a single point of coercion and of distrust.
- **Candidate solutions to explore:** (1) Opinion-mapping instead of replies: Pol.is has people vote on short statements and clusters opinions, so there is no thread to flood and bridging statements surface ([Computational Democracy Project](https://compdemocracy.org/); used in Taiwan's [vTaiwan](https://info.vtaiwan.tw/)); limit: still countable by fake accounts ([Q-018](#q-018)); the Polis paper's DOI could not be verified. (2) Bridging-based ranking, as in X's Community Notes: show what people who usually disagree both rate helpful (Wojcik et al., [arXiv:2210.15723](https://arxiv.org/abs/2210.15723)); limit: slow, and needs a diverse rater pool. (3) Decidim's rule-bound participation (public processes, traceability; free software one can self-host; [decidim.org](https://decidim.org/)); limit: assumes a trusted administrator. (4) Federated or user-chosen moderation, with blocklists people subscribe to; no source verified here.
- **Current answer:** Open. Related: [I-003](#i-003), [I-009](#i-009), [I-012](#i-012).
- **Status history:**
  - 2026-12-11 raised as an open problem of [I-021](#i-021)
- **Links:**
  - Implemented by: not applicable, still open
  - Supersedes or revisits: relates to [I-021](#i-021)

(q-020)=
### Q-020 · Question · open (2026-12-11)

**Moshkelat P4: how can anonymous experts be trusted?**

`osos/Q-020` · audience: general · How does a pseudonym earn reputation without revealing who it is?

- **Raised by:** The author, on idea [I-021](#i-021) (Moshkelat), 2026-12-11: it "has problems, and perhaps solutions for those problems, that can be explored." Candidates below were written by the AI coordinator; each source was checked on 2026-12-11. Nothing is built or chosen.
- **Why it matters:** Value comes from arguments and data, "names don't matter", but a reader must still judge whether an anonymous lawyer's draft constitution is competent. Verifying a diploma would identify the person.
- **Candidate solutions to explore:** (1) Let work earn trust: a pseudonym's record of checked contributions (sources, reviews, accepted fixes) as in the OSOS verification process ([I-005](#i-005)); limit: slow start, and one person's several pseudonyms. (2) Anonymous credentials: a trusted body (a bar association abroad) issues a credential "holder is a lawyer" that is shown without revealing identity (Camenisch and Lysyanskaya, [doi:10.1007/3-540-44987-6_7](https://doi.org/10.1007/3-540-44987-6_7)); limit: needs an issuer people trust, and issuing needs contact. (3) Revocable pseudonyms: BLAC lets a service block a misbehaving anonymous user without learning who they are ([Tsang et al., doi:10.1145/1880022.1880033](https://doi.org/10.1145/1880022.1880033)); limit: research-grade, heavy. (4) Review by several independent pseudonymous experts and publish the agreement, rather than trusting one. Not verified: any deployed system of anonymous professional credentials.
- **Current answer:** Open. Related: [I-008](#i-008), [I-005](#i-005).
- **Status history:**
  - 2026-12-11 raised as an open problem of [I-021](#i-021)
- **Links:**
  - Implemented by: not applicable, still open
  - Supersedes or revisits: relates to [I-021](#i-021)

(q-021)=
### Q-021 · Question · open (2026-12-11)

**Moshkelat P5: how can projects be funded from or into a sanctioned or censored country?**

`osos/Q-021` · audience: general · Money, sanctions law, and the safety of donors and recipients.

- **Raised by:** The author, on idea [I-021](#i-021) (Moshkelat), 2026-12-11: it "has problems, and perhaps solutions for those problems, that can be explored." Candidates below were written by the AI coordinator; each source was checked on 2026-12-11. Nothing is built or chosen.
- **Why it matters:** Funding specific projects is part of the idea. Sanctions limit payments to or from Iran; banks may refuse; donors and recipients inside the country can be traced through payments. This is a legal and practical question, not a legal opinion here.
- **Candidate solutions to explore:** (1) Fund projects abroad (deliverables made outside, such as research, software, legal drafts) through a fiscal sponsor or foundation with sanctions counsel, so no money crosses the border; limit: excludes local spending. (2) Use existing authorisations: OFAC's Iran general licences cover some personal-communications and related services (the ITSR section 560.540 and former GL D-2 are described at [OFAC FAQ topic 1551](https://ofac.treasury.gov/faqs/topic/1551)); limit: narrow, and OSOS would need counsel to confirm scope. (3) Humanitarian carve-outs: a UN Security Council resolution of 2022 (2664) is reported to exempt humanitarian aid from asset-freeze regimes; the UN page could not be fetched, so unverified. (4) Cryptocurrency or cash intermediaries; limit: traceable, may itself break rules, and puts recipients at risk; not recommended without legal advice. A donor-side risk: published donor lists should be optional.
- **Current answer:** Open. Needs a lawyer, not a developer.
- **Status history:**
  - 2026-12-11 raised as an open problem of [I-021](#i-021)
- **Links:**
  - Implemented by: not applicable, still open
  - Supersedes or revisits: relates to [I-021](#i-021)

(i-002)=
### I-002 · Idea · proposed (2026-12-09)

**Questions, ideas and decisions with version history for everything**

`osos/I-002` · audience: feature · Every page and every record has a visible, selectable history.

- **Idea:** Show what changed, how, and let readers pick a version of any page, including the records themselves.
- **Problem addressed:** The author wanted to be able to view the history of everything: "what changed, how, with selectable versions" (author's request B in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)).
- **Depends on:** Git history for every page ([D-006](#d-006)).
- **Status history:**
  - 2026-12-09T17:00:15 proposed in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
  - 2026-12-09 partly built: a version list in the page bar ([646b557](https://ososcience.duckdns.org/git/osos/osos/commit/646b557))
- **Links:**
  - Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
  - Implemented by: partly: [646b557](https://ososcience.duckdns.org/git/osos/osos/commit/646b557)
  - Pages affected: [this page](decisions.md), [roadmap](roadmap.md)
  - Supersedes or revisits: related to [D-020](#d-020)

(i-003)=
### I-003 · Idea · proposed (2026-12-09)

**Pol.is-style deliberation**

`osos/I-003` · audience: feature · A way for many people to state positions and find agreement, like pol.is.

- **Idea:** Bring deliberative democracy into the vision. The author: "also in vision to include deliberative democracy like pol.is" ([author's instructions](/provenance/direction.md) (2026-12-09T12:41:43)).
- **Problem addressed:** Public taking part in science and in the platform. The author gave no further reason in the record.
- **Depends on:** People who can take part (sign-up is open, [Q-013](#q-013)).
- **Status history:**
  - 2023-03-23 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub): the paper presents Pol.is as a place where people deliberate and reach consensus, and proposes using it (project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); date from its Git history)
  - 2026-12-09T12:41:43 proposed by the author
  - 2026-12-09 extended by [I-007](#i-007)
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:41:43)
  - Implemented by: not implemented yet
  - Pages affected: [vision](vision.md), [roadmap](roadmap.md)
  - Supersedes or revisits: extended by [I-007](#i-007); first proposed in 2023 in project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md)

(i-004)=
### I-004 · Idea · proposed (2026-12-09)

**A history of what we know, with certainty levels**

`osos/I-004` · audience: general · Show when humanity got new arguments, when they were accepted, and how certain we are.

- **Idea:** The author: "you can see when humanity has new arguments and criticism, and when it was accepted, and like whats the consensus and how many people agree with claims (like for climate change for example)" ([author's instructions](/provenance/direction.md) (2026-12-09T12:45:36)).
- **Problem addressed:** It shows how humanity knows science changes, and that what we know is subject to change. The author suggested a certainty metric.
- **Depends on:** A community of researchers who rate claims, and an answer to [Q-009](#q-009).
- **Status history:**
  - 2026-12-09T12:45:36 proposed by the author
  - 2026-12-09 extended by [I-006](#i-006)
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:45:36)
  - Implemented by: not implemented yet
  - Pages affected: [vision](vision.md), [roadmap](roadmap.md)
  - Supersedes or revisits: extended by [I-006](#i-006); see [Q-009](#q-009)

(i-005)=
### I-005 · Idea · proposed (2026-12-09)

**Verification process**

`osos/I-005` · audience: general · Human and expert review of AI-made content, factual checks against sources, and bug reports, before anything is marked reviewed.

- **Idea:** Before OSOS is used for real, a process must exist that decides when something counts as reviewed.
- **Problem addressed:** The author: "because of AI slop, and well, bugs" ([author's instructions](/provenance/direction.md) (2026-12-09T17:07:10)). See [Q-011](#q-011).
- **Depends on:** Reviewers (people), and a rule for marking pages as reviewed.
- **Status history:**
  - 2026-12-09T17:07:10 proposed from the author's instruction
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:07:10); [prompt 25-followup-1: Add verification question/idea entries](/provenance/prompts/25-followup-1.md)
  - Implemented by: not implemented yet
  - Pages affected: [AI provenance](provenance.md), [roadmap](roadmap.md)
  - Supersedes or revisits: answers [Q-011](#q-011) in part

(i-006)=
### I-006 · Idea · proposed (2026-12-09)

**Living knowledge**

`osos/I-006` · audience: general · Papers stay alive; every claim shows its history, counter-claims, who accepts it and why.

- **Idea:** Each claim shows its history of evidence, the counter-claims and how they were addressed, how many researchers accept it and why, and consensus statistics over time, including for contested topics.
- **Problem addressed:** The author: "papers live, and we have the latest knowledge of human kind"; "it just transparently shows ... what are the arguments, counter arguments, how many researchers accepts" ([author's instructions](/provenance/direction.md) (2026-12-09T17:09:09)).
- **Depends on:** [I-004](#i-004); a community of researchers; an answer to [Q-009](#q-009).
- **Status history:**
  - 2026-12-09T17:09:09 proposed by the author
  - 2026-12-09 made the centre of the [vision](vision.md#living-knowledge) (commit [77ec95b](https://ososcience.duckdns.org/git/osos/osos/commit/77ec95b))
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:09:09)
  - Implemented by: not implemented yet
  - Pages affected: [vision](vision.md#living-knowledge), [roadmap](roadmap.md)
  - Supersedes or revisits: extends [I-004](#i-004)

(i-007)=
### I-007 · Idea · proposed (2026-12-09)

**Deliberative digital democracy: research and development**

`osos/I-007` · audience: general · Research how to run real deliberation online, and build it.

- **Idea:** A research and development effort on deliberative digital democracy. It extends the pol.is idea.
- **Problem addressed:** How OSOS and the communities around it make decisions democratically ([Q-012](#q-012)). Further reasoning: Not recorded.
- **Depends on:** [I-003](#i-003); [Q-013](#q-013) (people need a way in).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)))
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: [vision](vision.md)
  - Supersedes or revisits: extends [I-003](#i-003)

(i-008)=
### I-008 · Idea · proposed (2026-12-09)

**A constitution: professional legal text plus a plain version**

`osos/I-008` · audience: general · A governing text in precise legal language, with a plain version everyone understands.

- **Idea:** OSOS gets a constitution in two forms: professional legal text, and a plain-language version that people of any background can understand.
- **Problem addressed:** Governance ([Q-012](#q-012)) and understanding by everyone. Further reasoning: Not recorded.
- **Depends on:** [Q-012](#q-012); a legal professional (who: Not recorded.).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)))
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: none yet
  - Supersedes or revisits: relates to [Q-012](#q-012)

(i-009)=
### I-009 · Idea · proposed (2026-12-09)

**Democratic social media, ranked for civic solutions and common ground**

`osos/I-009` · audience: general · A social platform whose ranking rewards solutions and agreement, not attention.

- **Idea:** A democratic social media platform whose ranking is optimised for civic solutions and common ground.
- **Problem addressed:** Not recorded in the author's words. The design document does not discuss it.
- **Depends on:** [I-007](#i-007) (deliberation research).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)))
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: none yet
  - Supersedes or revisits: relates to [I-007](#i-007)

(i-010)=
### I-010 · Idea · proposed (2026-12-09)

**Idea map**

`osos/I-010` · audience: feature · A map of how ideas, problems, questions, decisions and projects connect.

- **Idea:** A clickable map built from the links between records and projects.
- **Problem addressed:** Finding things when there are very many ideas: "Design for a million ideas" ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 2, principle 5).
- **Depends on:** A graph file in Git ([D-013](#d-013)).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)))
  - 2026-12-09 design accepted: [D-013](#d-013)
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 5
  - Implemented by: not implemented yet
  - Pages affected: none yet
  - Supersedes or revisits: designed by [D-013](#d-013)

(i-011)=
### I-011 · Idea · proposed (2026-12-09)

**Funding through an outside fiscal host with a public ledger**

`osos/I-011` · audience: general · Money is held by an outside organisation, and everyone can read the ledger.

- **Idea:** Funding goes through an outside fiscal host (the Open Collective style), with a public ledger.
- **Problem addressed:** Today the author pays for everything. The design says: "All costs are public ... The author funds the projects for now" ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10). Why a host: Not recorded.
- **Depends on:** [D-018](#d-018) (open finances in Git first).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))); listed under "Later" in the design document
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10
  - Implemented by: not implemented yet
  - Pages affected: [roadmap](roadmap.md)
  - Supersedes or revisits: follows [D-018](#d-018)

(i-012)=
### I-012 · Idea · proposed (2026-12-09)

**Pol.is-style discussion attached to each problem, idea or question**

`osos/I-012` · audience: feature · Every problem, idea and question gets its own discussion where people state positions and find common ground.

- **Idea:** Attach a Pol.is-style discussion to each problem, idea or question, so that the people affected can state positions, vote on each other's statements and see where they agree. It is the deliberation layer of the system architecture ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a). It extends [I-003](#i-003), which put pol.is-style deliberation into the vision without saying where it lives.
- **Problem addressed:** People affected by a problem or an idea have no place on OSOS to be heard ([Q-013](#q-013)); governance needs a way to find agreement ([Q-012](#q-012)). Further reasoning: Not recorded.
- **Depends on:** People who can take part ([Q-013](#q-013)); the records having one identity across layers ([D-024](#d-024)).
- **Status history:**
  - 2023-03-30 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub): the proposed writing platform links each text to questions and to discussions on Pol.is (project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); date from its Git history)
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))); listed as the deliberation layer in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a
  - Implemented by: not implemented yet
  - Pages affected: none yet
  - Supersedes or revisits: extends [I-003](#i-003); first proposed in 2023 in project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md)

(i-013)=
### I-013 · Idea · proposed (2026-12-09)

**Anyone can write a proposal with an easy guided form (no expertise needed)**

`osos/I-013` · audience: feature · A simple form of plain questions turns anyone's idea into a proper, open proposal.

- **Idea:** A guided form, in plain language, that walks anyone through writing an idea or a proposal: what problem they see, why it matters, what they want to do, what would show it worked, what it costs, what backs it up, what could go wrong and what is open. The result is an open (CC-BY) proposal, versioned in Git, that becomes a record and connects to the map. The author: "Also a platform is to create ideas/proposals, even for normal people, so easy UI, no experts. So it should have details like citations, backings, arguments, questions, a proposal like legit, like a research proposal or grant proposals, which are open source." (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)))
- **Problem addressed:** Submitting a new project still requires a separate process ([Q-013](#q-013)).
- **Depends on:** A way to submit a project online ([Q-013](#q-013)). A first version of the questions exists as a template on [Propose an idea or a project](start-a-project.md); the form itself is not built.
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))); template written on [start a project](start-a-project.md)
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: template only ([start a project](start-a-project.md), `docs/proposal-template.md`); form not implemented
  - Pages affected: [start a project](start-a-project.md)
  - Supersedes or revisits: relates to [D-017](#d-017)

(i-014)=
### I-014 · Idea · proposed (2026-12-09)

**Watch ideas progress: a timeline over versions in the map**

`osos/I-014` · audience: feature · Step through earlier versions of the map and see what was added, changed or retired.

- **Idea:** The map shows only what is current. Retired and superseded items leave the current map but stay in the history, and a version selector shows earlier states. The author: "the retired dead ones are removed, but in Version selection can show previous". The author also asked that versions in the map let people watch ideas progress over time, as a feature (the author's instructions of 2026-12-09; the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Problem addressed:** Not recorded as a separate problem. It brings the version history of [I-002](#i-002) to the map.
- **Depends on:** The map versions written at each build (`/api/versions/`, one graph per Git commit that changed the map or the records); the version selector in [OSOS Explorer](https://ososcience.duckdns.org/explore/) ([D-023](#d-023)).
- **Status history:**
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: versions data in `tools/api.py`; the Explorer view is not built yet
  - Pages affected: [idea map](idea-map.md), [OSOS Explorer](https://ososcience.duckdns.org/explore/)
  - Supersedes or revisits: extends [I-002](#i-002); relates to [D-023](#d-023)

(i-015)=
### I-015 · Idea · proposed (2026-12-09)

**Digital democracy research under dictatorships, with Iran as a case study**

`osos/I-015` · audience: general · Research how digital democracy can work where people live under a dictatorship, starting with Iran.

- **Idea:** The author: "or do digital democracy research in context of dictatorships, case study Iran" (the author's instructions of 2026-12-09; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). A first proposal is written: [Digital democracy under dictatorship: Iran as a case study](proposals/digital-democracy-iran.md).
- **Problem addressed:** Not recorded. It applies the research of [I-007](#i-007) to a setting where taking part can be dangerous.
- **Depends on:** Not recorded. The proposal names participant safety as a precondition.
- **Status history:**
  - 2023-03-23 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub): the first version of the paper asks how digital democracy can serve the people of Iran under a "totalitarian regime" and after it (project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); date from its Git history)
  - 2026-12-09 proposed by the author (the author's instructions of 2026-12-09)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: not implemented yet
  - Pages affected: [Digital democracy under dictatorship](proposals/digital-democracy-iran.md)
  - Supersedes or revisits: relates to [I-007](#i-007); first proposed in 2023 in project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md)

(i-016)=
### I-016 · Idea · proposed; queued with a cost analysis (2026-12-09)

**Fill the wiki with scientific knowledge from Wikipedia, so the map and education are populated**

`osos/I-016` · audience: general · Import Wikipedia's scientific articles into the OSOS wiki and map, with plain versions and learning material added on top.

- **Idea:** The author: "i want in the platform to be like one part ish wiki, and fill everything scientific from wiki there so map would be populated and also ideas/educations (but like queue those with cost analysis, just do a few main subjects like we talked before)" (the author's instructions of 2026-12-09; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). The full import is queued, not started: the proposal [Import scientific knowledge from Wikipedia](proposals/wiki-import/wiki-import.md) compares three scopes with their costs. A small seed of main subjects is already on the [wiki](wiki.md) as a showcase of what a page looks like; it is not the import itself.
- **Problem addressed:** The wiki layer of OSOS (design document, section 1a) is nearly empty, so the map has few topics to connect ideas to, and learners have little to read.
- **Depends on:** A verification process for AI-written plain versions ([Q-011](#q-011)); a decision on how CC BY-SA pages from Wikipedia sit next to CC-BY content from OSOS.
- **Status history:**
  - 2026-12-09 proposed by the author; queued with a cost analysis; showcase seed written (the author's instructions of 2026-12-09)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: [proposal/wiki-import](proposals/wiki-import/wiki-import.md) (queued); showcase seed by `tools/wiki_seed.py`
  - Pages affected: [Wiki](wiki.md), the [map in OSOS Explorer](https://ososcience.duckdns.org/explore/#/map?focus=osos/I-016)
  - Supersedes or revisits: relates to [I-006](#i-006) living knowledge and [D-024](#d-024) connected layers

(i-017)=
### I-017 · Idea · proposed (2026-12-11)

**A tree of science through time, with videos at every branch**

`osos/I-017` · audience: general · Science shown chronologically: how it began, the first theories we know, then branches (psychology, history, sociology…), each with its own timeline, ending at today's knowledge and experiments; showing when something was proposed, rejected and later accepted.

- **Idea:** The author: "imagine the topic science, it could be viewed chronologically with videos … expand into different branches (psychology, history, sociology), and each branch also has its chronological tree, and at the end of branches is the latest scientific knowledge, or experiments, and this showed when something was proposed but denied and later accepted." (The author, 2026-12-11, verbatim in this conversation; saved as ideas, not to build yet.)
- **Problem addressed:** Anyone, at any level, should be able to learn a subject: open science as access *and understanding*.
- **Depends on:** The full vision (all knowledge, all levels, all languages) is not feasible now ([D-025](#d-025)); needs filled wiki and records ([I-016](#i-016)).
- **Status history:**
  - 2026-12-11 proposed by the author as an idea, not a build
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: Extends [I-004](#i-004) (a history of what we know, with certainty levels).

(i-018)=
### I-018 · Idea · proposed (2026-12-11)

**Documentaries that grow: 1 hour, then 2, then 10**

`osos/I-018` · audience: general · All videos on a topic together form a documentary series; you watch the first hour, then more episodes, each going deeper.

- **Idea:** The author: "imagine all videos together would give you 1 hour documentary, or 2, or 10 (each adds, so you can first watch 1 h then 2 h then the rest episodes, each episode goes into more depth)." (The author, 2026-12-11, verbatim in this conversation; saved as ideas, not to build yet.)
- **Problem addressed:** Anyone, at any level, should be able to learn a subject: open science as access *and understanding*.
- **Depends on:** Video quality good enough to watch for an hour; [D-025](#d-025) keeps two levels for now.
- **Status history:**
  - 2026-12-11 proposed by the author as an idea, not a build
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: Relates to the depth ladder ([levels of depth](projects/levels-of-depth/levels-of-depth.md)).

(i-019)=
### I-019 · Idea · proposed (2026-12-11)

**Propaganda, told from the beginning**

`osos/I-019` · audience: general · A learning path for propaganda: definitions (several), first instances in history, what counts as propaganda, and above all how it works: Edward Bernays (Freud's nephew) bringing psychology into propaganda, how it taps human cognitive biases and fallacies and works below awareness, unless a person practises critical thinking, which leads to explaining critical thinking.

- **Idea:** The author: "first explaining the definition, what it is, different definitions, and first instances in history and what accounts as propaganda and how it works (specially how it works, the story of Bernays, Freud's nephew, that brought psychology into propaganda, and how propaganda taps into cognitive errors of humans (fallacies) and works on an unconscious level, unless that person practises critical thinking." (The author, 2026-12-11, verbatim in this conversation; saved as ideas, not to build yet.)
- **Problem addressed:** Anyone, at any level, should be able to learn a subject: open science as access *and understanding*.
- **Depends on:** Sources for each claim (e.g. Bernays's own writing and historians of propaganda) before any script.
- **Status history:**
  - 2026-12-11 proposed by the author as an idea, not a build
  - 2026-12-12 the author asked to build it, videos first: basics before the case. A ladder of short layman videos: (1) how the unconscious works and the thinking errors everyone makes, with examples; (2) how Freud's ideas were used to steer crowds, the story of his nephew Edward Bernays in politics and then advertising; (3) how propaganda uses both; then the Woman Life Freedom case. Facts are being checked against sources before any script (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: Relates to the project [Explaining propaganda](projects/explaining-propaganda/explaining-propaganda.md) and the wiki pages propaganda, persuasion, cognitive biases, logical fallacies, critical thinking.

(i-020)=
### I-020 · Idea · proposed (2026-12-11)

**Learn X: the prerequisites come with it**

`osos/I-020` · audience: general · When someone wants to learn a subject, the platform loads what it builds on (its prerequisites) together with the subject, e.g. propaganda brings cognitive biases and critical thinking.

- **Idea:** The author: "maybe UX is that you want to learn this, it loads prerequisites and gives you prerequisites + the subject." (The author, 2026-12-11, verbatim in this conversation; saved as ideas, not to build yet.)
- **Problem addressed:** Anyone, at any level, should be able to learn a subject: open science as access *and understanding*.
- **Depends on:** Prerequisite links in the wiki/map data; a check with real learners.
- **Status history:**
  - 2026-12-11 proposed by the author as an idea, not a build
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: Uses the map's broader/depends-on links ([I-010](#i-010) idea map).

(i-021)=
### I-021 · Idea · proposed (2026-12-11)

**Moshkelat: raise a problem, see who shares it, and carry it to a funded project**

`osos/I-021` · audience: general · An app (Persian *moshkelat*, "problems") where people, for example in Iran, raise their problems; the system matches similar problems and shows how many people share each; each problem opens a discussion; proposals answer problems, are explained plainly, and people fund specific project proposals with deliverables. Anyone contributes at their level and anonymously: a lawyer can help write a constitution in legal language from inside Iran, because arguments and data matter, not names.

- **Idea:** The author: "an app, moshkelat or problems, so Iranians can raise their voice by raising their problems, and the system matching with other users and showing how many have the problems; then connected to a discussion forum where people discuss ideas, then proposals that address these problems, explained to people, and then people can fund the proposals for specific projects with deliverables. Digital democracy in a dictatorship context is an open question; this is one idea, so people can contribute meaningfully at any level … names don't matter, arguments and data do." (The author, 2026-12-11; saved as an idea, not to build yet.)
- **Problem addressed:** People under a dictatorship cannot safely say what is wrong, see that others share it, or turn it into solutions.
- **Coordinator's notes:** this is the platform's own lifecycle (problem, discussion, proposal, funding, delivery, verification) seen from a citizen's side. The author: it is one idea in the idea bank, not a direction. Open risks: the safety of users (anonymity against IP, timing and writing-style identification; home hosting), and counting people who share a problem without identities is open to fake accounts (an open research question, not a promise).
- **Depends on:** a threat model and security design before any public use; [I-015](#i-015); [I-012](#i-012) discussion on each problem; the deliverables lifecycle.
- **Problems to explore:** [Q-017](#q-017) safety under surveillance; [Q-018](#q-018) counting without identities or fake accounts; [Q-019](#q-019) manipulation and moderation; [Q-020](#q-020) trust in anonymous experts; [Q-021](#q-021) funding under sanctions. Also: reaching the site during internet shutdowns (candidates: Snowflake, Briar) is covered in Q-017.
- **Status history:**
  - 2026-12-11 proposed by the author as an idea, not a build
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-015](#i-015), [I-008](#i-008), [I-009](#i-009), [I-012](#i-012)

(i-022)=
### I-022 · Idea · built (2026-12-09)

**Every page says which AI made it, and from which prompt**

`osos/I-022` · audience: feature · Every page and translation names the AI model that made it and the prompt it was made from. A reader can always see what a person wrote, what an AI wrote, and whether a person checked it.

- **Idea:** The author: "like everything connected too, this version is translated with this AI model, or this is generated with this AI model with this prompt. MAXIMUM TRANSPARENCY" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** AI-written text reads like fact; without its origin a reader cannot judge it.
- **Depends on:** A verification process ([Q-011](#q-011)) to make "reviewed by a person" mean something.
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: the `provenance` block in each page's front matter, the prompts in `provenance/prompts/` and the [provenance page](provenance.md); no page is reviewed by a person yet
  - Supersedes or revisits: relates to [I-005](#i-005) verification and [D-020](#d-020) the living design document

(i-023)=
### I-023 · Idea · explored (2026-12-09)

**The platform is an implementation of the five schools of open science**

`osos/I-023` · audience: general · OSOS is built to carry out all five schools of open science, and is open itself, so anyone can correct it. The schools (after Fecher and Friesike) are: democratic, pragmatic, infrastructure, public and measurement.

- **Idea:** The author: "the platform itself is the implementation of the open science, the five schools of thought, the idea is to implement that, it does address all … it's a platform that is open itself in the platform, and if errors are found, people can update it" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Open science is usually taken up one part at a time (open access, or open data); no single place tries all of it.
- **Depends on:** Not recorded.
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: the page [What is open science](what-is-open-science.md) and the landing page name the schools; five videos about the schools were made and withdrawn on 2026-12-11 (`docs/PLAN-2026-12-11-VIDEO-QUALITY.md`); which feature serves which school is not checked by a person
  - Supersedes or revisits: relates to [D-022](#d-022) explain from the basics and [D-004](#d-004) platform first

(i-024)=
### I-024 · Idea · explored (2026-12-10)

**The same work through the interface each person prefers**

`osos/I-024` · audience: general · One body of work in Git, reached through the interface each person is used to. For example an Overleaf-like editor for technical writers, a Google Docs-like one for social scientists, a wiki for readers, Git for programmers. Every person is a user; they differ in which interface and which dimension of the platform they see.

- **Idea:** The author: "so ideally this is accessible for all, given all their preferences, and what works for them, like for techies that like Overleaf, an Overleaf-like UI, for social scientists, Google Docs-like? not necessarily limited to those but maybe we can start with those? all platforms are connected to the same data, Git version controlled, everything open" (The author, 2026-12-10; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** One interface fits one kind of person; the others stay out.
- **Depends on:** [D-024](#d-024) connected layers; the editor question [Q-002](#q-002).
- **Status history:**
  - 2026-12-10 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-10
  - Implemented by: partly: the editor has a rich-text view and a source view on the same Markdown file (`editor/`); the reading site, the Explorer and the Git host show the same repositories. No Google Docs-like mode
  - Supersedes or revisits: extends [D-024](#d-024); relates to [Q-002](#q-002) and [D-002](#d-002)

(i-025)=
### I-025 · Idea · explored (2026-12-09)

**Report a bug in science or in an argument**

`osos/I-025` · audience: general · Anyone can file a bug against a claim or an argument, as programmers do against software. The bug is linked to the claim it weakens and to proposed fixes. The author's example: a bug in democracy is that people can be manipulated (propaganda works); candidate fixes are digital democracy that spreads checked facts, and teaching critical thinking.

- **Idea:** The author: "like in democracy there is a question, or raising or finding a bug (bug as in software, but a bug in the science or the argument, the claim), like a bug against democracy: well, people can be manipulated (propaganda works); a solution would be digital democracy, such that we disseminate truth (scientific facts), and solutions for this such as teaching critical thinking to people, which connects to education and democracy" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Criticism of a claim is scattered over papers and replies; there is no one place where a weakness is stated, linked and answered.
- **Depends on:** Claims as records ([I-006](#i-006)); a verification process ([Q-011](#q-011)).
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: partly: the map has node kinds `bug` and `claim` (`site/map/graph.yml`, design document section 5a) with a few examples; nobody outside can file one
  - Supersedes or revisits: relates to [I-006](#i-006) living knowledge and [I-004](#i-004)

(i-026)=
### I-026 · Idea · built (2026-12-10)

**The whole platform has versions, not only its text**

`osos/I-026` · audience: feature · Any earlier version of the whole site can be opened: its pages, its interface and its behaviour.

- **Idea:** The author: "make sure everything is version controlled (even the platform itself, I should be able to easily change the version to see previous versions, not just the text, the whole platform, ideally, changes of UI, algo, stuff)" (The author, 2026-12-10; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** A text history does not show how the platform itself looked and behaved when a decision was made.
- **Depends on:** [D-006](#d-006) Git as the record.
- **Status history:**
  - 2026-12-10 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-10
  - Implemented by: a frozen copy of the site is kept at each publish and a version bar switches between them (`tools/build_version.sh`, `tools/osos-version-bar.js`); the services (editor, say) are not frozen
  - Supersedes or revisits: extends [I-002](#i-002); relates to [I-014](#i-014)

(i-027)=
### I-027 · Idea · explored (2026-12-09)

**A shared task board for developing software and ideas together**

`osos/I-027` · audience: feature · A board of tasks, like Jira, connected to the platform, so several people can develop software and ideas together.

- **Idea:** The author: "maybe it also needs to get connected (the software dev part and maybe idea dev) to something like Jira? well for collaborative working something like that is needed, no?" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** With several contributors nobody can see who is doing what, or what is waiting.
- **Depends on:** Accounts for contributors ([Q-007](#q-007)).
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: partly: the [AI dev workbench](projects/dev-dashboard/dev-dashboard.md) has tickets, a queue and results for one user; the author wants it collaborative later. No shared board exists
  - Supersedes or revisits: relates to [D-020](#d-020)

(i-028)=
### I-028 · Idea · explored (2026-12-10)

**A public CV for each contributor, with an anonymous form**

`osos/I-028` · audience: feature · Each contributor has a public page that says who did the work and at what rate, under a pseudonym if needed. The page is linked from the open finances. People who cannot safely use their name get an anonymised form.

- **Idea:** The author: "ideally I think we can connect that I can have like a public CV too (… anonymised; oh well, let's start with public and then think about this later)" (The author, 2026-12-10; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Open finances name an hourly rate; a reader needs to know whose work it pays for, without forcing anyone to be identified.
- **Depends on:** The identity question [Q-007](#q-007); open finances [D-018](#d-018).
- **Status history:**
  - 2026-12-10 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-10
  - Implemented by: partly: one maintainer page under a pseudonym (`site/people/maintainer.yml`, `tools/people.py`)
  - Supersedes or revisits: relates to [D-018](#d-018) and [Q-007](#q-007)

(i-029)=
### I-029 · Idea · built (2026-12-11)

**Random names: double-blind writing and guest voices**

`osos/I-029` · audience: feature · Everyone in the editor writes under a random name until the paper is published; guests get random names too. The link between a name and a person is kept private.

- **Idea:** The author: "in the collaborative writing platform, everyone gets a randomized name for double blindness, until the paper is published in a publication publicly" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Names bias review, and a public Git history would expose reviewers who did not agree to be named.
- **Depends on:** The identity question [Q-007](#q-007); the authorship rule [Q-004](#q-004) for what happens at publication.
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: `editor/pseudonym.py` and `editor/blind.py` (invited users only); guest names in the say service. Not tested with a real reviewer
  - Supersedes or revisits: relates to [Q-007](#q-007), [Q-004](#q-004) and [D-002](#d-002)

(i-030)=
### I-030 · Idea · built (2026-12-11)

**A landing page that links each principle to the tool that provides it**

`osos/I-030` · audience: feature · The landing page explains open source open science and links each principle to the tool that provides it. For example "open source" opens the Git host. Plots show the state of the platform where a picture says more than text.

- **Idea:** The author: "better with like links to the platform in landing, like open source -> Git, etc … also maybe plots here would be nice … maybe the landing page should explain open source open science and the schools of thought defined in the paper, and how we provide it, linked to features and platforms" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** A visitor reads principles but cannot see where they are real.
- **Depends on:** [D-024](#d-024) connected layers.
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: the "doors" on the landing page (`tools/doors.py`, `assets/osos-doors.js`) and its plots (`tools/home_plots.py`); AI-made, not reviewed by a person
  - Supersedes or revisits: relates to [D-015](#d-015), [D-024](#d-024) and [I-023](#i-023)

(i-031)=
### I-031 · Idea · built (2026-12-11)

**A funded project is done only when a person has verified what was delivered**

`osos/I-031` · audience: general · A proposal answers a problem, someone funds it, the work is delivered, and a person verifies it or asks for changes. Consultation with the public stays open at every step.

- **Idea:** The author: "that's a feature of the platform, like if someone makes a proposal, someone funds it, then they deliver, it needs to be verified etc, and maybe changes requested, and always there could be the consultation process" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Funded work is often reported as done by the people who did it; nobody else tries the result.
- **Depends on:** [D-017](#d-017) every project has a proposal and measurable deliverables.
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: `deliverables.yml` per project, `tools/deliverables.py`, and Approve / Request changes on the local preview (`docs/PLAN-2026-12-11-DELIVERABLES.md`). So far the proposer, funder and verifier are the same person, and the record says so
  - Supersedes or revisits: extends [D-017](#d-017); relates to [I-013](#i-013), [I-005](#i-005) and [I-021](#i-021)

(i-032)=
### I-032 · Idea · explored (2026-12-11)

**Pay to start: a proposal waits until someone funds it, in whole or in part**

`osos/I-032` · audience: general · A proposal can wait, paused, and start when a funder pays; a funder can also pay for one small part only. The small part runs as a sub-project. A project record shows its funder.

- **Idea:** The author: "make a proposal in the project that it can be done, but pause; if I pay the cost it gets going … the project is kind of paid a little (not full, so I can start with a few samples and pay for that subproject, so you can in a project make a subproject)" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Large projects never start because nobody can pay for all of it at once.
- **Depends on:** A way to take money ([I-011](#i-011)); open finances ([D-018](#d-018)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
  - 2026-12-11 a first rule in software: a deliverable cannot be started while the project's proposal lists funders and none has pledged, committed or paid. Tested; not yet shown on a page
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: `tools/deliverables.py` (`start` reads the `funding:` list of the proposal); and by hand, once: the [human knowledge tree](projects/human-knowledge-tree/human-knowledge-tree.md) is paused and its first part is a sub-project paid by the author. Pledges are records only; no payment is processed
  - Supersedes or revisits: relates to [I-011](#i-011), [D-018](#d-018) and [D-017](#d-017)

(i-033)=
### I-033 · Idea · explored (2026-12-11)

**Start a project from inside the platform**

`osos/I-033` · audience: feature · A person starts a project on the platform itself and gets its repository, proposal and deliverables list.

- **Idea:** The author: "so where can I, like in the platform, start the project? Now for the sake of efficiency just start, but that is a feature of the platform" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Today only someone with access to the server can create a project.
- **Depends on:** Accounts ([Q-007](#q-007), [Q-013](#q-013)); the guided proposal form ([I-013](#i-013)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: partly: the page [Start a project](start-a-project.md) and a command-line tool (`tools/new_project.py`); no form on the web
  - Supersedes or revisits: relates to [I-013](#i-013) and [D-017](#d-017)

(i-034)=
### I-034 · Idea · explored (2026-12-11)

**Videos are made from a script on the platform that anyone can propose changes to**

`osos/I-034` · audience: feature · Each video is generated from a script kept as text on the platform, which anyone can read and propose changes to. The author can write the script word by word; the video is made again from the changed text.

- **Idea:** The author: "one requirement is that it is generated from specific text that is in the platform, that I or others can propose changes to (so I should be able to completely write the script word by word)" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** A video cannot be corrected like text; an error in it stays unless the source of the video is open.
- **Depends on:** A working video pipeline; a way to propose changes ([Q-013](#q-013)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: partly: scripts are files in the [video explanations](projects/video-explanations/video-explanations.md) project and the pipeline builds videos from them; proposing a change on the page is not built
  - Supersedes or revisits: relates to [D-026](#d-026) and [Q-014](#q-014)

(i-035)=
### I-035 · Idea · proposed (2026-12-11)

**Social media posts as a kind of explanation**

`osos/I-035` · audience: general · Short posts and clips made for social media are one more form an explanation can take, in several formats. Short vertical clips for Instagram and TikTok; longer videos on a YouTube-like place.

- **Idea:** The author: "so those would be social media post artifact types and should be multiple, so IG/TikTok; we want like YouTube?" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Most people will never open the site; they meet knowledge where they already are.
- **Depends on:** Videos a person has judged good enough ([D-026](#d-026)); a decision to go public.
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: saved as an idea, not built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: not implemented; going public is frozen in `docs/PLAN-2026-12-11-PROFILES-IDEAS.md`
  - Supersedes or revisits: relates to [I-018](#i-018) and [D-025](#d-025)

(i-036)=
### I-036 · Idea · explored (2026-12-11)

**Chip in: share the thinking with one person and let them add to it**

`osos/I-036` · audience: general · An invited person sees the ideas, what was explored and what was rejected, and adds ideas, problems and criticism. It must stay possible for a person to find their way: no clutter.

- **Idea:** The author: "how can I now share this to another person, so they can give me also ideas, comments, suggestions? like on creation of ideas itself, the discussions I am having, other people can also chip in the discussion, bring ideas, identify problems; good criticism and correction is the base … But also, humanly possible to navigate (not 100000x clutter), so easy to chip in and get into the platform" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** The ideas were developed by one person talking to an AI; nobody else could see them or correct them.
- **Depends on:** A safe way to write without an account ([Q-013](#q-013)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: partly: `site/chipin.yml`, `tools/chipin.py` and the say service, on the preview only (`docs/PLAN-2026-12-11-CHIP-IN.md`); replies are off (`live: false`) until the author agrees
  - Supersedes or revisits: addresses [Q-013](#q-013); relates to [I-012](#i-012) and [I-013](#i-013)

(i-037)=
### I-037 · Idea · explored (2026-12-11)

**Two places to talk: a forum and a Mastodon instance**

`osos/I-037` · audience: general · Discussion happens in a forum and on a Mastodon instance, each used for a different purpose.

- **Idea:** The author: "we can discuss somewhere, maybe a Mastodon instance or a forum (or both, but for different usages, yes)" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Ideas on the platform have no place where people talk about them.
- **Depends on:** One login for all tools (project [OSOS ideas](projects/osos-ideas/osos-ideas.md)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: compared in `docs/PLAN-2026-12-11-PROFILES-IDEAS.md`: a thread per idea in the Git host's issues was chosen for now; a forum service and Mastodon are frozen. Nothing is built
  - Supersedes or revisits: relates to [I-012](#i-012) and [I-009](#i-009)

(i-038)=
### I-038 · Idea · proposed (2026-12-10)

**Start from an idea, and build on someone else's**

`osos/I-038` · audience: feature · A person can start with only an idea, build on another person's idea, or suggest a change to it. No proposal or plan is needed first.

- **Idea:** The author: "it also should be possible to just start with an idea, and you can build upon other ideas, suggest changes" (The author, 2026-12-10; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Asking for a full proposal keeps out people who have one good thought.
- **Depends on:** Accounts or guest names ([Q-013](#q-013)); a history for every record ([I-002](#i-002)).
- **Status history:**
  - 2026-12-10 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: saved as an idea, not built
- **Links:**
  - Source: the author's instructions of 2026-12-10
  - Implemented by: not implemented; the link type between ideas exists in the map
  - Supersedes or revisits: relates to [I-013](#i-013), [I-002](#i-002) and [I-036](#i-036)

(i-039)=
### I-039 · Idea · proposed (2026-12-11)

**Choose a default now; let tests or the community change it later**

`osos/I-039` · audience: general · When a choice is unclear, pick one default now and let an A/B test or a community decision change it later. The author said this about the Farsi narration voice.

- **Idea:** The author: "for now select one, but it should be changeable later based on A/B testing or community decision" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Waiting for the perfect choice stops the work; a fixed choice by one person is not democratic.
- **Depends on:** Enough users for a test; a way to decide together ([Q-012](#q-012)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: saved as an idea, not built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: not implemented
  - Supersedes or revisits: relates to [Q-012](#q-012) and [Q-016](#q-016)

(i-040)=
### I-040 · Idea · built (2026-12-09)

**Light and dark theme, always both**

`osos/I-040` · audience: feature · Every page and tool works in a light and a dark theme.

- **Idea:** The author: "also have black and white theme always both" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Not recorded.
- **Depends on:** Not recorded.
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: the reading site, the Explorer and the workbench have both themes; not every page was checked by a person
  - Supersedes or revisits: relates to [D-015](#d-015)

(i-041)=
### I-041 · Idea · explored (2026-12-09)

**Public editing in the browser**

`osos/I-041` · audience: feature · Anyone can edit a page in the browser, as on a wiki, with every change kept in Git.

- **Idea:** The author: "yes I want public editing in browser" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Correcting a page today needs Git or an invitation.
- **Depends on:** Protection against spam and abuse; [Q-013](#q-013); verification ([Q-011](#q-011)).
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: explored, partly built
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: partly: a browser editor exists for invited people only (`editor/`); MediaWiki was tried for the wiki layer (exploration E-016). Public editing is closed
  - Supersedes or revisits: relates to [Q-002](#q-002), [Q-013](#q-013) and [D-003](#d-003)

(i-042)=
### I-042 · Idea · built (2026-12-10)

**Every task is measured: time, AI tokens and who paid**

`osos/I-042` · audience: general · Each task records the time spent, the AI tokens used and who paid, so every cost can be traced to work. AI use is shown twice: what the tokens would cost at list price, and what was really paid (a flat subscription).

- **Idea:** The author: "the idea is task: everything is measured, so finances is transparent, it cost for me, the token cost (covered by subscription etc) … we need to separate token costs using API vs using subscription (so flat rate: this is token raw cost but covered by that, so only the subscription cost)" (The author, 2026-12-10; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** A total per project does not show what each piece of work cost.
- **Depends on:** [D-018](#d-018) open finances per project.
- **Status history:**
  - 2026-12-10 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-10
  - Implemented by: `site/finances/tasks.yml`, `ai-usage.yml` and `tools/finances.py`; the hours are entered by hand and not checked by a second person
  - Supersedes or revisits: extends [D-018](#d-018)

(i-043)=
### I-043 · Idea · proposed (2026-12-11)

**A budget of AI work, spent on the projects that matter most for the goal**

`osos/I-043` · audience: general · The AI work available is a budget, spent first on the projects that matter most for the goal. Projects keep moving; none is left idle while budget remains.

- **Idea:** The author: "always keep projects moving, invest in those that matter most for our goal and spend the resources; we have these many resources (tokens) that you can spend, spend wisely for the platform" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Agents work on what is next in a list, not on what matters most.
- **Depends on:** Costs per task ([I-042](#i-042)); stated goals.
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: saved as an idea, not built
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: not implemented as a rule in software; the vision document sets token rules by hand
  - Supersedes or revisits: relates to [I-042](#i-042) and [D-018](#d-018)

(i-044)=
### I-044 · Idea · built (2026-12-09)

**A stronger AI model plans and checks before a cheaper model builds**

`osos/I-044` · audience: general · A stronger AI model analyses and reviews the plan before cheaper models do the work, and checks the result. The strongest model is kept for the highest-level work.

- **Idea:** The author: "do proper analysis with a proper good model to think and verify the small model decisions before small models do a task" (The author, 2026-12-09; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** Cheap models make confident mistakes; the cost of the mistake is higher than the cost of a check.
- **Depends on:** Not recorded.
- **Status history:**
  - 2026-12-09 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: built (AI-made, not reviewed by a person)
- **Links:**
  - Source: the author's instructions of 2026-12-09
  - Implemented by: a working practice, not software: the roles are written in `docs/VISION.md`, section 8
  - Supersedes or revisits: relates to [I-005](#i-005) and [I-022](#i-022)

(i-045)=
### I-045 · Idea · proposed (2026-12-11)

**A fair, open method to decide pay for contributions**

`osos/I-045` · audience: general · A fair, open method decides what a contribution is paid. It looks at role, deliverables, seniority and experience, and it rests on research. The rate used today is a placeholder.

- **Idea:** The author: "a placeholder like the salary doesn't need to be exact for an MVP ... this design problem of how much needs a method: research how much salary should be given for what I am doing, role, deliverables, seniority, experience ... that would need work for later, or something simple now, later better, so when others come they can work on this idea too" (The author, 2026-12-11; typos corrected. Recorded on 2026-12-11 from the author's instructions.)
- **Problem addressed:** The cost pages turn hours into money with one rate. That rate is a placeholder: a round contract figure the author gave so that costs can be counted (`site/finances/settings.yml`, `rate_basis: placeholder`). It was not derived by any method, and nothing says what another contributor would be paid.
- **Simple for now:** one flat placeholder rate for the author's time, marked as a placeholder on the finances page. No work waits on making it exact.
- **Better later (not designed):** a method that anyone can read and criticise. Questions it must answer: what is paid (time, a deliverable, or both); how role, seniority and experience count; how the country a person lives in counts; who decides and how a rate is disputed; how AI work is counted next to a person's work. Sources to study first: published open salary formulas of companies that work in the open, collective pay scales for research staff, and how open-source funding platforms pay maintainers. None of these has been read yet.
- **Depends on:** Costs per task ([I-042](#i-042)); open finances per project ([D-018](#d-018)).
- **Status history:**
  - 2026-12-11 proposed by the author
  - 2026-12-11 recorded as an idea; state judged from the repository: saved as an idea, not built. The rate is marked as a placeholder.
- **Links:**
  - Source: the author's instructions of 2026-12-11
  - Implemented by: not implemented. The placeholder is in `site/finances/settings.yml`
  - Supersedes or revisits: relates to [I-042](#i-042), [I-032](#i-032), [I-028](#i-028), [D-018](#d-018) and the open question [Q-015](#q-015)

(i-046)=
### I-046 · Idea · proposed (2023-03-30)

**Write charters and other democratic texts in the open, with every revision visible**

`osos/I-046` · audience: general · A charter or other founding text is written like open-source software: everyone can see each revision and how people worked on it.

- **Idea:** From the 2023 repository, the first of three approaches: "Open-sourcing democratic work" such as a charter, "to enhance transparency and openly showcase revisions and collaboration processes". Recorded by the AI coordinator from the repository's text.
- **Problem addressed:** People are asked to support a charter without seeing who changed what, or why. The 2023 text says open writing would raise participation and trust.
- **Depends on:** Not recorded. A public history for every text ([I-002](#i-002)).
- **Status history:**
  - 2023-03-30 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub) (date from its Git history)
  - 2026-12-11 recorded as an idea when the 2023 repository was added as project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); state judged from the repository: not implemented for a charter; OSOS keeps every page and record in Git with a visible history
- **Links:**
  - Source: the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub); nothing was copied from it
  - Implemented by: not implemented for a charter; OSOS keeps every page and record in Git with a visible history
  - Supersedes or revisits: relates to [I-008](#i-008) (a constitution in legal and plain language: I-008 is about the two forms of such a text, this idea about writing it in the open), [I-002](#i-002) and [I-015](#i-015)

(i-047)=
### I-047 · Idea · proposed (2023-03-30)

**Collect the public's questions and criticism, and answer them in one place**

`osos/I-047` · audience: general · Questions and well-reasoned criticism that people post in public are collected and answered in one open place.

- **Idea:** From the 2023 repository, the second approach: an organisation analyses public opinion on social media, takes up well-reasoned criticism written by users, and publishes questions and answers; "a systematic question-answering and discussion platform" would improve this. The first version of the paper (2023-03-23) already names a question-and-answer platform "to address the concerns of the Iranian people". The repository names users and organisations; OSOS records do not repeat names of private persons.
- **Problem addressed:** Public criticism of a political proposal is scattered over social media and gets no answer that others can find.
- **Depends on:** Not recorded. Reading public posts raises questions of consent and safety that the 2023 text does not treat.
- **Status history:**
  - 2023-03-30 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub) (date from its Git history)
  - 2026-12-11 recorded as an idea when the 2023 repository was added as project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); state judged from the repository: not implemented as proposed; OSOS has a first read-only questions-and-answers slice (project `qa`) that does not read social media
- **Links:**
  - Source: the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub); nothing was copied from it
  - Implemented by: not implemented as proposed; OSOS has a first read-only questions-and-answers slice (project `qa`) that does not read social media
  - Supersedes or revisits: relates to [I-021](#i-021) (Moshkelat starts from the problems people raise and adds matching, proposals and funding; this is its earlier, smaller form), [I-012](#i-012), [I-015](#i-015) and the project Questions and answers (`qa`)

(i-048)=
### I-048 · Idea · proposed (2023-03-30)

**A collaborative writing platform: a wiki joined with Git, with questions, discussions and Pol.is**

`osos/I-048` · audience: general · An open-source, open-science writing platform, like a wiki joined with Git, where each text has questions and discussions.

- **Idea:** From the 2023 repository, the third approach: "an open-source, open-science, democratic collaborative writing platform that systematically engages the public through Q&A and discussions"; wiki-like; people read the latest articles, plans and research, ask questions and discuss; "a merge of wiki interface with GitHub, with links to questions, and discussions with pol.is". The paper's method section is titled "Open Source Open Science Methodology" (2023-03-23). This is the earliest written form of OSOS.
- **Problem addressed:** Research and plans that concern the public are written where the public cannot read the latest version, ask, or discuss.
- **Depends on:** Not recorded in 2023.
- **Status history:**
  - 2023-03-30 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub) (date from its Git history)
  - 2026-12-11 recorded as an idea when the 2023 repository was added as project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); state judged from the repository: partly built as the OSOS platform since 2026-12 (pages in Git with history, records, an editor on trial); discussions and Pol.is are not built
- **Links:**
  - Source: the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub); nothing was copied from it
  - Implemented by: partly built as the OSOS platform since 2026-12 (pages in Git with history, records, an editor on trial); discussions and Pol.is are not built
  - Supersedes or revisits: relates to [D-004](#d-004) (platform first), [I-003](#i-003), [I-012](#i-012), [I-002](#i-002), [I-023](#i-023) and [I-049](#i-049); the OSOS platform (project `osos`) is what became of it

(i-049)=
### I-049 · Idea · proposed (2023-03-23)

**Every text at rising levels of difficulty, down to a version for children**

`osos/I-049` · audience: general · Each article is offered at rising levels of difficulty, so that anyone, children included, can understand it.

- **Idea:** From the 2023 repository: knowledge is shared "at various levels of complexity, ranging from academic publications to online articles and videos with a more accessible language", for people of any education, "including children" (paper, 2023-03-23); on the platform, "articles should be presented in increasing complexity levels for accessibility, including children" (2023-03-30).
- **Problem addressed:** Research that is open to read is still not understood by most people.
- **Depends on:** Not recorded in 2023.
- **Status history:**
  - 2023-03-23 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub) (date from its Git history)
  - 2026-12-11 recorded as an idea when the 2023 repository was added as project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); state judged from the repository: partly built: pages in audience versions and the project Levels of depth; no version for children exists
- **Links:**
  - Source: the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub); nothing was copied from it
  - Implemented by: partly built: pages in audience versions and the project Levels of depth; no version for children exists
  - Supersedes or revisits: relates to [D-001](#d-001) (interim audience levels), [D-007](#d-007), [D-022](#d-022), [I-048](#i-048) and the project Levels of depth (`levels-of-depth`), which took the idea up in 2026

(i-050)=
### I-050 · Idea · proposed (2023-03-23)

**Trial zones for new technology: relax a rule in one place for a year, measure, then decide**

`osos/I-050` · audience: general · A city tests a new technology for one year under relaxed rules, and the law changes only after the effects are known.

- **Idea:** From the 2023 repository (section "Smart Cities"): the paper describes a sandbox in Taiwan in which rules are relaxed for a one-year trial and the effects are watched, and proposes that a future Iran set up such zones fitted to its regions. The description of Taiwan's system was not checked against a source on 2026-12-11.
- **Problem addressed:** Law lags behind technology; changing the law before effects are known, or never, are both costly.
- **Depends on:** Not recorded. A government willing to do it; not something OSOS can do.
- **Status history:**
  - 2023-03-23 first proposed in the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub) (date from its Git history)
  - 2026-12-11 recorded as an idea when the 2023 repository was added as project [Digital democracy for Iran: open science research (2023)](projects/digital-democracy-iran-2023/digital-democracy-iran-2023.md); state judged from the repository: not implemented; outside what OSOS builds; kept for the history of ideas
- **Links:**
  - Source: the author's public 2023 repository os-digital-democracy-iran (the original 2023 repository on GitHub); nothing was copied from it
  - Implemented by: not implemented; outside what OSOS builds; kept for the history of ideas
  - Supersedes or revisits: relates to [I-015](#i-015) and [I-039](#i-039) (choose a default now, let tests change it later)

(i-051)=
### I-051 · Idea · proposed (2026-12-12)

**Hand decisions on OSOS from the steward to the community, by a proposal anyone can comment on**

`osos/I-051` · audience: general · Today one person, the steward, decides what OSOS accepts. This idea is to move that to the people who take part, in steps, through an open proposal.

- **Idea:** The author: his ideas go "to the OSOS platform (for now; later, community control)" (relayed by the coordinator, 2026-12-12; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). Written out by an AI as a first sketch: (1) now, the steward decides after a ten-day last call and writes the reason ([D-040](#d-040)); (2) when a small number of people have each had several contributions accepted, decisions go by consent: the proposal passes unless someone gives a reasoned objection during the last call, and the steward only breaks a tie; (3) later, the contributors choose a small group to decide, with a limit on how many may come from one organisation, and a written way to change the rule itself.
- **Problem addressed:** [Q-012](#q-012): who decides how the platform is run once people other than the author take part.
- **Coordinator's notes:** the numbers for step 2 are not set and must not be set by counting pen names, which one person can multiply ([Q-018](#q-018)). Python's and Rust's texts are the models read (topic [from one person deciding to a community deciding](projects/osos/research/steward-to-community-governance.yml)). Saved as an idea; nothing is built and no proposal is drafted yet.
- **Depends on:** accounts or another way to know that two contributors are two people; a code of conduct; more than one person.
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: addresses [Q-012](#q-012); relates to [I-008](#i-008) (a constitution), [I-039](#i-039) (choose a default now, let the community change it later) and [D-040](#d-040)

### I-052 · Idea · proposed (2026-12-12)

**A collaboration measure for every person: how much each one contributed, shown on their profile**

`osos/I-052` · audience: general · Each person who works on something gets a visible measure of how much they contributed. It belongs with money, credit and deliverables under measurement, the part of open science about showing value in new ways.

- **Idea:** The author: money, credit and deliverables belong to measurement, together with a collaboration measure, so that each person who collaborates can see how much they contributed (the author's instructions of 2026-12-12, put into plain English).
- **Problem addressed:** today credit is a name on a paper; the work behind it, and who did which part, is not visible.
- **Coordinator's notes:** open questions to settle before building. A single number invites gaming and ranking, and the People design (D-029) rules out rankings and badges; a role-based record of who did what (in the style of the CRediT contributor roles) may serve better than one score. Pen names can be multiplied ([Q-018](#q-018)), so any count needs a way to know two contributors are two people. Saved as an idea; nothing is built.
- **Depends on:** contributions recorded per person (the contribution trail, D-035 to D-040).
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-045](#i-045) (how people are paid) and [I-051](#i-051) (community decisions)

### I-053 · Idea · proposed (2026-12-12)

**Historical scientists on the platform: a profile for each, with their ideas, placed in the tree of knowledge**

`osos/I-053` · audience: general · Imagine the platform with the scientists of the past already on it: each has a profile with their ideas, linked to the topics in the tree of knowledge that their work built.

- **Idea:** The author: imagine the platform with all the scientists of history on it, each with a profile and their ideas, which you can also see in the tree of knowledge (the author's instructions of 2026-12-12, put into plain English).
- **Problem addressed:** knowledge is shown without the people and the history behind it; the tree of science through time ([I-017](#i-017)) needs people in it.
- **Idea, refined (2026-12-13):** The author: an idea does not belong to a person; a person recorded or proposed it first. Picture the People pages holding all the scientists, such as Ibn Sina, al-Khwarizmi, Newton and Einstein, each shown as having proposed their ideas (put into plain English). So an idea links to people by "first proposed by" or "first recorded by", never by "owned by"; this holds for today's members too, the author included.
- **Coordinator's notes:** profiles of historical people would be marked as written by others from sources, not by the person; every claim needs a source. "First" is often disputed or shared (two people at once, or an earlier source found later), so the link should allow several people, each with a source, and say "disputed" when the sources disagree. Today's profile page lists ideas as the author's own; under this rule the wording would become "ideas first recorded by the author". Saved as an idea; nothing is built.
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
  - 2026-12-13 refined: ideas are not owned; people are linked as the first to propose or record them (AI draft; not confirmed by a person)
  - 2026-12-16 refined: start with a few people, such as Einstein, Bernays and the people who brought the idea of open science, and show them in the flow of history: pick a year, such as 1400, and see which scientists brought what and how humanity's science moved on, told as a story in the manner of a good science video channel. Kept at the end of the queue (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-017](#i-017) (a tree of science through time)

(i-054)=
### I-054 · Idea · proposed (2026-12-12)

**From the study to papers and proposals**

`osos/I-054` · audience: general · The Woman Life Freedom study is split into papers that can each be published, and every item of its future work becomes an idea or a proposal on the platform, with deliverables and a cost.

- **Idea:** The author: for the paper, things need to change: the video and everything else. The study should be split into papers, with ideas and proposals for future work (the author's instructions of 2026-12-12, put into plain English).
- **Problem addressed:** A single long report makes individual findings hard to check. Separate papers and proposals let readers review the evidence and fund or continue the work.
- **Coordinator's notes:** the first step the author named is the videos that explain the basics ([I-019](#i-019)). How to split the study is not decided; the method changes the author listed come first, and findings must be re-run before a paper claims them. Saved as an idea; nothing is built.
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-019](#i-019) (the explaining videos) and [D-033](#d-033) (the research project page)

(i-055)=
### I-055 · Idea · proposed (2026-12-12)

**Our own Farsi voice: an open recording, then a model trained on it**

`osos/I-055` · audience: general · None of the Farsi voices tested sounds good enough, so OSOS records one consenting Farsi narrator, publishes the recordings as an open dataset, and fine-tunes an open voice model on them.

- **Idea:** The author: none of the Farsi voices is good; maybe we need to make our own model (the author's instructions of 2026-12-12, put into plain English).
- **Problem addressed:** the Farsi videos sound flat; the audience includes people who only understand spoken Farsi.
- **Coordinator's notes:** training from nothing is not needed: fine-tuning an existing model is reported to work with about 30 minutes to 4 hours of clean speech from one person for StyleTTS2 (a blog report), and about 10 hours were used for F5-TTS in a new language (one paper). The narrator signs a release under the site's licence and chooses whether to be named. Paid voices have not been heard yet and are cheaper to try first. Saved as an idea; nothing is built.
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to the project [Farsi video explanations](projects/video-explanations-farsi/video-explanations-farsi.md)

(i-059)=
### I-059 · Idea · proposed (2026-12-16)

**Every paper comes with a video and other artefacts, so each reader finds the form that suits them**

`osos/I-059` · audience: general · A paper on OSOS is published with a narrated video, a plain version, a detailed version and its other artefacts (data, code, slides, figures), as one way towards personalized learning.

- **Idea:** The author: the vision is personalized learning; the implementation for now is a layman and a detailed level, and each paper should have a video and different artefacts (the author's instructions of 2026-12-16, put into plain English).
- **Problem addressed:** a paper alone reaches only readers who can read papers.
- **Coordinator's notes:** the WLF study already has a plain overview, a method page, a video and its checks, so it is the first test. A video per paper costs time; reusing good public videos (I-058) and the narrated-slides pipeline keep it cheap. Saved as an idea; nothing new is built.
- **Status history:**
  - 2026-12-16 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented as a rule; the WLF study is a first example
  - Supersedes or revisits: relates to [I-049](#i-049) (rising levels of difficulty) and [I-058](#i-058) (existing videos)

(i-058)=
### I-058 · Idea · proposed (2026-12-16)

**Use good educational videos that already exist, topic by topic, instead of making every video ourselves**

`osos/I-058` · audience: general · For many topics an excellent public video already exists, from channels such as Veritasium; OSOS can point learners to them, embedded with their own player and credited, and make its own videos only where none is good enough or none exists in Farsi.

- **Idea:** The author: we need to bring in educational content that is already good; for different topics there should already be a good public video, so use that (the author's instructions of 2026-12-16, put into plain English).
- **Problem addressed:** making every video ourselves is slow; Education (a place where anyone can learn about anything) needs material for many topics now.
- **Coordinator's notes:** embed with the creator's player and a link back; do not download, cut or re-voice a video unless its licence allows it (for example Creative Commons). A video without Farsi captions does not reach Farsi learners; Farsi captions or our own Farsi version may still be needed. Each embedded video should say who made it and what it gets right or leaves out, like any source. Kept at the end of the queue; nothing is built.
- **Status history:**
  - 2026-12-16 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-053](#i-053) (scientists of the past, in the flow of history) and [I-019](#i-019) (the propaganda series)

(i-057)=
### I-057 · Idea · proposed (2026-12-16)

**Learn the errors in your own thinking: fallacies, cognitive biases and critical thinking, as the defence against propaganda**

`osos/I-057` · audience: general · Propaganda works through errors in human thinking, so OSOS teaches people to spot those errors in their own thinking, with examples from real propaganda such as the Woman Life Freedom case, in Farsi and English.

- **Idea:** The author: propaganda is a bug in democracy; dictatorships and fascist states use it, with brainwashing and manipulation, to control people. Human thinking has errors unless we practise critical thinking, most people have not, and those who want to control people have no reason to teach it. So people should learn about fallacies and cognitive errors, their own included (the author's instructions of 2026-12-16, put into plain English).
- **Problem addressed:** the problem "Propaganda: a bug in democracy" on the problems page.
- **Coordinator's notes:** the author said critical thinking is not in the Islamic Republic's curriculum. Iran's middle schools do have a course called Thinking and Lifestyle, and Iranian textbook studies find critical thinking taught unevenly (search of 2026-12-16; not read in full), so the problem page lists this as not yet known rather than as a fact. Which ways of teaching critical thinking protect against propaganda, and for how long, needs a literature review before a course is designed. Part 2 of the propaganda video series (the mind's shortcuts) is a first piece. Saved as an idea; nothing is built.
- **Status history:**
  - 2026-12-16 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-019](#i-019) (the propaganda series)

(i-056)=
### I-056 · Idea · proposed (2026-12-12)

**Profiles on the open social web (a small ActivityPub server)**

`osos/I-056` · audience: general · People's profiles, with their ideas, could live on an OSOS server that speaks ActivityPub, the protocol behind Mastodon, so anyone on Mastodon can follow a researcher's ideas and reply.

- **Idea:** The author: maybe People could be a Mastodon server, where my profile has my ideas (the author's instructions of 2026-12-12, put into plain English).
- **Problem addressed:** profiles and discussion on OSOS reach only people who visit the site; researchers already talk on the open social web.
- **Coordinator's notes:** a full Mastodon server runs several services with a database and a cache and is heavy to host and moderate. A one-binary server such as GoToSocial uses about 100 to 250 MB of memory for a single user and suits about 1 to 30 users on SQLite (its documentation, https://docs.gotosocial.org/en/latest/getting_started/). Open questions: moderation, legal duties of running a social server, the rule that live writing is not served from a home connection (D-038), and the safety of people in Iran whose posts federate to other servers. A first step could be one-way: each OSOS profile publishes its ideas as a feed others can follow, with no accounts or replies on our side. Saved as an idea; nothing is built.
- **Status history:**
  - 2026-12-12 recorded as an idea from the author's direction (AI draft; not confirmed by a person)
- **Links:**
  - Implemented by: not implemented; saved as an idea
  - Supersedes or revisits: relates to [I-052](#i-052) (collaboration measure) and [I-053](#i-053) (profiles of historical scientists)

(d-001)=
### D-001 · Decision · accepted (2026-12-09)

**Interim audience levels**

`osos/D-001` · audience: general · One difficulty scale anchored to published frameworks; test-reader profiles check it. Interim; not validated. Revised by [D-011](#d-011).

- **Decision:** Audience levels follow one difficulty axis anchored to OECD PIAAC adult literacy levels and ISO 24495-1 plain language. A small set of test-reader profiles is used to check the levels. They are not separate versions.
- **Context:** The first five levels were arbitrary, and the author asked for a method ([Q-001](#q-001)).
- **Options considered:**
  - Keep the five levels (no tech background, age 10, teenager, adult, expert). Against: the author called them arbitrary. For: they already existed.
  - A simple scale from easy to expert, with a researcher level. Suggested by the author in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md). For and against: Not recorded.
  - One axis anchored to PIAAC and ISO 24495-1, validated with test readers (chosen). For: based on population studies and a standard. Against: Iran is not in PIAAC, so Farsi calibration is deferred; readability formulas are weak for Farsi; readers have not yet tested it.
  - Persona segments from audience research (four science audiences). Used only to validate, not as versions. Why not as versions: Not recorded.
- **Reasons:**
  - **D-001/C1** PIAAC describes what adult readers at each proficiency level can do, from an international survey of adult reading skills. Evidence: [PIAAC measures (NCES)](https://nces.ed.gov/surveys/piaac/measure.asp) (not yet verified by a person). Counter-claims: Iran did not take part in PIAAC. Addressed: Farsi calibration is deferred; the Farsi levels follow the English ones for now.
  - **D-001/C2** Plain language means readers can find what they need, understand it and use it. Evidence: [ISO 24495-1:2023](https://www.iso.org/standard/78907.html) (not yet verified by a person). Counter-claims: none recorded.
  - **D-001/C3** Readability formulas are only warning signals, and a weak guide for Farsi. Evidence: [arXiv 1810.06639](https://arxiv.org/abs/1810.06639) (Persian readability work; not yet verified by a person). Counter-claims: none recorded.
  - **D-001/C4** Test-reader profiles should validate the levels, not be separate versions of the text. Evidence: Four audience segments from research on how the public relates to science: [four science audiences, University of Zurich](https://www.ikmz.uzh.ch/en/research/divisions/science-crisis-and-risk-communication/news/new-publication-four-audiences.html) (not yet verified by a person). Counter-claims: none recorded.
  - **D-001/C5** The first five levels were chosen by feel and were arbitrary. Evidence: The author: "This was arbitrary" ([prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)). Counter-claims: none recorded.
- **How it was decided:** the AI planner (claude-opus-5-5) proposed it as an interim decision on 2026-12-09T17:00:15 after the author asked for a method. an AI worker (claude-sonnet-5-5) wrote it onto the site (prompt 25). Whether the author approved the scheme: Not recorded. Validation (5 readers per level per language) has not been done.
- **Consequences:** Pages follow the levels method. Farsi calibration waits. A person must review the AI drafts of each level. [D-011](#d-011) later turns the levels from tabs into writing rules.
- **The levels:**
  - Source of truth: `levels.yml` in the site folder. A check script compares it with the explainer tabs and the Learn view on every build.
  - **Easy:** PIAAC levels 1 to 2 and ISO 24495-1 plain language. About 15 words per sentence, everyday words, terms shown by example, at most 300 words. A children variant (about age 10) follows the same rules with child-friendly examples.
  - **Standard:** PIAAC level 3. Newspaper style, terms defined, at most 600 words.
  - **Informed:** PIAAC levels 4 to 5. An educated reader who is not a specialist: how things work, limits, numbers with their uncertainty.
  - **Expert:** methods, citations and caveats.
  - **Research:** not a text but the paper, method, data and code, so a reader can check or reproduce the work.
  - An explainer has at most four text levels (easy, standard, informed, expert), plus the children variant of easy where it helps.
- **Test readers, not versions:**
  - P1 older adult with low literacy and low digital skills · P2 child, 10 to 12 · P3 digitally native teenager · P4 passive-supporter adult · P5 critically interested adult · P6 researcher from a neighbouring field · P7 expert.
  - They validate the levels. They are not separate versions of the text.
- **Validation plan (not done yet):**
  - Five readers per level, per language.
  - Each reader does four find, understand and use tasks: find a fact, say what it means in their own words, use it to answer a question.
  - A level passes when at least 80% of readers get 3 of 4 tasks right.
  - Readers give consent first. No personal data is collected. Testing with children is deferred.
- **Limits:**
  - Iran did not take part in PIAAC, so there is no local reference for Farsi. Calibration is deferred.
  - An AI model drafts every level and a person must review it. Most pages still wait for that review ([AI provenance](provenance.md)).
  - The method is a decision, not a result.
- **Status history:**
  - 2026-12-09 accepted as interim
  - 2026-12-09 revised by [D-011](#d-011) (accepted for the next build)
- **Links:**
  - Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md); [author's instructions](/provenance/direction.md) (2026-12-09T17:03:14) (UX priority); [prompt 25-w1-navigation-decisions-levels: W1: navigation, decisions, levels](/provenance/prompts/25-w1-navigation-decisions-levels.md)
  - Implemented by: [commits mentioning D-001](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-001); [0654231](https://ososcience.duckdns.org/git/osos/osos/commit/0654231)
  - Pages affected: [how it works](how-it-works.md), [OSOS explainer](projects/osos/osos-explainer.md)
  - Supersedes or revisits: answers [Q-001](#q-001); revisits [D-007](#d-007); revised by [D-011](#d-011)

(d-002)=
### D-002 · Decision · accepted (2026-12-09)

**Comments live inside the writing editor**

`osos/D-002` · audience: feature · Reviewers comment where they read the draft, not in a separate tool.

- **Decision:** Comments and suggestions on a paper are made inside the collaborative writing editor.
- **Context:** The author first wondered whether comments could work like GitHub comments.
- **Options considered:**
  - Comments like GitHub comments. The author's first idea: "Comments i feel like can be like github comments? IDK" ([author's instructions](/provenance/direction.md) (2026-12-09T12:33:18)). Against: not recorded beyond the author's later correction.
  - Comments inside the collaborative writing platform (chosen).
- **Reasons:**
  - **D-002/C1** Reviewers should comment where they read and edit the draft. Evidence: The author: "no the comments should be in the collaborative writing platform" ([author's instructions](/provenance/direction.md) (2026-12-09T12:35:29)). Counter-claims: The author's own first idea was GitHub-style comments (12:33:18). Addressed: the author corrected it two minutes later.
- **How it was decided:** The author decided in conversation on 2026-12-09T12:35:29, correcting an AI answer that is not saved in the record. No process beyond that.
- **Consequences:** The editor must support comments and suggestions. This is a main test in the editor comparison ([Q-002](#q-002)); Overleaf Community Edition lacks them.
- **Status history:**
  - 2026-12-09T12:35:29 decided
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:35:29); [process log](projects/osos/osos-process-log.md)
  - Implemented by: [commits mentioning D-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-002)
  - Pages affected: [how it works](how-it-works.md), [contribute](contribute.md)
  - Supersedes or revisits: none

(d-003)=
### D-003 · Decision · accepted (2026-12-09)

**No GitHub account needed to take part (email or ORCID planned)**

`osos/D-003` · audience: feature · Reviewers sign in with email or ORCID, never GitHub.

- **Decision:** People can review and take part without a GitHub account. Email or ORCID sign-in is planned.
- **Context:** The platform is public and built on Git. Most Git tools assume a GitHub account.
- **Options considered:**
  - Require a GitHub account. Against: the author does not want it: "i dont want others to need github account" ([author's instructions](/provenance/direction.md) (2026-12-09T12:34:28)).
  - Log in with GitHub. The author was unsure: "or perhaps just logging with github? idk".
  - Email or ORCID sign-in (chosen, as written in the [process log](projects/osos/osos-process-log.md)). Who proposed it: Not recorded.
- **Reasons:**
  - **D-003/C1** Requiring a GitHub account would keep reviewers out. Evidence: The author: "i dont want others to need github account" ([author's instructions](/provenance/direction.md) (2026-12-09T12:34:28)). Counter-claims: Logging in with GitHub was floated ("or perhaps just logging with github? idk"). Addressed: email or ORCID sign-in was planned instead; why is Not recorded.
- **How it was decided:** The author decided on 2026-12-09T12:34:28. The email and ORCID wording comes from the [process log](projects/osos/osos-process-log.md).
- **Consequences:** A self-hosted Git forge ([Forgejo](https://forgejo.org), [prompt 08](/provenance/prompts/08-git-repo-and-forgejo-for-transparency.md)) gives sign-in without GitHub. ORCID needs an API client ID once the editor is hosted ([Q-006](#q-006)). Git host registration is separate from open OSOS sign-up ([Q-013](#q-013)).
- **Status history:**
  - 2026-12-09T12:34:28 decided
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:34:28); [process log](projects/osos/osos-process-log.md)
  - Implemented by: [commits mentioning D-003](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-003)
  - Pages affected: [contribute](contribute.md), [how it works](how-it-works.md)
  - Supersedes or revisits: none

(d-004)=
### D-004 · Decision · accepted (2026-12-09)

**Platform first; project #0 is OSOS itself**

`osos/D-004` · audience: general · The platform comes before any single research project, and it is a project too. Numbering superseded by [D-014](#d-014).

- **Decision:** OSOS starts as a neutral open source, open science platform built from existing tools. The platform itself is the first project.
- **Context:** The earlier idea (Openroot) was political. The first research project is a propaganda analysis ([wlf-propaganda](#project-wlf)).
- **Options considered:**
  - Start directly with the political project. Against: the author: "instead of directly making it political, we can start with as open source open science platform?" ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)).
  - Platform first (chosen). For: it can be shared with a supervisor and other academics, who can then become authors or reviewers; it reuses current tools ("not reinvent the wheel").
- **Reasons:**
  - **D-004/C1** Starting with a political project would narrow the platform. Evidence: The author: "instead of directly making it political, we can start with as open source open science platform?" ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)). Counter-claims: none recorded.
  - **D-004/C2** A neutral platform can be shared early with a supervisor and other academics, who can then author or review. Evidence: The author, same message: "first stage when that is run, i can share with my supervisor, and other academics". Counter-claims: none recorded.
  - **D-004/C3** Existing tools should be used, not reinvented. Evidence: The author: "basic idea is to use current tools and not reinvent the wheel" (same message). Counter-claims: none recorded.
- **How it was decided:** The author decided in conversation on 2026-12-09, in three messages (12:30:51, 12:33:18, 12:35:09). No analysis step is recorded.
- **Consequences:** The home page is the platform, not a project. Project pages hang under it. The numbering "project #0, #1" was later replaced ([D-014](#d-014)).
- **Status history:**
  - 2026-12-09 decided
  - 2026-12-09 numbering superseded by [D-014](#d-014) (accepted for the next build)
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:30:51), [author's instructions](/provenance/direction.md) (2026-12-09T12:33:18)
  - Implemented by: [commits mentioning D-004](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-004); [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)
  - Pages affected: [projects](projects.md), [OSOS overview](projects/osos/osos-overview.md)
  - Supersedes or revisits: revisited by [D-014](#d-014)

(d-007)=
### D-007 · Decision · accepted (2026-12-09)

**Levels × artifacts grid replaces the six layers**

`osos/D-007` · audience: general · An idea is a grid of how deep (level) and what form (artifact). Revisited by [D-001](#d-001), [D-011](#d-011).

- **Decision:** An idea is a grid of independent axes: level of knowledge, artifact (summary, explainer, image, video, paper, method, data, code, reviews), and language as a setting. Transparency is not a layer.
- **Context:** The first model had six layers that mixed levels of knowledge with artifact types.
- **Options considered:**
  - Six layers, starting with a one-liner. Against: the author: "the idea one liner? doesnt makes sense, like different artifacts and LEVELS OF KNOWLEDGE" ([author's instructions](/provenance/direction.md) (2026-12-09T13:28:44)).
  - Levels × artifacts grid (chosen). For: the two things are independent and a missing cell shows where help is needed ([prompt 09-followup-7: Replace six layers with levels × artifacts model](/provenance/prompts/09-followup-7.md)).
- **Reasons:**
  - **D-007/C1** The six layers mixed levels of knowledge with artifact types, so they cannot be one scale. Evidence: [prompt 09-followup-7: Replace six layers with levels × artifacts model](/provenance/prompts/09-followup-7.md). Counter-claims: none recorded.
  - **D-007/C2** A one-liner is not a level of knowledge. Evidence: The author: "the idea one liner? doesnt makes sense" ([author's instructions](/provenance/direction.md) (2026-12-09T13:28:44)). Counter-claims: none recorded.
  - **D-007/C3** Readers want both depth and form. Evidence: The author: "different levels of explanations, plus different artifacts (images, videos etc)" ([author's instructions](/provenance/direction.md) (2026-12-09T13:08:21)). Counter-claims: none recorded.
- **How it was decided:** The author decided in conversation; the prompt calls it "User decision (supersedes the six layers model)" ([prompt 09-followup-7: Replace six layers with levels × artifacts model](/provenance/prompts/09-followup-7.md)). An AI worker (claude-sonnet-5-5) wrote the grid into the site.
- **Consequences:** Every project page shows a grid of levels and artifacts. The scale of levels was later questioned ([Q-001](#q-001), [D-001](#d-001)) and the tabs are being retired ([D-011](#d-011)).
- **Status history:**
  - 2026-12-09T13:25:18 decided (13:29 prompt)
  - 2026-12-09 revisited by [Q-001](#q-001) and [D-001](#d-001)
  - 2026-12-09 levels as tabs retired by [D-011](#d-011) (accepted for the next build)
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:25:18); [prompt 09-followup-7: Replace six layers with levels × artifacts model](/provenance/prompts/09-followup-7.md)
  - Implemented by: [commits mentioning D-007](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-007); [3cb9fc5](https://ososcience.duckdns.org/git/osos/osos/commit/3cb9fc5)
  - Pages affected: [how it works](how-it-works.md), [projects](projects.md)
  - Supersedes or revisits: revisited by [Q-001](#q-001), [D-001](#d-001); see [D-011](#d-011)

(d-011)=
### D-011 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Retire the level-tab explainers and the Learn view**

`osos/D-011` · audience: feature · No level choice before reading. Levels become writing rules. Revises [D-001](#d-001); fixes [P-004](#p-004).

- **Decision:** The level-tab explainers and the separate Learn view are retired. Each page has one plain version first, with "go deeper" links. Audience levels stay as writing rules, not tabs.
- **Context:** Readers had to choose a level before reading, and the Learn view was a second app ([P-004](#p-004)).
- **Options considered:**
  - Keep the tabs and the Learn view. Against: bad UX ([P-004](#p-004)); two navigation systems.
  - Retire them; one plain version first, then deeper (chosen). Other options the author or planner weighed: Not recorded.
- **Reasons:**
  - **D-011/C1** Choosing a level before reading gives the reader no value yet. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9, rule 2; [P-004](#p-004). Counter-claims: none recorded.
  - **D-011/C2** One navigation system is better than a second app. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9, rule 6. Nielsen's usability heuristics are named there as background (not yet verified). Counter-claims: none recorded.
  - **D-011/C3** Levels still guide the writing. Evidence: [D-001](#d-001): levels method kept as writing rules. Counter-claims: none recorded.
- **How it was decided:** The author asked for it in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). the AI planner (claude-opus-5-5) wrote it into the design document (commit [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc); marked as not yet reviewed by a person).
- **Consequences:** Tab-based explainer pages and the Learn view are removed. Pages are rewritten as one plain version. Existing Farsi translations of the tabs fall out of date (see [D-021](#d-021)).
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 8
  - Implemented by: partly implemented in commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88)
  - Pages affected: [OSOS explainer](projects/osos/osos-explainer.md), [how audience levels are chosen](#d-001), Learn view
  - Supersedes or revisits: revises [D-001](#d-001); addresses [P-004](#p-004)

(d-012)=
### D-012 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Images only when they enhance learning**

`osos/D-012` · audience: general · An image must show a relation, process or data better than text.

- **Decision:** An image is used only if it shows a relation, process or data better than text. Its caption says what it teaches, it does not restate nearby text, and it has alt text.
- **Context:** The pages carry many generated images, with no rule for when one helps ([prompt 06](/provenance/prompts/06-osos-images-share-cards-video.md)).
- **Options considered:**
  - Illustrate pages freely. Against: not recorded in the author's words.
  - Images only when they teach (chosen). Evidence: Mayer's coherence principle (extra material hurts learning). Named in the design document and not yet verified.
- **Reasons:**
  - **D-012/C1** An image helps only if it shows a relation, process or data better than text. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9, rule 4. Background: Mayer's multimedia principles (not yet verified). Counter-claims: none recorded.
- **How it was decided:** Written by the AI planner (claude-opus-5-5) in the design document from the author's evening instructions (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))). The detailed words of the author on images: Not recorded.
- **Consequences:** Images that only decorate are removed. Every kept image gets a teaching caption and alt text.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9
  - Implemented by: partly implemented in commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88)
  - Pages affected: every page with images
  - Supersedes or revisits: none

(d-013)=
### D-013 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Idea map from a graph file in Git**

`osos/D-013` · audience: feature · One graph file with typed links, drawn as static SVG.

- **Decision:** The idea map is built from one graph file in Git. Links are typed (`depends-on`, `supports`, `part-of`, `addresses`, `answers`, `supersedes`, `relates-to`). It is drawn as clickable static SVG, validated at build time. A text list carries the same links.
- **Context:** Records and projects connect, and a flat list does not show how ([I-010](#i-010)).
- **Options considered:**
  - A hand-drawn map. Against: it falls out of date.
  - Records and links in Git, drawn by Graphviz (chosen). For: validated at build; every node is a link; colour plus a text label for status. Other tools: Not recorded.
- **Reasons:**
  - **D-013/C1** A graph file validated at build time cannot have dangling or illegal links. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 5. Counter-claims: none recorded.
  - **D-013/C2** At scale there is no single map; each page shows its neighbourhood. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 5 and principle 5. Counter-claims: none recorded.
- **How it was decided:** The author asked for an idea map ([I-010](#i-010), the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))). the AI planner (claude-opus-5-5) designed it.
- **Consequences:** Every record needs a node. The build fails on dangling links.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
  - 2026-12-09 partly implemented (idea map built from `site/map/graph.yml`; commit [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a))
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 5
  - Implemented by: partly: the idea map (graph file, validation, SVG views, landing graph, MCP tools) in commit [73dcb6a](https://ososcience.duckdns.org/git/osos/osos/commit/73dcb6a); per-page neighbourhoods are not done yet
  - Pages affected: idea map (planned)
  - Supersedes or revisits: designs [I-010](#i-010)

(d-014)=
### D-014 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Projects are peers with typed relations and stable slugs**

`osos/D-014` · audience: general · No numbers, no tree. Works for a million ideas. Supersedes the numbering of [D-004](#d-004).

- **Decision:** Projects are peers linked by typed relations (`depends-on`, `supports`, `part-of`, `relates-to`). They have stable readable slugs and no numbers. A project is nested only when it cannot exist outside its parent.
- **Context:** Projects were named "project #0" and "project #1", and the sidebar did not make sense ([P-006](#p-006)).
- **Options considered:**
  - Numbered projects in a tree (the current "project #0, #1"). Against: no global numbering is possible at scale; a tree hides how projects relate.
  - Peers with typed relations and slugs (chosen). For: scales; the slug never changes even if the title does.
- **Reasons:**
  - **D-014/C1** Global numbering and lists that only work when short do not scale to a million ideas. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 2, principle 5. Counter-claims: none recorded.
  - **D-014/C2** Most projects are peers, so typed relations describe them better than a tree. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3. Counter-claims: none recorded.
- **How it was decided:** The author asked for it in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). the AI planner (claude-opus-5-5) wrote the rule into the design document (commit [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc)). It supersedes the project numbering that [D-004](#d-004) introduced.
- **Consequences:** Projects have slugs: `osos`, `wlf-propaganda`, `explaining-propaganda`, `collaborative-editor`, `video-explanations`. Record IDs are scoped to a project (`osos/D-014`).
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3
  - Implemented by: not implemented yet
  - Pages affected: [projects](projects.md), sidebar
  - Supersedes or revisits: supersedes the project numbering in [D-004](#d-004); addresses [P-006](#p-006)

(d-015)=
### D-015 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Navigation and three views: read, source and history, paper**

`osos/D-015` · audience: feature · One navigation system, two clicks to anything important.

- **Decision:** Every page links to three views: read (the wiki-style site), source and history (the Git repository) and paper (citations, PDF, versions, "cite this version"). The header is Basics, Projects, Idea map, Status, Decisions, About, Source code. Any paper, the records, the idea map, the status page and every project is at most two clicks from the home page.
- **Context:** The author wanted findability: "IF I WANT TO FIND THE PAPER IT SHOULD BE EASY, IF I WANT TO FIND THE IDEA, OR DECISION ABOUT THINGS SHOULD BE EASY, NAVIGATION SHOULD BE EASY" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). See [P-006](#p-006).
- **Options considered:**
  - Keep the current mix of sidebar, tabs and the Learn view. Against: [P-004](#p-004), [P-006](#p-006).
  - One navigation with three views of the same content (chosen). For: readers, coders and academics each get a route. Other options: Not recorded.
- **Reasons:**
  - **D-015/C1** Finding a paper, an idea or a decision must be easy. Evidence: The author: "navigation should be easy" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). Counter-claims: none recorded.
  - **D-015/C2** Two clicks to anything important can be tested automatically. Evidence: `tools/click-test.py`, commit [0654231](https://ososcience.duckdns.org/git/osos/osos/commit/0654231). Counter-claims: none recorded.
- **How it was decided:** The author gave the findability instruction ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). the AI planner (claude-opus-5-5) proposed the structure in the design document.
- **Consequences:** Navigation is rebuilt. The click test must stay at zero broken links.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:03:14); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 7
  - Implemented by: not implemented yet
  - Pages affected: every page
  - Supersedes or revisits: addresses [P-006](#p-006)

(d-016)=
### D-016 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Technical records are scoped to their project**

`osos/D-016` · audience: general · Engineering records appear only in their project's engineering section.

- **Decision:** Each record has an audience, general or technical. Technical records appear only inside their project's engineering section and never site-wide. Record IDs are scoped, such as `osos/D-016`.
- **Context:** This page mixed general records with technical ones such as editor and localization choices.
- **Options considered:**
  - Keep one flat list. Against: general readers meet technical detail first.
  - Scope records to projects, with an audience label (chosen).
- **Reasons:**
  - **D-016/C1** General readers should not meet technical records first. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 4. Further reasons: Not recorded. Counter-claims: none recorded.
- **How it was decided:** Written by the AI planner (claude-opus-5-5) in the design document. This page applies it.
- **Consequences:** This page is grouped by project and audience. Existing IDs keep their anchors and are read as `osos/D-001`.
- **Status history:**
  - 2026-12-09 accepted for the next build; applied to this page in the same build
- **Links:**
  - Source: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 4
  - Implemented by: this page
  - Pages affected: [this page](decisions.md)
  - Supersedes or revisits: none

(d-017)=
### D-017 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Every project has its own Git repository, proposal and measurable deliverables**

`osos/D-017` · audience: general · No project exists without a repository, a proposal and deliverables with a measure and a due date.

- **Decision:** Every project has its own Git repository `osos/<slug>`. Its page has Proposal, Deliverables (each with a measure, a due date and a status), Status, Repository, Related projects and Finances.
- **Context:** Only the platform and the first research project had repositories ([D-006](#d-006)). The author wanted all schools of open science to be actionable and measurable.
- **Options considered:**
  - Repositories only for some projects. Against: transparency stops there.
  - A repository and measurable deliverables for every project (chosen).
- **Reasons:**
  - **D-017/C1** Deliverables must be measurable to be actionable. Evidence: The author: "deliverables and actionable, so measurable" ([author's instructions](/provenance/direction.md) (2026-12-09T17:07:10)). Counter-claims: none recorded.
  - **D-017/C2** Every project needs its own history. Evidence: [D-006](#d-006). Counter-claims: none recorded.
- **How it was decided:** The author asked for it ([author's instructions](/provenance/direction.md) (2026-12-09T17:07:10) and the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))). the AI planner (claude-opus-5-5) wrote it into the design document.
- **Consequences:** Software projects such as the editor also get repositories. New projects need a proposal.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:07:10); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3
  - Implemented by: not implemented yet
  - Pages affected: [projects](projects.md), [start a project](start-a-project.md)
  - Supersedes or revisits: extends [D-006](#d-006)

(d-018)=
### D-018 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Open finances per project**

`osos/D-018` · audience: general · Every cost is public per project: a ledger in Git, time at a stated rate, a shared-cost rule, and privacy limits.

- **Decision:** All costs are public, per project and in total. A ledger in Git records date, project, category, description, amount, currency, funder, cash or in-kind, allocation basis and evidence reference. Time is hours times the author's stated rate and is labelled in-kind. Shared costs are split monthly by hours logged. Receipts, addresses, account numbers and other personal data are never published.
- **Context:** The author funds the projects. The Measurement school of open science asks for new ways to show value. Radical transparency covers "drafts, reviews, decisions, money, AI use" ([prompt 09-followup-5](/provenance/prompts/09-followup-5.md)).
- **Options considered:**
  - Keep finances private. Against: transparency.
  - Publish totals only. Not recorded.
  - A public ledger in Git (chosen). Later: an outside fiscal host ([I-011](#i-011)).
- **Reasons:**
  - **D-018/C1** All costs should be public, per project and in total. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10 and the transparency principle (principle 2). Counter-claims: none recorded.
  - **D-018/C2** Shared costs are split by hours logged per project. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10. Counter-claims: Whether this is fair is open ([Q-015](#q-015)).
  - **D-018/C3** Receipts, addresses, account numbers and other personal data are never published. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10. Counter-claims: none recorded.
- **How it was decided:** The author asked for open finances in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). the AI planner (claude-opus-5-5) wrote the rules into the design document. The privacy gate is extended to block the listed patterns and is never weakened.
- **Consequences:** A ledger file and a finances page are built. Costs before the ledger starts are not in it.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 10
  - Implemented by: not implemented yet
  - Pages affected: [roadmap](roadmap.md), finances page (planned)
  - Supersedes or revisits: related to [Q-015](#q-015), [I-011](#i-011)

(d-019)=
### D-019 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Public visual views built from Git at publish**

`osos/D-019` · audience: feature · The idea map, the projects page and the status page are generated at each publish.

- **Decision:** Three visual pages are built from Git at every publish: the idea map, the projects page (a graph plus one card per project) and the status page (the plan and what is being done now). Status notes that fail the privacy filter show as "(note withheld)".
- **Context:** The author wanted a status always visible: "I want always a status there what is the plan and whats being done" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). The existing dashboard is local and private.
- **Options considered:**
  - Keep the local dashboard only. Against: readers cannot see it.
  - Public pages built from Git (chosen). For: they stay in step with the record.
- **Reasons:**
  - **D-019/C1** The plan and what is being done now should always be visible. Evidence: The author: "I want always a status there what is the plan and whats being done" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). Counter-claims: none recorded.
  - **D-019/C2** Pages built from Git stay in step with the record. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 2, principle 1. Counter-claims: none recorded.
- **How it was decided:** The author asked for the status page ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). The rest is by the AI planner (claude-opus-5-5) in the design document.
- **Consequences:** The publish script builds the pages. The privacy filter runs on status notes.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:03:14); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 6
  - Implemented by: not implemented yet
  - Pages affected: status page, projects page, idea map
  - Supersedes or revisits: uses [D-013](#d-013)

(d-020)=
### D-020 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**A living design document in Git**

`osos/D-020` · audience: general · The design is a file in Git. A change to it names the records it implements.

- **Decision:** The platform's design lives in `docs/DESIGN.md` in Git. When the platform and the document disagree, one of them is a bug: fix it or record why. Changes name the records they implement.
- **Context:** The earlier design document (osos-project-0.md) was a private backup copy that was not versioned with the site.
- **Options considered:**
  - A design document outside Git. Against: no history.
  - A design document in Git (chosen).
- **Reasons:**
  - **D-020/C1** Every change to the design needs a commit, a reason and a link to the record that motivated it. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section header. Counter-claims: none recorded.
- **How it was decided:** Written by the AI planner (claude-opus-5-5) from the author's direction. Status in the file itself: "draft ... not yet reviewed by a person".
- **Consequences:** Design changes need a commit. The document is updated in the same commit as the change it describes.
- **Status history:**
  - 2026-12-09T20:36 first version committed ([dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc))
  - 2026-12-09 accepted as the process for the next build
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc)
  - Implemented by: first version: [dcdadfc](https://ososcience.duckdns.org/git/osos/osos/commit/dcdadfc)
  - Pages affected: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md)
  - Supersedes or revisits: none

(d-021)=
### D-021 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**English first, Farsi when the author asks**

`osos/D-021` · audience: general · The English design is finished first. Farsi resumes on request.

- **Decision:** OSOS is written and checked in English first. Farsi follows once the English design is stable and when the author asks. Every AI translation is marked as an AI draft until a native speaker reviews it.
- **Context:** Localization (gettext PO, [D-008](#d-008)) is built, and the English pages are about to change a lot.
- **Options considered:**
  - Keep English and Farsi in step for every change. Against: the design is still moving; Farsi would go stale at once.
  - English first (chosen).
- **Reasons:**
  - **D-021/C1** Farsi follows once the English design is stable. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section header (author's decision, 2026-12-09). Reasons: Not recorded. Counter-claims: none recorded.
  - **D-021/C2** An AI translation is a draft until a native speaker reviews it. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 11. Counter-claims: none recorded.
- **How it was decided:** The author decided on 2026-12-09 (the message is not yet in the instructions log).
- **Consequences:** No Farsi files are touched in the next build. Farsi pages show the English fallback where translations are out of date.
- **Status history:**
  - 2026-12-09 decided by the author; applies to the next build
- **Links:**
  - Source: the author's decision of 2026-12-09; [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section header and section 11
  - Implemented by: not applicable
  - Pages affected: [translations](translations.md)
  - Supersedes or revisits: limits [D-008](#d-008) for now

(d-022)=
### D-022 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**Explain from the basics: science, open science, open source, then both**

`osos/D-022` · audience: general · Every reading path starts with what science is.

- **Decision:** The Basics path starts from what science is (claims, evidence, doubt, correction), then open science, then open source, then why both: OSOS. Every project's "Before you read" path starts there.
- **Context:** The author's hardest requirement is that everyone understands.
- **Options considered:**
  - Start with the project or the platform's mechanics. Against: the author: "START WITH OPEN SCIENCE AND OPEN SOURCE, TRANSPARENCY, ACCESSIBILITY THE IDEAAA NOT DETAILS OF IMPL" ([author's instructions](/provenance/direction.md) (2026-12-09T13:25:18)).
  - Start from the basics of science (chosen). For: nobody is assumed to know anything.
- **Reasons:**
  - **D-022/C1** Everyone must be able to understand; that is the hardest requirement. Evidence: The author: "THATS LIKE THE BIG CHALLENGE HERE TO make sure everyone understands" ([author's instructions](/provenance/direction.md) (2026-12-09T17:07:10)). Counter-claims: none recorded.
  - **D-022/C2** Start with the idea, not the details of implementation. Evidence: The author: "START WITH OPEN SCIENCE AND OPEN SOURCE, TRANSPARENCY, ACCESSIBILITY THE IDEAAA" ([author's instructions](/provenance/direction.md) (2026-12-09T13:25:18)). Counter-claims: none recorded.
- **How it was decided:** The author asked for it in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). the AI planner (claude-opus-5-5) wrote the path into the design document.
- **Consequences:** A Basics section is written and linked from the header. Project pages link to it.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:07:10); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 8
  - Implemented by: partly implemented in commit [b4cac88](https://ososcience.duckdns.org/git/osos/osos/commit/b4cac88)
  - Pages affected: Basics (planned), [home](index.md)
  - Supersedes or revisits: follows [D-011](#d-011)

(d-023)=
### D-023 · Decision · accepted (2026-12-09)

**Exploring happens in a separate interactive app, OSOS Explorer**

`osos/D-023` · audience: feature · Projects dashboard, idea map and status live in one app at /explore/, built with Sigma.js and graphology.

- **Decision:** Exploring projects, the idea map and the status happens in a separate interactive web app, OSOS Explorer, served at `/explore/`. The wiki stays for reading. The app reads a read-only JSON API generated from Git at every build.
- **Context:** The static SVG idea maps are not interactive ([P-006](#p-006) shows the wider navigation problem; [P-007](#p-007) is this one), and a projects dashboard does not fit the wiki.
- **Options considered:**
  - Static SVG (the previous map). Against: rejected by the author: "just a screenshot".
  - Cytoscape.js. For: good for small graphs. Against: slower at large scale.
  - Sigma.js with graphology (chosen). For: WebGL, scales to large graphs.
  - A server-side app with a database. Against: considered unnecessary before accounts opened.
- **Reasons:**
  - **D-023/C1** A static page cannot give search, filters, drag, zoom or click-to-open. Evidence: the author: "the idea maps need to be interactive, not just a screenshot" (the author's instructions of 2026-12-09, evening). Counter-claims: none recorded.
  - **D-023/C2** The projects dashboard needs its own web service. Evidence: the author: "the project dashboard doesn't make sense in the UI we have now; it needs another web service". Counter-claims: none recorded.
  - **D-023/C3** The map must keep working with many thousands of nodes. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 6a. Counter-claims: Cytoscape.js is simpler for small graphs.
- **How it was decided:** The author gave the instruction on 2026-12-09. The AI coordinator (claude-opus-5-5) chose the stack.
- **Consequences:** A new folder `explorer/` and a build step. A JSON API at `/api/`. The static idea-map pictures and their per-view pages are removed; `idea-map` stays as a short text page for readers without scripts.
- **Status history:**
  - 2026-12-09 accepted
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 6a
  - Implemented by: `explorer/` and `tools/api.py` (commit not yet recorded)
  - Pages affected: [idea map](idea-map.md), [projects](projects.md), [home](index.md)
  - Supersedes or revisits: resolves [P-007](#p-007); revisits [D-013](#d-013)

(d-024)=
### D-024 · Decision · accepted for the next build; not yet implemented (2026-12-09)

**System architecture as connected layers**

`osos/D-024` · audience: general · One system, different ways in: wiki, Git, collaborative writing, education, exploration, deliberation and machines, all linked by one identity per item.

- **Decision:** OSOS is one system reached through seven connected layers: wiki, Git, collaborative writing, education, exploration, deliberation and machines (API and MCP). The landing page is the connector: search everything and enter any layer. Every item has one identity across layers (for example `osos/D-014`), and each layer links to the same item in the other layers.
- **Context:** Different people reach the same knowledge in different ways (readers, coders, authors, learners, people looking for connections, people affected, AI assistants). Separate tools without links would split the knowledge.
- **Options considered:**
  - Separate tools, each with its own navigation. Against: breaks the UX rule "one navigation system" ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9). Further options: Not recorded.
  - Connected layers with one identity per item (chosen).
- **Reasons:**
  - **D-024/C1** The same item must be reachable from every way in. Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a ("Connection rule"). Counter-claims: none recorded.
  - **D-024/C2** Each audience needs its own way in (read, history, edit, learn, explore, discuss). Evidence: [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a, table of layers. Counter-claims: none recorded.
- **How it was decided:** The author's instruction, 2026-12-09 (the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md))). The AI planner (claude-opus-5-5) wrote it into the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a.
- **Consequences:** Every layer must link to the others and use the same identifiers. The collaborative-writing layer waits for the editor choice ([Q-002](#q-002)); the deliberation layer is an idea ([I-012](#i-012)); length and difficulty control on wiki articles is not built.
- **Status history:**
  - 2026-12-09 accepted for the next build; not yet implemented
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening); [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 1a
  - Implemented by: not implemented yet
  - Pages affected: [home](index.md), every layer
  - Supersedes or revisits: relates to [D-023](#d-023), [D-020](#d-020)

(d-025)=
### D-025 · Decision · accepted (2026-12-11)

**Two video levels for now: one for everyone, one academic**

`osos/D-025` · audience: general · Videos come in two versions for now: a layman version anyone can follow, and a detailed academic presentation. The full vision (all human knowledge, every language, every level, personalised) is not feasible with current means.

- **Claim:** The author: "the vision is too big, it wants to bring all human knowledge here, and accessibility for all languages, all levels, customised for each person. That is not feasible given current constraints at the moment, so a layman's video makes most sense, and perhaps 2, a layman, a detailed (academic presentation)."
- **Options:** keep the five-step ladder with a video at every step; two video levels; one level.
- **Reasons:** two levels cover the two audiences we have (the public and academics) at a cost one person can carry; how to teach visually must rest on learning-science research, with its limits stated.
- **How decided:** stated by the author, 2026-12-11; the coordinator agreed and noted that eight synthetic-voice videos made the same day have not been heard by a person yet.
- **Status history:**
  - 2026-12-11 accepted (the author)
- **Links:**
  - Pages affected: [levels of depth](projects/levels-of-depth/levels-of-depth.md), the landing page
  - Supersedes or revisits: narrows the video part of the depth ladder; ideas [I-017](#i-017) to [I-020](#i-020) are saved for later

(d-026)=
### D-026 · Decision · accepted (2026-12-11)

**Video length follows content, in learner-controlled segments, judged by a real-people understanding test; 75 s is a hypothesis**

`osos/D-026` · audience: general · A video is as long as its content needs. It is cut into short segments that the learner starts, stops and repeats herself. Whether a video works is decided by a test in which real people show they understood, not by its length. The 75 seconds planned for the layman explanation is a hypothesis to test, not a rule.

- **Claim:** No fixed length (30 s, 75 s or any other) is set for OSOS videos. The evidence we checked on 2026-12-11 does not support a length rule; it supports segments under the learner's control and questions between them.
- **Options:** a fixed short length for every video; length by content with learner-controlled segments, judged by an understanding test; no rule.
- **Reasons** (sources as checked in `dev/handoff/evidence-check-2026-12-11.md`; abstracts, not full texts):
  - Shorter videos held attention longer in four edX courses, measured by watch time and attempts at the questions after the video. This is attention, not learning (Guo, Kim and Rubin, 2014, https://doi.org/10.1145/2556325.2566239).
  - New information passes through a working memory that is limited in capacity and duration, which is a reason to give content in parts, not a reason for a given number of seconds (Sweller, van Merriënboer and Paas, 2019, https://doi.org/10.1007/s10648-019-09465-5).
  - Lessons broken into segments that the learner paces helped; this is a commentary on a special issue, not one experiment (Fiorella and Mayer, 2018, https://doi.org/10.1016/j.chb.2018.07.015).
  - Memory tests placed between the segments of an online lecture lowered mind-wandering and improved learning, in two experiments with students (Szpunar, Khan and Schacter, 2013, https://doi.org/10.1073/pnas.1221764110).
  - Across 105 randomised trials with university students, video gave a small gain when it replaced other teaching (g = 0.28) and a large one when added to it (g = 0.80); the authors note possible publication bias. The review supports video as such and says nothing that fixes a length (Noetel et al., 2021, https://doi.org/10.3102/0034654321990713).
- **Limits:** mostly university students in Western countries; the studies used lectures and courses, not 30 to 75 second explainers; no person outside the project has watched an OSOS video yet, so this decision is itself untested.
- **How decided:** proposed by the product lead (claude-fable-5-2, AI) from the evidence check and the critique of 2026-12-11 (`docs/CRITIQUE-2026-12-11.md`, section 1), on the author's instruction of 2026-12-11 to record it. Not reviewed by a person beyond that instruction.
- **Status history:**
  - 2026-12-11 accepted (recorded on the author's instruction)
- **Links:**
  - Pages affected: [video explanations](projects/video-explanations/video-explanations.md), [levels of depth](projects/levels-of-depth/levels-of-depth.md), the landing page
  - Supersedes or revisits: refines [D-025](#d-025) (two video levels); replaces "about 75 s" in `docs/PLAN-2026-12-11-VIDEO-QUALITY.md` as a target with a hypothesis; the test is item 2 of the critique's next two weeks

(d-027)=
### D-027 · Decision · accepted (2026-12-11)

**Decisions rest on research; the research becomes knowledge-tree topics**

`osos/D-027` · audience: general · Before OSOS acts on something the author has only described, it looks up the research, acts on what the research supports, and writes what it found into the knowledge tree as topics. So the tree grows with every project.

- **Claim:** The author: "now that I described only, maybe I didn't think of everything; do research, and do action based on research, and doing so, populate the knowledge database tree, so that as time goes it gets bigger and bigger given the projects there."
- **Options:** act on the author's description alone; research first and keep the findings in plans and hand-off notes; research first and write the findings into the knowledge tree as topics with sources.
- **Reasons:** one person's description can miss things; research that stays in a plan is lost to readers and is done again later; topics in the tree can be read, cited and corrected by anyone.
- **Limits:** research by an AI from abstracts is not a review of the literature. A topic written this way is an AI draft until a person has checked it against its sources ([Q-011](#q-011)).
- **How decided:** stated by the author, 2026-12-11. The first decision made this way was the video length ([D-026](#d-026)): its evidence check came first, and its sources belong in the tree's education-science part.
- **Status history:**
  - 2026-12-11 accepted (the author)
- **Links:**
  - Pages affected: [human knowledge tree](projects/human-knowledge-tree/human-knowledge-tree.md), [knowledge tree: education science and open science](projects/knowledge-tree-education-open-science/knowledge-tree-education-open-science.md)
  - Supersedes or revisits: relates to [I-017](#i-017) (a tree of science through time) and [D-026](#d-026) (video length, the first such decision)

(d-028)=
### D-028 · Decision · proposed (2026-12-12)

**Connections are shown around one thing: links both ways, a small picture, a preview; no picture of everything as a way in**

`osos/D-028` · audience: feature · Every record and every topic shows what it is linked to in both directions, grouped by what the link means. A small picture shows the thing with what is one step around it. On a wide screen a link shows a short preview before it is opened. A picture of all records is not a door.

- **Claim:** What makes a tool like Obsidian good for connecting ideas is the link read from both ends, the small picture around one note and the preview. Its picture of everything is the part its own users call decoration.
- **Options:** a picture of all records as the way in; the Obsidian layout copied as it is (dots, hover, a side panel); links in both directions with a picture of one step, built for a phone and for a reader who did not write the records.
- **Reasons** (sources as checked in the topic [linked notes and local graphs](projects/osos-ideas/research/linked-notes-and-local-graphs.yml), 2026-12-12):
  - People have difficulty following paths in pictures of more than 50 to 100 dots (Yoghourdjian et al., 2020, https://arxiv.org/abs/2008.07944). OSOS has 604 records; two steps from a record reach 122 at the median.
  - Users on Obsidian's forum call the picture of everything decorative and report crowding at two steps (https://forum.obsidian.md/t/whats-the-point-of-the-graph-view-how-are-you-using-it/71316).
  - A phone cannot hover (https://developer.mozilla.org/en-US/docs/Web/CSS/@media/hover); content shown on hover has to meet WCAG 1.4.13.
  - OSOS links have a type; grouped by meaning (Why, What came of it, Linked) they say more than a flat list of backlinks.
  - Our own sketch: twelve labelled dots overlap in a picture 343 pixels wide, so the picture on a phone uses boxes in a column, not dots.
- **Limits:** no source tested lay readers, Farsi or a phone. The picture is built and shown to the author before it is kept; if it adds nothing to the grouped rows it is dropped.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 after the author said that Obsidian's way of connecting ideas is good. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONNECTIONS.md`, part A.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the record page, the Explorer
  - Supersedes or revisits: refines [D-023](#d-023) (the Explorer); rests on [D-027](#d-027); relates to [I-010](#i-010)

(d-029)=
### D-029 · Decision · proposed (2026-12-12)

**People are reached through the work; the People screen changes shape as people join, and never ranks them**

`osos/D-029` · audience: feature · With few people the People screen shows a card each. With many it becomes a search and groups by subject, loaded a part at a time. People are never put in order by a count, and no time of last visit is shown.

- **Claim:** A card for every person cannot grow. No large platform that was checked shows everyone on one screen.
- **Options:** keep the cards and add pages; a table sorted by activity, as forums do; groups by subject with a search, and the person named on every piece of work.
- **Reasons** (sources as checked in the topic [showing many people](projects/osos-ideas/research/people-directories-at-scale.yml), 2026-12-12):
  - GitHub shows the top 100 contributors and offers the same as a table; a Discourse forum pages its directory 50 at a time over 70,229 rows; Decidim documents profiles reached from a contribution and no list of everyone; Wikipedia's readers reach writers through page history.
  - Ranking by a count and badges make taking part a race and show who is most active. People here may write under a pen name for their safety. This reason is ours (the principle of privacy and safety), not a research result.
- **Limits:** OSOS has one person. The many-people shape can only be tried with made-up people on the preview; the made-up people never reach a public file.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 after the author said the People screen looks as if it cannot grow. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONNECTIONS.md`, part B.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the People screen, the profile
  - Supersedes or revisits: rests on [D-027](#d-027); relates to [D-003](#d-003)

(d-030)=
### D-030 · Decision · proposed (2026-12-12)

**The home page opens with the vision, then why, how, the ideas, and how to join**

`osos/D-030` · audience: general · The first words on the home page are what OSOS is for. Then, each on about one phone screen: why it is needed, how OSOS works, the ideas as a picture to enter, and how to take part. The plain version is the page; each part has one door to the expert version.

- **Claim:** A visitor should know what OSOS wants before she is told what science is. The vision is in the records but not on the home page.
- **Options:** keep the page as it is, with a link to the vision; put the vision first and keep everything below it; put the vision first and move the lists (the technical record, the five readings, the paper) behind the doors that already hold them.
- **Reasons:** the author asked that opening OSOS shows the vision, the why, the method and the ideas in a visual way, not as lists or documents; the home page was 3,871 pixels long on a phone on 2026-12-12 and its link to the vision sat about 1,000 pixels down; the lists it carries are already behind the Platform, Projects and Knowledge doors. No research was done for this decision.
- **Limits:** the vision sentence is an AI draft of the author's meaning and has to be confirmed or rewritten by the author. The videos are AI drafts that no person has watched ([D-026](#d-026)).
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 on the author's question whether the vision should be on the landing page. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONNECTIONS.md`, part C.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the landing page in English and Farsi
  - Supersedes or revisits: refines [D-022](#d-022) (explain from the basics: the basics stay, one step later); relates to [I-030](#i-030)

(d-031)=
### D-031 · Decision · proposed (2026-12-12)

**The knowledge tree is an outline first; a topic page shows its links like any record, with what to learn first**

`osos/D-031` · audience: feature · Knowledge opens as an outline of subjects that can be seen as a whole, with what is written marked. A topic has one page: plain words first, then what it is part of, what is inside it, what to learn first, what it opens, and which projects and decisions use it. Ideas and knowledge share the same link rows, picture and preview; they do not share the overview.

- **Claim:** The knowledge view fails because the reader cannot see where anything is written: on 2026-12-12 six of the nine first branches were empty and the written topics sat two to five steps from the trunk. A web of links in place of the outline would make this worse for beginners.
- **Options:** keep one branch at a time; replace the tree with an Obsidian-like web; an outline for the overview and the shared connection parts on the topic page.
- **Reasons** (sources as checked in the topic [a tree or a web](projects/osos-ideas/research/hierarchy-and-links-for-learners.yml), 2026-12-12):
  - Learners new to a subject understood more and felt less lost with a tree-shaped map than with a web-shaped one; for those who knew the subject it made little difference (Amadieu et al., 2009, https://doi.org/10.1016/j.learninstruc.2009.02.005; one experiment, 24 adults).
  - Knowledge is not a strict tree: 50 of 127 subjects here have more than one parent, and Wikipedia allows a category several parents. So the outline shows a subject under each parent.
  - Prerequisite links tell what a learner is ready for next (knowledge space theory, read in a secondary description). This is the data behind [I-020](#i-020).
- **Limits:** one small experiment carries the main reason. All five prerequisite links are AI proposals that no person has accepted.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 after the author said the knowledge tree does not work and asked whether it needs the same way of linking as ideas. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONNECTIONS.md`, part K.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the Knowledge view of the Explorer
  - Supersedes or revisits: rests on [D-027](#d-027); relates to [I-017](#i-017) and [I-020](#i-020)

(d-032)=
### D-032 · Decision · proposed (2026-12-12)

**Projects stays one page; it leads with one case study and shows the rest as cards, parts inside their parent**

`osos/D-032` · audience: feature · The Projects page keeps its address and is still one generated page in English and Farsi. Under the title it shows one case study as a wide card, then every other project as a card in two kinds, research and building OSOS. A project that is part of another shows inside its parent. It does not move into the Explorer.

- **Claim:** The page was ordered by last change and opened with three lists of ways in, so no project led and the one finished piece of research stood fifth. The order and the content were wrong, not the address.
- **Options:** move Projects into the Explorer as a fourth app screen; keep the page and its lists and only restyle the rows; keep the page, lead with one case study, show cards in two kinds with one switch (by kind, by problem) and one row of "needs" chips.
- **Reasons** (sources as checked in the topic [keeping the versions, runs and outputs of a research project](projects/osos/research/versioned-research-artifacts.yml), 2026-12-12):
  - On the preview at 375 pixels the first project name comes after 1,255 pixels; all ten rows say "needs your view"; six of the seven "problems" are the asks of open science.
  - One finder was the result of the plan of 2026-12-11; an app screen beside pages at `/en/projects/<slug>/` would make two again.
  - The page has a Farsi version and reads without JavaScript today; the Explorer has neither yet.
  - A project platform with nested parts shows a part as a sub-project of its parent with its own files and people (OSF components, https://help.osf.io/article/253-create-components).
  - Which project leads, and which kind a project is, are fields in the data, so no project is named in code.
- **Limits:** most projects have no proposal, no written problem and no ledger, so most cards will say so. No reader has been watched using the page.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 after the author said the Projects page does not look right and that the propaganda study should be the case study. Waits for the author. Design: `docs/DESIGN-2026-12-12-PROJECTS.md`, section 3.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: [projects](projects.md), the problem pages
  - Supersedes or revisits: changes the page of `docs/PLAN-2026-12-11-PROJECTS.md` and keeps its one-finder rule; relates to [D-014](#d-014), [D-023](#d-023); rests on [D-027](#d-027)

(d-033)=
### D-033 · Decision · proposed (2026-12-12)

**A research project page is a frame for the author's study: whose words, which version, what is unfinished**

`osos/D-033` · audience: general · The page of a research project shows the study in the author's own structure: the way from study to paper, the answer so far as single findings, the dataset as a card, the method as steps in progress, the runs and what is saved. Every block says whose words it is. An AI summary is marked until the author has checked it. Every finding names the method version and the run it came from, and is marked for re-checking when either changes.

- **Claim:** The author: the project will change, and the AI's simplification is not necessarily accurate; refining the method, the computations and saving the artifacts are still to be done (our wording of his message of 2026-12-12).
- **Options:** keep the project page as a list of doors and the story page as the answer; rewrite the summaries more carefully; make the page a frame that shows the state of each part, quotes the author's text for the method, and computes which findings need re-checking.
- **Reasons** (sources as checked in the topic [showing a dataset that cannot be published](projects/osos/research/documenting-sensitive-datasets.yml), 2026-12-12):
  - The explainer, the story and the video were written by AI from the initial study; no person has checked them, and the method page lists eight planned changes.
  - A dataset is documented by its motivation, composition, collection process and recommended uses (Gebru et al., 2021, https://arxiv.org/abs/1803.09010), and its description stays open when the data do not (FAIR A2, https://www.gofair.foundation/fair-principles/).
  - The more vulnerable the people in the data, the greater the duty to protect them; an exact quote can be found by a search (AoIR Internet Research Ethics 3.0, https://aoir.org/reports/ethics3.pdf).
  - A sentence that rests on a computation is only as current as the last run of that computation, so the page has to know which run that was.
- **Limits:** The first content of the frame is again an AI draft from the paper; it is marked as such until the author checks each entry. Appendix D of the paper quotes twenty posts, which the release policy excludes; that is the author's decision and is not changed by this record.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12 from the author's two messages of that day. Waits for the author. Design: `docs/DESIGN-2026-12-12-PROJECTS.md`, section 4.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: [Woman Life Freedom propaganda](projects/wlf-propaganda/wlf-overview.md), every research project page
  - Supersedes or revisits: rests on [D-027](#d-027); relates to [D-017](#d-017), [D-004](#d-004) and the problem [the WLF tweet data are not labelled](#wlf-propaganda-p-001)

(d-034)=
### D-034 · Decision · proposed (2026-12-12)

**The project repository holds the study: run notes and small outputs in Git, a permanent copy at submission, private data never leaves**

`osos/D-034` · audience: technical · A research project keeps its paper, method, code, environment file, run notes and small public outputs in fixed folders of its own repository. A larger public output is attached to a release of that run. One frozen copy with a DOI is made in a research archive when the paper is submitted. Posts, account names and per-account tables are never published; other people's code may later be run on them for totals. No large-file tool is added now.

- **Claim:** The computations of 2023 left no record of which code, settings and environment produced which figure. The revision should not repeat that, and should not need new infrastructure to avoid it.
- **Options:** nothing until the paper is done; Git LFS, DataLad or DVC from the start; a DOI for every run; plain files in Git with one small note per run, releases for larger outputs, and one archive copy at submission.
- **Reasons** (sources as checked in the topics [keeping the versions, runs and outputs of a research project](projects/osos/research/versioned-research-artifacts.yml) and [showing a dataset that cannot be published](projects/osos/research/documenting-sensitive-datasets.yml), 2026-12-12):
  - A research compendium keeps data, methods and output apart in a conventional folder structure and states the computational environment (The Turing Way, https://book.the-turing-way.org/reproducible-research/compendia).
  - Large-file tools raise the entry cost for newcomers, and Git LFS depends on one central server (The Turing Way, https://book.the-turing-way.org/reproducible-research/vcs/vcs-data). The public outputs here are tables and figures.
  - A release on the Git host is a tag with notes and attached files (https://forgejo.org/docs/latest/user/repository/releases/).
  - In Zenodo the files of a version cannot be changed, each version has a DOI and the series a concept DOI (https://zenodo.org/help/versioning); the automatic route from a code host is for GitHub (https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content), so the copy is uploaded by hand.
  - A code host alone is not treated as an archive by an artifact evaluation track that quotes the ACM badges (https://conf.researchr.org/track/icse-2025/icse-2025-artifact-evaluation).
  - The platform's terms allow passing on identifiers only, 1,500,000 per recipient in 30 days (https://docs.x.com/developer-terms/policy); the collected data hold about a billion posts (not all were analysed).
  - A running service lets researchers send code and see only checked totals, with small counts removed (OpenSAFELY, https://docs.opensafely.org/security-levels/ and https://docs.opensafely.org/outputs/sdc/).
- **Limits:** The ACM policy page could not be read (HTTP 403); its wording is taken from a conference page. The minimum group size is not set; the health example of seven is not a rule for political data. Running other people's code on the data needs a person to check every output and is not built.
- **How decided:** proposed by the design lead (claude-fable-5-2, AI) on 2026-12-12. Waits for the author. Design: `docs/DESIGN-2026-12-12-PROJECTS.md`, section 6.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: [Data and code](projects/wlf-propaganda/wlf-data.md), [Method](projects/wlf-propaganda/wlf-method.md)
  - Supersedes or revisits: applies [D-017](#d-017) (a repository per project) to research outputs; rests on [D-027](#d-027)

(d-035)=
### D-035 · Decision · proposed (2026-12-12)

**One way to contribute to any record: six plain acts, each held for review, drawn dashed until accepted, with a trail the sender can follow**

`osos/D-035` · audience: feature · On any record a reader can comment, challenge it with a reason or a source, build on it with an idea of their own, suggest an edit to its words, raise a problem, or answer a problem with a solution. Each of these waits for a person to read it. Once approved it shows on the record with a dashed outline and the word "Proposed" until the record's owner or the steward accepts it. The sender sees where it stands: sent, seen, published, then accepted, merged or declined with a reason.

- **Claim:** Today a reader on the preview can comment or add an idea, and then hears nothing: a declined message is deleted without a word, and an approved one looks the same as the author's own records.
- **Options:** keep comment, idea and feature and add nothing; open the Git host to readers (issues and pull requests) as the way in; six acts through the one moderated door, with a status trail and a distinct look for what is not yet accepted.
- **Reasons** (sources as checked in the topic [working on someone else's idea](projects/osos/research/contribution-flows.yml), 2026-12-12):
  - Sites that let strangers improve a text hold the suggestion first and answer it: Wikipedia's pending changes, Stack Exchange's review queue, Kialo's suggested claims (seen only by the writer and the moderators until accepted).
  - A rejection carries a reason from a short list on Stack Exchange; a Loomio proposal ends with a written outcome; Decidim lets the writer of a rejected amendment keep it as a proposal of their own. So a decline here always has a reason, and a declined edit can become the sender's own idea.
  - Wikipedia's policy says held edits are not for content disputes. So review here checks safety and the rules, not whether the reviewer agrees: a challenge the owner dislikes is still published.
  - A Git host asks for an account and shows its own words (issue, pull request, branch). The first readers are a mother who reads Farsi on a phone and two experts who do not use Git. This reason is ours, not a research result.
- **Limits:** no source read measures whether holding suggestions costs contributors. With one reviewer the promise "read within three days" depends on one person. No reader has sent anything yet, so the six acts are untested.
- **How decided:** proposed by the design lead for contributing (claude-fable-5-2, AI) on 2026-12-12 after the author asked how others can work on his ideas, find problems and submit solutions. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, sections 3 to 5.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the record page, the Add screen, "My page", the review queue
  - Supersedes or revisits: rests on [D-027](#d-027); extends [I-038](#i-038) (build on someone else's idea) and [I-025](#i-025) (report a bug in science or in an argument); relates to [I-012](#i-012) and [I-021](#i-021)

(d-036)=
### D-036 · Decision · proposed (2026-12-12)

**Support is shown as reasons and sources, never as a score; "I have this problem too" is a count in words that orders nothing**

`osos/D-036` · audience: feature · A problem page lists its solution ideas, each with reasons for and against and the sources given. Nothing is ordered by a count of supporters, and there are no up and down votes. A reader can say "I have this problem too"; that shows as words ("a few people", "many people") and never ranks one problem above another or decides anything.

- **Claim:** The author's rule for this platform is that arguments and data matter, not names ([I-021](#i-021)). A vote count turns that into a count of names, and without accounts one browser can be many names.
- **Options:** up and down votes with ranking, as question sites do; a support threshold, as Decidim does; opinion groups, as Pol.is does; reasons for and against under each solution with no score.
- **Reasons** (sources as checked in the topic [working on someone else's idea](projects/osos/research/contribution-flows.yml), 2026-12-12):
  - Pol.is's own documentation says an anonymous participant can vote any number of times from a private browser window. OSOS keeps no account and no address, by choice, so any count here can be manufactured ([Q-018](#q-018)).
  - Kialo keeps voting switched off unless the owner turns it on, and puts reasons for and against under a claim. Studies cited by Wikipedia say a strict for-and-against tree leaves little room for a middle position, so here a reason may also be marked "it depends".
  - Pol.is finds statements that every opinion group accepts, a guard against the largest group winning by numbers. It needs tens of voters at least; OSOS has none yet. It stays an idea ([I-003](#i-003), [I-012](#i-012)) for when there are people.
  - Order on a problem page is by what is checked, not by what is liked: solutions with a source that a person has checked come first, then by date.
- **Limits:** with few readers a page of reasons may stay empty where a vote would at least show interest. The rule is to be looked at again when a problem has more than about thirty voices, or when accounts exist.
- **How decided:** proposed by the design lead for contributing (claude-fable-5-2, AI) on 2026-12-12 after the author asked how others can work on his ideas, find problems and submit solutions. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, section 4.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the problem page, the record page, the Add screen
  - Supersedes or revisits: rests on [D-027](#d-027); relates to [D-029](#d-029) (people are never ranked), [Q-018](#q-018), [Q-019](#q-019), [I-003](#i-003), [I-012](#i-012) and [I-021](#i-021)

(d-037)=
### D-037 · Decision · proposed (2026-12-12)

**Suggest an edit: change the words in place, see old and new side by side, the owner answers, the suggester is credited**

`osos/D-037` · audience: feature · A reader can change the title, the sentence or a paragraph of a record in a plain text box. Before sending, the reader sees what was struck out and what was added, word by word, and writes one line of why. The person whose record it is accepts it, accepts it with changes, or declines it with a reason. An accepted edit names the suggester on the record and in Git.

- **Claim:** "Propose a change" on a record is today a comment box. A comment that says "replace X with Y" makes the owner do the editing and loses who suggested what.
- **Options:** comments only; send readers to the Git host to open a pull request; an edit box with a visible difference, answered by the owner, stored as a suggestion.
- **Reasons** (sources as checked in the topic [working on someone else's idea](projects/osos/research/contribution-flows.yml), 2026-12-12):
  - In Decidim an amendment is made by editing the proposal's text, must be approved by the proposal's author, and the proposal then shows that it was amended. On GitHub an applied suggestion makes the suggester a co-author of the commit.
  - Stack Exchange opened suggested edits to people with no account in 2011, with review by experienced users, to turn readers into members.
  - The difference is shown as struck-out and underlined words with the labels "Removed" and "Added", never by colour alone, so it reads in dark mode, for colour-blind readers and in right-to-left text.
  - A suggestion names the version it was written against. If the text has changed since, the owner sees both and the suggestion is marked "written for an older version". This is the same data the later version history for everyone needs (feature F-053), so the two are built on one store.
- **Limits:** only short fields in the first build (title, sentence, one paragraph); long papers stay in the editor. A word difference between Farsi texts with mixed Latin words has not been tried. Git keeps a published suggestion for good, and the form says so before sending.
- **How decided:** proposed by the design lead for contributing (claude-fable-5-2, AI) on 2026-12-12 after the author asked how others can work on his ideas, find problems and submit solutions. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, section 3.4.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the record page, the Add screen, the review queue
  - Supersedes or revisits: rests on [D-027](#d-027); relates to [I-002](#i-002) (a visible history for every record), [I-034](#i-034) (scripts anyone can propose changes to) and [I-041](#i-041) (public editing in the browser)

(d-038)=
### D-038 · Decision · proposed (2026-12-12)

**Writing opens on the live site only when a written checklist is met, and then in three steps; nothing a reader writes is public before a person has read it**

`osos/D-038` · audience: general · The switch that lets everyone write on the public site stays off until every line of a go or no-go list is true: review within a stated time, limits against flooding, a way to report and remove, a privacy text in English and Farsi, a backup off the machine, a signed threat model, and a public site that is not served from a home connection. It then opens in steps: invited people, then comments for everyone, then ideas, problems and edits.

- **Claim:** The preview accepts writing; the live site does not. What must be true before it does was spread over three documents and never written as one list that can be checked.
- **Options:** open now, since review comes first anyway; wait for accounts; open in steps against a checklist.
- **Reasons:**
  - Review before publishing is already the rule, and Pol.is's default (no statement shown until a moderator accepts it) and Wikipedia's pending changes show it is ordinary practice (topic [working on someone else's idea](projects/osos/research/contribution-flows.yml), 2026-12-12).
  - Wikipedia keeps the address of a person without an account for 90 days for some of its staff. OSOS keeps none on purpose: a contributor in Iran must leave nothing that identifies her. The cost is that abuse can only be limited per address in memory and per pen name, so the queue has a size limit and a slower mode for when it is flooded.
  - A pen name hides a name; it does not hide how a person writes or when ([Q-017](#q-017)). The form must say this in her language before she types, and offer the address of the site that is reachable through Tor once one exists.
  - The threat model (`docs/THREAT-MODEL.md`) already says no way to write opens to strangers until it is signed and the home-connection question is decided. This decision does not loosen that; it adds what the screens and the service must do.
- **Limits:** the list is an AI draft and the threat model is not signed. Nobody with knowledge of Iranian security practice has read either. A checklist does not make an open text box safe for a person at risk; it makes the remaining risk stated.
- **How decided:** proposed by the design lead for contributing (claude-fable-5-2, AI) on 2026-12-12 after the author asked how others can work on his ideas, find problems and submit solutions. Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, sections 6 and 9.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the Add screen, the privacy text, `site/chipin.yml`
  - Supersedes or revisits: rests on [D-003](#d-003) and [D-027](#d-027); relates to [Q-017](#q-017), [Q-019](#q-019) and [I-029](#i-029) (random names)

(d-039)=
### D-039 · Decision · proposed (2026-12-12)

**Every idea has a person; a proposal is a structured record; one path from idea to checked deliverables is shown on the idea itself**

`osos/D-039` · audience: feature · Every idea, problem and solution shows who raised it as a link to that person's profile, with the date and where it came from. A proposal is a record with named parts: the problem and idea it answers, goal, method, deliverables each with a check, timeline, cost in money and time, funding state, risks and safety, a plain and an expert version, and its source in Git. Anyone can draft a proposal from any idea; the idea's person keeps the credit for the idea. The idea shows where it stands: idea, draft proposal, open for comments, last call, decision, funded project, deliverables checked.

- **Claim:** The author asked that an idea such as [I-015](#i-015) be shown as coming from his user, and that it get a proper proposal with deliverables and cost. Today "the author" is a phrase in the text, a proposal is three pages of prose, and nothing on the idea says how far it has come.
- **Options:** keep proposals as pages and link them; a form that writes the same prose; a structured record from which the pages, the idea's path and the project's deliverables are all drawn.
- **Reasons:**
  - The fields already exist in three places: the nine questions of the proposal template, the deliverables file of a project, and the cost tables in the proposal pages. One record ends the copying between them.
  - Python's and Rust's proposal processes give every proposal a named state and keep declined ones with their reasons (topic [many ideas, one person, one product](projects/osos-ideas/research/navigating-and-contributing-ideas.yml)). Decidim's accountability part links a result back to the proposal it came from.
  - Credit is split in two so that neither is lost: "Idea by" stays with the person who raised the idea; "Proposal drafted by" names whoever wrote the proposal. A proposal by someone else needs no permission from the idea's person, who is told and can comment.
  - "Time, valued" uses the placeholder rate until a fair method exists ([I-045](#i-045)), and says so beside the figure. "Fund" and "pledge" are shown as not open yet ([I-011](#i-011), [I-032](#i-032), [Q-021](#q-021)).
- **Limits:** I-015 is research about Iran under the author's pen name; the author's profile leaves it out of "Put first" on purpose and this decision does not change that. No money can move until a fiscal host exists. The field list is an AI draft and has been filled once, by hand, for one proposal.
- **How decided:** the direction is the author's (relayed by the coordinator on 2026-12-12: an idea comes from his user, and has a proper proposal with deliverables and cost); the fields and the path were written by the design lead for contributing (claude-fable-5-2, AI). Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, section 7.
- **Status history:**
  - 2026-12-12 proposed (AI draft of the author's direction; not confirmed by a person)
- **Links:**
  - Pages affected: idea pages, proposal pages, project pages, the profile
  - Supersedes or revisits: extends [I-013](#i-013) (anyone can write a proposal), [I-014](#i-014) and [I-031](#i-031); relates to [I-015](#i-015), [I-032](#i-032), [I-045](#i-045) and [D-035](#d-035)

(d-040)=
### D-040 · Decision · proposed (2026-12-12)

**The steward decides for now; who decides is written on every decision and can be changed by a proposal**

`osos/D-040` · audience: general · An idea is offered to a place that can take it up: today the OSOS platform, later any project. That place owns the proposal and the decision; the idea's credit stays with the person who raised it. Decisions for OSOS are made by its steward, the author, for now. Every decision shows who decided and by what process, with a link to the rule. Moving to decisions by the community is itself a proposal on the platform ([I-051](#i-051)).

- **Claim:** The author: his idea "goes to the OSOS platform (for now; later, community control)". Until now the records said "the maintainer, until governance is written" and no data said who decides.
- **Options:** leave it unwritten; write a full governance text now; name the decider and the process as data on each place and each decision, start with the steward, and change it by a proposal.
- **Reasons** (sources as checked in the topic [from one person deciding to a community deciding](projects/osos/research/steward-to-community-governance.yml), 2026-12-12):
  - Python moved from one decider to a council of five by a short text whose stated goals were to be simple and to leave room to adjust; the text can be changed by a two-thirds vote. Rust replaced its core team by a council that asks "does anyone object?" and must ask the project before it decides. Both wrote the rule down before using it.
  - Both projects had many contributors to elect or delegate. OSOS has one person. A council or a vote now would be a pretence, so the honest state is one steward who must give a last call of ten days and a written reason.
  - The steward is bound now by what a community would later expect: no decision in private, declined proposals kept with reasons, and a public list of decisions. These come from Rust's rule against private decisions and the Apache rule of open communications.
  - Because the decider and the process are fields, the screens do not change when the rule does: the line "Decided by" reads from data.
- **Limits:** the sources are governing texts, not studies of what worked. When to hand over is not answered here; [I-051](#i-051) proposes conditions and they are a guess. A steward who is also the only author decides on his own ideas; the last call is the only check until others join.
- **How decided:** the direction is the author's (relayed by the coordinator on 2026-12-12); the record was written by the design lead for contributing (claude-fable-5-2, AI). Waits for the author. Design: `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, section 8.
- **Status history:**
  - 2026-12-12 proposed (AI draft of the author's direction; not confirmed by a person)
- **Links:**
  - Pages affected: every decision and proposal card, the Platform page
  - Supersedes or revisits: a first, partial answer to [Q-012](#q-012); relates to [I-008](#i-008), [I-039](#i-039), [I-051](#i-051) and [D-039](#d-039)

(d-042)=
### D-042 · Decision · accepted (2026-12-16)

**Papers are written on the OSOS platform itself, not in Overleaf; invited researchers review and contribute there**

`osos/D-042` · audience: general · The author's papers, starting with the Woman Life Freedom study, are written in OSOS, where invited researchers comment, suggest changes and discuss ideas; Git underneath keeps every change.

- **Claim:** The author decided: "we write in our platform" (2026-12-16). Writing elsewhere and copying into Git loses the history and splits the comments.
- **Options:** keep writing in Overleaf and sync with Git (a paid Overleaf feature, docs.overleaf.com, checked 2026-12-16); copy from Overleaf by hand now and then; write in OSOS.
- **Reasons:** one place for the text, the comments and the history; every change has an author and a date in Git; no paid service in the way.
- **Limits:** OSOS has no writing editor for papers yet (the project "Collaborative writing and review editor" is researching one), and live writing is off until D-038's checklist is met; invited researchers are its first step. The earlier history written in Overleaf with the supervisor is not in Git.
- **How decided:** by the author, 2026-12-16. Design of the reviewer workspace: `docs/DESIGN-2026-12-16-REVIEWERS.md` (in progress).
- **Status history:**
  - 2026-12-16 decided by the author
- **Links:**
  - Pages affected: the WLF study, the collaborative editor project
  - Supersedes or revisits: relates to [D-038](#d-038) and [D-039](#d-039)

(d-041)=
### D-041 · Decision · proposed (2026-12-12)

**A record opens as a note in a workspace: a navigator, the note, its local graph and its links; the whole graph is a view with filters**

`osos/D-041` · audience: feature · An idea, a topic or a project opens as a note. On a wide screen a navigator is on one side and, on the other, a picture of what the note is linked to with the lists "Linked here" and "Outgoing links". On a phone these are tabs, the note first. A graph view shows the whole graph, opened on a small part of it, with filters, colours and a search. This changes D-028: there is now a picture of everything, as a view, not as the way in.

- **Claim:** The author asked twice for the way Obsidian lets a reader explore ideas, and found that rows of cards around one record do not feel like exploring. What was missing is what D-028 left out on purpose: a place for every note (the navigator), a picture that can be moved and walked, and the whole graph to look around in.
- **Options:** keep D-028 (rows, a picture on trial, no picture of everything); copy Obsidian as it is; build its workspace but keep what OSOS needs that Obsidian does not have: link types as headings, words on the picture, a phone layout of one pane at a time, lists that say the same as every picture, and a first view of the whole graph that is small.
- **Reasons** (Obsidian's help pages read on 2026-12-12: https://obsidian.md/help/plugins/graph, https://obsidian.md/help/plugins/backlinks, https://obsidian.md/help/plugins/outgoing-links, https://obsidian.md/help/plugins/quick-switcher, https://obsidian.md/help/tabs, https://obsidian.md/help/plugins/page-preview, https://obsidian.md/help/sidebar):
  - The author is the reader this was built for first, and the author's judgement after seeing D-028 built is evidence that D-028's sources did not have.
  - People have difficulty following paths in pictures of more than 50 to 100 dots (Yoghourdjian et al., 2020, https://arxiv.org/abs/2008.07944). So the graph view opens on ideas, problems, questions and projects only, hides records with no link in the picture, shows names as the reader zooms in, and lights up one neighbourhood on hover. All records can be switched on by the reader.
  - A phone cannot hover and has no room for three panes (https://developer.mozilla.org/en-US/docs/Web/CSS/@media/hover; Obsidian's own sidebars are closed on a phone). So a phone shows one pane, and a tap on a node shows a card with "Open".
  - A canvas cannot be read by a screen reader. Every picture has the same content as links next to it: the two link lists for the local graph, a list of the records shown for the graph view.
  - Positions come from a force layout, as in Obsidian. They start from the same places on every load, but they are not fixed by link type as D-028 wanted; a note keeps its place while the reader walks.
- **Limits:** not tested with a reader other than the author, with a screen reader, or by a Farsi speaker. Eight area colours cannot all be told apart by people with colour blindness; the legend, the names and the list carry the same information. The records are in English; in Farsi only the frame is translated (an AI draft). Opening two notes side by side is left to browser tabs. Unlinked mentions are not shown to readers (as in D-028). The old map and its timeline of versions are removed; its address opens the graph view.
- **How decided:** proposed by the designer and builder of the workspace (claude-fable-5-2, AI) on 2026-12-12 after the author asked a second time for Obsidian's way of exploring. Built on the preview only. Waits for the author. Design: `docs/DESIGN-2026-12-12-WORKSPACE.md`.
- **Status history:**
  - 2026-12-12 proposed (AI draft; not confirmed by a person)
- **Links:**
  - Pages affected: the record page, the Knowledge page, the Explorer
  - Supersedes or revisits: revises [D-028](#d-028) (no picture of everything; a picture on trial) and [D-031](#d-031) (the topic page keeps its content and gains the workspace); relates to [D-032](#d-032) (the Projects page stays as it is)

(i-060)=
### I-060 · Idea · proposed (2026-12-17)

**Registered Reports: a journal accepts a study before its results exist**

`osos/I-060` · audience: general · A journal reviews the question and the method and agrees to publish before the study is run, whatever it finds.

- **Idea:** Registered Reports are an existing kind of journal article. Researchers send the journal their question and their plan. Reviewers judge those, and the journal accepts the study before any data are collected. When the study is done it is published, even if it finds nothing. So a result of 'no effect' can no longer be turned away for being dull.
- **Problem addressed:** studies that find nothing are rarely published (problem results-that-are-never-published).
- **Evidence:** In psychology, 44% of 71 Registered Reports reported a positive result for their first hypothesis, against 96% of 152 ordinary articles (Scheel, Schijen and Lakens 2021, https://doi.org/10.1177/25152459211007467, abstract). A review by two of the people who built the format says early evidence shows it is 'working as intended' (Chambers and Tzavella 2022, https://doi.org/10.1038/s41562-021-01193-7, abstract read through Europe PMC).
- **Limits:** The same review says Registered Reports 'are not a universal solution for irreproducibility'. The format fits a study that tests a question fixed in advance, not open-ended exploring. A journal has to offer it, and a researcher has to choose it. The 44% and 96% come from comparing two groups of studies that may differ in what they test, so the gap is not proof of the cause. The review is written by supporters of the format. How many journals offer it today was not checked.
- **Coordinator's notes:** An existing approach, written up from sources read on 2026-12-17 (AI: claude-fable-5-2). Saved as an idea; nothing is built. No person has checked the sources.
- **Status history:**
  - 2026-12-17 raised by AI (claude-fable-5-2), not checked by a person

(i-061)=
### I-061 · Idea · proposed (2026-12-17)

**Every clinical trial is registered before it starts and reports its results in the registry**

`osos/I-061` · audience: general · Each clinical trial is listed in a public register before it starts and posts its results there, journal or no journal.

- **Idea:** A public register lists a trial before it begins, so everyone can see that it exists. Afterwards the people who ran it must put the results in the same register. A reader can then find the result of a trial that no journal published, and can count the trials that stayed silent. In the United States a law of 2007 (the FDAAA) requires this for certain trials, within one year of the end of the trial.
- **Problem addressed:** studies that find nothing are rarely published (problem results-that-are-never-published). Registration is also what makes the missing studies countable.
- **Evidence:** Of 4,209 trials that were due to report under the US law, 1,722 (40.9%) reported within the one-year deadline and 2,686 (63.8%) had reported at any time (DeVito, Bacon and Goldacre 2020, The Lancet, https://doi.org/10.1016/S0140-6736(19)33220-9, abstract read through Europe PMC; data of 16 September 2019).
- **Limits:** The same study concludes that compliance 'is poor, and not improving' and that this likely reflects a lack of enforcement. A rule that is not enforced is followed by less than half on time. The law covers certain clinical trials in one country; most research in other fields has no register and no such duty. A table of results in a register is not a reviewed article, and few readers look there. Rules in other countries were not read.
- **Coordinator's notes:** An existing approach, written up from sources read on 2026-12-17 (AI: claude-fable-5-2). Saved as an idea; nothing is built. No person has checked the sources.
- **Status history:**
  - 2026-12-17 raised by AI (claude-fable-5-2), not checked by a person

(i-062)=
### I-062 · Idea · proposed (2026-12-17)

**Preprints: authors post the manuscript on a free public server**

`osos/I-062` · audience: general · Authors put their manuscript on a free public server such as arXiv, so anyone can read it without paying.

- **Idea:** A preprint is the author's own version of a paper, placed on a public server before or beside the journal version. Reading is free and so is posting. The oldest large server, arXiv, was founded by Paul Ginsparg in 1991 and says it now hosts more than three million articles in eight subject areas; it charges no fee to submit.
- **Problem addressed:** research is locked away from many of the people who need it (problem research-behind-paywalls): the wall in front of the reader, and the fee in front of the writer.
- **Evidence:** arXiv's own description (https://info.arxiv.org/about/index.html, read 2026-12-17). A 2018 study of open access found that copies in repositories are one of the routes by which articles are free to read (Piwowar et al. 2018, https://doi.org/10.7717/peerj.4375, abstract).
- **Limits:** arXiv states: 'Material is not peer-reviewed by arXiv'. Moderators check only that a text fits the subject and has scholarly value, so a reader gets no sign of quality. arXiv covers physics, mathematics, computer science and five neighbouring fields; other fields have other servers or none, and those were not read. A preprint does not count like a journal article in many careers, so the writer still needs a journal. A server needs money and staff: arXiv names a foundation, member institutions and donors. Whether a server may serve researchers in a country under sanctions was not checked.
- **Coordinator's notes:** An existing approach, written up from sources read on 2026-12-17 (AI: claude-fable-5-2). Saved as an idea; nothing is built. No person has checked the sources.
- **Status history:**
  - 2026-12-17 raised by AI (claude-fable-5-2), not checked by a person

(i-063)=
### I-063 · Idea · proposed (2026-12-17)

**Diamond open access: journals that charge neither the reader nor the writer**

`osos/I-063` · audience: general · Journals paid for by universities, societies and public money, with no fee to read and no fee to publish.

- **Idea:** A diamond journal is open to read and asks no fee from the writer. Someone else carries the cost: a university, a scholarly society, a government, and a great deal of unpaid work. Such journals already exist in large numbers. A study in 2020 and 2021, ordered by the funders' group cOAlition S, surveyed 1,619 of them and listed 1,048 more that the main directory of open journals did not hold.
- **Problem addressed:** research is locked away from many of the people who need it (problem research-behind-paywalls): this is the one model here that removes both the reader's wall and the writer's fee.
- **Evidence:** Bosman, Frantsvåg, Kramer, Langlais and Proudman 2021, OA Diamond Journals Study, Part 1: Findings, https://doi.org/10.5281/zenodo.4558704 (the summary on Zenodo was read, not the full report). It describes the field as 'a wide archipelago of relatively small journals serving diverse communities'.
- **Limits:** The same summary names 'an economy that largely depends on volunteers, universities and government' and 'a mix of scientific strengths and operational challenges'. So the money is not secure and the work rests on people's free time. The journals are small, and a small journal counts for less in hiring and promotion, which pushes writers back to the costly ones. The study was ordered by funders who favour open access. No figure for the share of all articles was read.
- **Coordinator's notes:** An existing approach, written up from sources read on 2026-12-17 (AI: claude-fable-5-2). Saved as an idea; nothing is built. No person has checked the sources.
- **Status history:**
  - 2026-12-17 raised by AI (claude-fable-5-2), not checked by a person

(i-064)=
### I-064 · Idea · proposed (2026-12-17)

**Rights retention: the author keeps the right to share the accepted manuscript at once**

`osos/I-064` · audience: general · A funder or university requires authors to keep the right to post their accepted manuscript openly on the day it is published.

- **Idea:** Normally an author signs the rights to a paper over to the publisher, who then decides who may read it. With rights retention the author keeps enough rights to place the accepted manuscript (the text after peer review, before the publisher's layout) in a public repository under an open licence, on the day of publication. The group of funders called cOAlition S made this a grant condition: the manuscript carries a Creative Commons Attribution licence, with no waiting period.
- **Problem addressed:** research is locked away from many of the people who need it (problem research-behind-paywalls): the wall in front of the reader, also for papers in subscription journals.
- **Evidence:** cOAlition S, Rights Retention Strategy (https://www.coalition-s.org/rights-retention-strategy/, read 2026-12-17). The page says the prior licence or obligation takes 'legal precedence over any later Licence to Publish or Copyright Transfer Agreement', and that in July 2020 about 150 publishers were told of it.
- **Limits:** It helps only authors whose funder or university has such a rule; a researcher with no grant gains nothing. The claim of legal precedence is the funders' own; no court ruling and no count of how publishers responded was read. The free copy is the manuscript, not the final printed version. It removes no fee for the writer and does not pay for the work of publishing. It does nothing for a researcher whom a journal turns away because of sanctions.
- **Coordinator's notes:** An existing approach, written up from sources read on 2026-12-17 (AI: claude-fable-5-2). Saved as an idea; nothing is built. No person has checked the sources.
- **Status history:**
  - 2026-12-17 raised by AI (claude-fable-5-2), not checked by a person

(i-065)=
### I-065 · Idea · proposed (2026-12-17)

**Open science as civic technology**

`osos/I-065` · audience: general · OSOS is civic technology, and open science can be viewed as civic technology too. That opens room to innovate both in how open science is understood and in how it is built.

- **Idea:** The author: "The platform is civic technology, and open science can be viewed that way as well, and we can innovate in how we view it and how we implement it." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-066)=
### I-066 · Idea · proposed (2026-12-17)

**An idea outlives the person who brought it**

`osos/I-066` · audience: general · An idea is kept with its evidence and open questions, so someone can carry it on, even a hundred years later.

- **Idea:** The author: "We make it with a person behind it, but it is more than that: someone can bring the idea, and even a hundred years later someone else can work on it." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-067)=
### I-067 · Idea · proposed (2026-12-17)

**Each paper is a workspace: text, issues, questions, ideas, results, experiments, discussions**

`osos/I-067` · audience: general · Each paper has its text, issues, questions, ideas, results, experiments and discussions, on Git, built for researchers.

- **Idea:** The author: "A collaborative writing platform that is connected to Git under the hood. I can see a GitHub-like experience, but only for editor changes, and designed for researchers instead of developers. Each paper has its main text as the main branch, issues, questions, ideas, results, experiments and discussions, and other people can make a bug report, an issue finding." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-068)=
### I-068 · Idea · proposed (2026-12-17)

**Read first, edit on click: a paper's publication view, its wiki page and its project**

`osos/I-068` · audience: general · A paper opens as a reading view first, in proper publication format (a PDF-like view); Edit opens the editor. Each paper also has a Wikipedia-like page, plain and technical, and a project that corresponds to it.

- **Idea:** The author: "For them it is easy to open the paper as a view first, and clicking edit goes to the editor. Imagine a PDF view of the paper in proper publication format for researchers, a Wikipedia-like page for it too, plain and more technical, and a project corresponding to it." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-069)=
### I-069 · Idea · proposed (2026-12-17)

**A fork and a change request that asks for your claims**

`osos/I-069` · audience: general · Anyone can make their own copy of a paper with an easy flow, change it, and submit a request. The request asks for the claims the change makes, like a pull request whose description is a set of claims, and it should be easy to do.

- **Idea:** The author: "Make a fork easy with good UX: you change, then submit a request, and it asks for your claims, basically a pull request where the description is your claims, and it is easy to do." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-070)=
### I-070 · Idea · proposed (2026-12-17)

**Accommodate every kind of user, but start with what is manageable**

`osos/I-070` · audience: general · The platform wants to serve everyone, every kind of user and way of working, which is a lot. In practice it starts with what is manageable: an Overleaf-like editor, a paper view, and a text view with comments.

- **Idea:** The author: "The platform is very big because it wants to accommodate everyone, every UX and user type, which is a lot; practically we start with what is manageable: Overleaf-like, a paper view, a text view with comments." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-071)=
### I-071 · Idea · proposed (2026-12-17)

**What open science means, and how digital tools can do it**

`osos/I-071` · audience: general · What open science means, and how digital tools can do it

- **Idea:** The author: "What is open science? Science that is open. It is not closed science that only a few can access or that sits behind a paywall. It can also be called open if everyone can understand it (the democratic school), if it is collaborative and done in the open, and if everything is transparent: its history, its changes, its arguments. With digital infrastructure we can tackle these things and innovate, combining open-source methods with science, such as open-sourcing a paper so it can be updated when mistakes are found." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-072)=
### I-072 · Idea · proposed (2026-12-17)

**Recursive design: the platform's own design is open and improved together**

`osos/I-072` · audience: general · Recursive design: the platform's own design is open and improved together

- **Idea:** The author: "Practically we can do some of this, but we can collaborate to work towards the vision. The platform itself is open, so we can make it better together. The landing page needs to explain how the system works: the current design, and the nature of recursive design, that we can make it better together; the design of the system is open too." (The author, 2026-12-17, put into plain English; recorded from the author's messages by AI.)
- **Status history:**
  - 2026-12-17 raised by AI, not checked by a person

(i-073)=
### I-073 · Idea · proposed (2026-12-22)

**A personal teacher for everyone, in every language and culture**

`osos/I-073` · audience: general · A personal teacher for everyone, in every language and culture

- **Idea:** A teacher who can explain science in the learner’s language, draw on their culture and start with what they already know.
- **Status history:**
  - 2026-12-22 Reclassified from the author's learning problem. AI draft, not reviewed by a person.

(i-074)=
### I-074 · Idea · proposed (2026-12-22)

**Test claims about AI in the open**

`osos/I-074` · audience: general · Test claims about AI in the open

- **Raised by:** The author, 2026-12-22
- **Idea:** Publish the papers, prompts, model version, answers and scoring code together. Let anyone rerun the test and flag a summary that earned a point despite missing a warning. Keep both scores and the reason for the change.
- **Status history:**
  - 2026-12-22 Proposed by the author. AI draft, not reviewed by a person.

(i-075)=
### I-075 · Idea · proposed (2026-12-22)

**AI failures as research records**

`osos/I-075` · audience: general · AI failures as research records

- **Raised by:** The author, 2026-12-22
- **Idea:** Remove private details. Keep the question, the AI’s answer and the evidence that shows the error. Add what changed and the result of a repeat test, even when the error comes back.
- **Status history:**
  - 2026-12-22 Proposed by the author. AI draft, not reviewed by a person.

(i-076)=
### I-076 · Idea · proposed (2026-12-22)

**Humans and AI doing research together, in the open**

`osos/I-076` · audience: general · Humans and AI doing research together, in the open

- **Raised by:** The author, 2026-12-22
- **Idea:** Try it first on OSOS. Save the model and prompt beside every AI draft. A person checks each claim against its source. Keep the draft, the review and every correction so another reader can see which errors the reviewer caught or missed.
- **Status history:**
  - 2026-12-22 Proposed by the author. AI draft, not reviewed by a person.

(project-osos-engineering)=
## OSOS engineering

Records about how the OSOS platform is built: editors, hosting, build tools and fixes. Most are technical; a few describe something readers see or use (audience: feature).


(q-002)=
### Q-002 · Question · open (2026-12-09)

**Which writing and review editor?**

`osos/Q-002` · audience: technical · No editor is final. A hands-on comparison is running.

- **Raised by:** The author, twice: "idk i dont like fidus writer it doesnt feels like what i want" ([author's instructions](/provenance/direction.md) (2026-12-09T14:34:12)) and "maybe fidus is ok tho idk, be unbiased" ([author's instructions](/provenance/direction.md) (2026-12-09T14:37:32)).
- **Why it matters:** The author wants "overleaf like ui so easy to write and collaborate, but under the hood git version controlled" ([author's instructions](/provenance/direction.md) (2026-12-09T14:13:14)). The editor is where papers are written and reviewed ([D-002](#d-002)).
- **Current answer:** Open. Fidus Writer was the first candidate ([D-010](#d-010)). Overleaf Community Edition was researched: the free edition has no comments or track changes. A hands-on comparison of Fidus Writer, Nextcloud Collectives, Docmost and Overleaf CE is in progress.
- **Status history:**
  - 2026-12-09 Fidus Writer chosen as first candidate ([D-010](#d-010))
  - 2026-12-09T14:34:12 author doubts it; reopened
  - 2026-12-09T14:37:32 author asks for an unbiased comparison
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T14:34:12) and [author's instructions](/provenance/direction.md) (2026-12-09T14:37:32); [prompt 13-research-overleaf-ce-vs-fidus-with-git: Research Overleaf CE vs Fidus with Git](/provenance/prompts/13-research-overleaf-ce-vs-fidus-with-git.md); [prompt 18-install-editor-bake-off-side-by-side: Install editor bake-off side by side](/provenance/prompts/18-install-editor-bake-off-side-by-side.md)
  - Implemented by: [commits mentioning Q-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=Q-002)
  - Pages affected: [roadmap](roadmap.md), [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: reopens [D-010](#d-010)

(q-006)=
### Q-006 · Question · open (2026-12-09)

**ORCID login**

`osos/Q-006` · audience: technical · Does Fidus Writer's login system support ORCID as configured?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). ORCID sign-in comes from [D-003](#d-003).
- **Why it matters:** Reviewers should sign in without GitHub. ORCID is one of the planned ways.
- **Current answer:** Partly answered in the [process log](projects/osos/osos-process-log.md): ORCID login is supported by Fidus Writer's login system, and it needs an ORCID API client ID once the editor is hosted. Open until an editor is chosen ([Q-002](#q-002)).
- **Status history:**
  - 2026-12-09 recorded as open
  - 2026-12-09 support confirmed in the process log
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: related to [D-003](#d-003), [Q-002](#q-002)

(q-008)=
### Q-008 · Question · open (2026-12-09)

**Hosting**

`osos/Q-008` · audience: technical · Where does the server run, who pays, and what is the backup plan?

- **Raised by:** Written as an open question in the [process log](projects/osos/osos-process-log.md) by an AI worker (claude-sonnet-5-5). The author said a server may be needed: "we can also have a server if the design needs it because there need to be transparent" ([author's instructions](/provenance/direction.md) (2026-12-09T12:33:18)).
- **Why it matters:** The public record depends on the server staying up. Costs are public ([D-018](#d-018)).
- **Current answer:** Open. For now the static site and the read-only Git record run on the author's own server behind a public address ([D-009](#d-009)). Who pays: the author, per the design document. The backup plan: Not recorded.
- **Status history:**
  - 2026-12-09 recorded as open
  - 2026-12-09T16:39:10 public address set up ([D-009](#d-009))
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md)
  - Implemented by: not applicable, still open
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: related to [D-009](#d-009), [D-018](#d-018)

(i-001)=
### I-001 · Idea · proposed (2026-12-09)

**MCP server so AI assistants can navigate OSOS (read-only)**

`osos/I-001` · audience: feature · A public, read-only server that AI assistants can connect to.

- **Idea:** A read-only MCP (Model Context Protocol) server with tools to search pages, read a page in a language, list projects and records, and read history and provenance.
- **Problem addressed:** The author wanted people's AI assistants to help navigate and find related things (request C in [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)).
- **Depends on:** A public route (the author must add it with a script run with administrator rights); the built site data.
- **Status history:**
  - 2026-12-09T17:00:15 proposed
  - 2026-12-09 first read-only version built ([baf5c6b](https://ososcience.duckdns.org/git/osos/osos/commit/baf5c6b)); not yet publicly routed
- **Links:**
  - Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
  - Implemented by: first version: [baf5c6b](https://ososcience.duckdns.org/git/osos/osos/commit/baf5c6b)
  - Pages affected: [roadmap](roadmap.md)
  - Supersedes or revisits: none

(d-005)=
### D-005 · Decision · accepted (2026-12-09)

**MyST for the public site (PubPub ruled out)**

`osos/D-005` · audience: technical · The site is built with MyST Markdown.

- **Decision:** The public site is written in MyST Markdown and built to static HTML.
- **Context:** The platform needed a public site that reads from Git. The author said to use current tools: "basic idea is to use current tools and not reinvent the wheel" ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)).
- **Options considered:**
  - PubPub. Ruled out: its legacy service becomes read-only after 31 Dec 2026 ([process log](projects/osos/osos-process-log.md)).
  - Quarto. Named as an option in the initial plan ("MyST or Quarto"). Why not chosen: Not recorded.
  - MyST (chosen). Why over Quarto: Not recorded.
- **Reasons:**
  - **D-005/C1** PubPub cannot be used: its legacy service becomes read-only after 31 Dec 2026. Evidence: The [process log](projects/osos/osos-process-log.md) (tool research). Counter-claims: none recorded.
  - **D-005/C2** An existing tool that builds a static site from Markdown fits the author's rule to use current tools. Evidence: The author's rule ([author's instructions](/provenance/direction.md) (2026-12-09T12:30:51)). Why MyST rather than Quarto: Not recorded. Counter-claims: Quarto was named as an alternative in the initial plan. Not recorded.
- **How it was decided:** The AI coordinator researched and chose; the author had asked for research and for existing tools. Whether the author reviewed the choice: Not recorded.
- **Consequences:** Pages are MyST Markdown. Translation needed a tool that handles MyST ([D-008](#d-008)).
- **Status history:**
  - 2026-12-09 accepted
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md); [prompt 01-build-myst-public-site-skeleton: Build MyST public site skeleton](/provenance/prompts/01-build-myst-public-site-skeleton.md)
  - Implemented by: [commits mentioning D-005](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-005)
  - Pages affected: [OSOS method](projects/osos/osos-method.md), [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: none

(d-006)=
### D-006 · Decision · accepted (2026-12-09)

**One public Git repository per project**

`osos/D-006` · audience: technical · Every project's history is public in its own repository.

- **Decision:** Each project has its own public Git repository, and the site is built from them.
- **Context:** The author found that revisions on the first site were not transparent.
- **Options considered:**
  - No Git, files edited in place. Against: the author: "here revisions are not transparent" ([author's instructions](/provenance/direction.md) (2026-12-09T13:16:24)).
  - One repository for everything. Not recorded as considered.
  - One repository per project (chosen).
- **Reasons:**
  - **D-006/C1** Revisions on the first site were not transparent without Git. Evidence: The author: "here revisions are not transparent" ([author's instructions](/provenance/direction.md) (2026-12-09T13:16:24)). Counter-claims: none recorded.
  - **D-006/C2** Each project, including the study, needs its own repository. Evidence: The author requested a separate repository for the study. Counter-claims: none recorded.
- **How it was decided:** The author decided in conversation. an AI worker (claude-sonnet-5-5) built the repositories ([prompt 08-git-repo-and-forgejo-for-transparency: Git repo and Forgejo for transparency](/provenance/prompts/08-git-repo-and-forgejo-for-transparency.md) and [prompt 10-create-project-1-git-repository: Create project #1 Git repository](/provenance/prompts/10-create-project-1-git-repository.md)).
- **Consequences:** The first research project's pages come from its own repository at build time. The history of the study before 2026-12-09 stays private until the paper is published.
- **Status history:**
  - 2026-12-09T13:26:32 decided
  - 2026-12-09 extended by [D-017](#d-017) (every project)
  - 2026-12-12 the author: the history of the study and its code will be added to the project's repository, so that researchers can see how the work was done. This replaces "the history before 2026-12-09 stays private until the paper is published". Before it goes public, the history is checked for personal names and emails in commit metadata, secrets, raw tweets, usernames and local paths (AI draft; not confirmed by a person)
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:26:32); [prompt 10-create-project-1-git-repository: Create project #1 Git repository](/provenance/prompts/10-create-project-1-git-repository.md); [process log](projects/osos/osos-process-log.md)
  - Implemented by: [commits mentioning D-006](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-006); [c5a08ec](https://ososcience.duckdns.org/git/osos/osos/commit/c5a08ec)
  - Pages affected: [projects](projects.md), [OSOS process log](projects/osos/osos-process-log.md)
  - Supersedes or revisits: extended by [D-017](#d-017)

(d-008)=
### D-008 · Decision · accepted (2026-12-09)

**Localization with gettext and po4a, served at /en and /fa**

`osos/D-008` · audience: technical · Translations are PO files; English is the source.

- **Decision:** English MyST pages are the source. Translations are gettext PO files extracted and merged with po4a, served under /en and /fa. Untranslated text falls back to English.
- **Context:** The first Farsi version was a hand-copied second site. The author called it "badly implemented" and said "eng to fa goes to localhost dude proper" ([author's instructions](/provenance/direction.md) (2026-12-09T16:45:16)).
- **Options considered:**
  - The hand-copied Farsi site (replaced). Against: wrong language and direction attributes; the language switch always went to the home page.
  - mdpo, po4a or translate-toolkit, tested on three hard pages ([prompt 20-proper-i18n-for-site-gettext-po: Proper i18n for site (gettext/PO)](/provenance/prompts/20-proper-i18n-for-site-gettext-po.md)). po4a was chosen. Why po4a won the test: Not recorded.
  - Sphinx with sphinx-intl for both languages. The fallback if no tool worked. Not used.
- **Reasons:**
  - **D-008/C1** The hand-copied Farsi site had the wrong `lang` and direction, no hreflang, and a switch that always went to the home page. Evidence: The current-state check in [prompt 20-proper-i18n-for-site-gettext-po: Proper i18n for site (gettext/PO)](/provenance/prompts/20-proper-i18n-for-site-gettext-po.md). Counter-claims: none recorded.
  - **D-008/C2** Segment-level gettext PO files in Git are the standard way to translate, with fallback to English. Evidence: Same prompt. The spike report that compared the tools is not saved. Counter-claims: Which tool: mdpo, po4a or translate-toolkit. Addressed: po4a was chosen after a spike; why it won is Not recorded.
- **How it was decided:** An AI worker ran a spike and chose (the report is not saved). The author asked for it, and whether the author reviewed the choice: Not recorded.
- **Consequences:** Every page needs a translation upkeep step. Stale translations are marked. Under [D-021](#d-021) Farsi work is paused.
- **Status history:**
  - 2026-12-09T16:37:58 task started
  - 2026-12-09 accepted ([f566bcd](https://ososcience.duckdns.org/git/osos/osos/commit/f566bcd))
  - 2026-12-09 paused by [D-021](#d-021) (English first)
- **Links:**
  - Source: [prompt 20-proper-i18n-for-site-gettext-po: Proper i18n for site (gettext/PO)](/provenance/prompts/20-proper-i18n-for-site-gettext-po.md)
  - Implemented by: [commits mentioning D-008](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-008); [f566bcd](https://ososcience.duckdns.org/git/osos/osos/commit/f566bcd)
  - Pages affected: [translations](translations.md), [how it works](how-it-works.md)
  - Supersedes or revisits: limited by [D-021](#d-021)

(d-009)=
### D-009 · Decision · accepted (2026-12-09)

**Public hosting: static site and read-only Git record; editors stay private while testing**

`osos/D-009` · audience: technical · Only the finished site and the Git history are public.

- **Decision:** Only the static site and a read-only Git record are public, at the author's own domain. The editors and the dashboard stay private while testing.
- **Context:** The author had a subdomain ready and asked to put the project on the web.
- **Options considered:**
  - Keep everything local. Against: the author wanted it on the web.
  - Public static site and Git record, editors private (chosen). Why editors stay private: Not recorded.
- **Reasons:**
  - **D-009/C1** The project can go on the web at the author's own domain. Evidence: The author: "we can also bring the project with duckdns to web with ssl" ([author's instructions](/provenance/direction.md) (2026-12-09T16:39:10)). Counter-claims: none recorded.
  - **D-009/C2** Editors and the dashboard stay private while testing. Evidence: Not recorded. Counter-claims: none recorded.
- **How it was decided:** The author asked for the web address; the AI coordinator set the scope ("Coordinator update" in [prompt 20-followup-1: Public hosting URLs and learn/ in build](/provenance/prompts/20-followup-1.md)).
- **Consequences:** Public pages must not link to private tools ([P-002](#p-002)). OSOS accounts are free and do not grant access to private tools ([Q-013](#q-013)).
- **Status history:**
  - 2026-12-09T16:39:10 asked by the author
  - 2026-12-09 accepted
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:39:10); [prompt 20-followup-1: Public hosting URLs and learn/ in build](/provenance/prompts/20-followup-1.md)
  - Implemented by: [commits mentioning D-009](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-009)
  - Pages affected: [roadmap](roadmap.md), [how it works](how-it-works.md)
  - Supersedes or revisits: none

(d-010)=
### D-010 · Decision · accepted (2026-12-09)

**Fidus Writer chosen as first editor candidate**

`osos/D-010` · audience: technical · A first candidate to test, not a final choice. Reopened by [Q-002](#q-002).

- **Decision:** Fidus Writer is the first editor candidate to test.
- **Context:** The author wanted an Overleaf-like editor with Git underneath, and had asked for research.
- **Options considered:**
  - Fidus Writer (chosen as candidate). For: the initial plan says "Fidus Writer leads".
  - Overleaf Community Edition. Against: the free edition has no comments or track changes.
  - Nextcloud Collectives and Docmost. Compared later ([Q-002](#q-002)). Reasons: Not recorded.
- **Reasons:**
  - **D-010/C1** Fidus Writer leads on the research criteria (real-time editing, comments, citations, export). Evidence: The initial plan ("Fidus Writer leads") and the [process log](projects/osos/osos-process-log.md). Details: Not recorded. Counter-claims: The author did not like it (14:34:12). Addressed: an unbiased comparison was requested ([Q-002](#q-002)).
- **How it was decided:** The AI coordinator chose it after research. The author then said he did not like it (14:34:12) and asked for an unbiased comparison (14:37:32) ([prompt 17-followup-1: Include Fidus Writer on equal terms](/provenance/prompts/17-followup-1.md)).
- **Consequences:** A local test install of Fidus Writer 4.1.23 exists. The comparison continues.
- **Status history:**
  - 2026-12-09 chosen as candidate
  - 2026-12-09T14:34:12 doubted by the author
  - 2026-12-09 reopened by [Q-002](#q-002)
- **Links:**
  - Source: [process log](projects/osos/osos-process-log.md); [author's instructions](/provenance/direction.md) (2026-12-09T14:34:12) and [author's instructions](/provenance/direction.md) (2026-12-09T14:37:32); [prompt 17-followup-1: Include Fidus Writer on equal terms](/provenance/prompts/17-followup-1.md)
  - Implemented by: [commits mentioning D-010](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-010)
  - Pages affected: [OSOS process log](projects/osos/osos-process-log.md), [roadmap](roadmap.md)
  - Supersedes or revisits: reopened by [Q-002](#q-002)

(project-wlf)=
## OSOS: Technical issues (how the platform was fixed)

Things that broke or fell short while building the platform. They are not problems of the world or of the research, so they are not on the public idea map; they stay here so the history of how OSOS was fixed is complete. Kind **P** (the ids never change); the kind is "issue".

(p-001)=
### P-001 · Issue · resolved (2026-12-09)

**Language switch crashed**

`osos/P-001` · audience: feature · Clicking the language link showed an error page.

- **What happened:** The author: "farsi crashes" ([author's instructions](/provenance/direction.md) (2026-12-09T13:25:18)). Clicking the Farsi link showed "Unexpected Error Occurred — No result found for routeId routes/$" and a React hydration error ([prompt 09-followup-5: Fix Farsi crash; lead with ideals not layers](/provenance/prompts/09-followup-5.md)).
- **Impact:** Readers could not reach the Farsi site by the switch.
- **Fix:** The English app treated the link as an internal route. The fix: force a full page load with absolute URLs, then check by clicking in a headless browser in both directions. Later replaced by the proper localization of [D-008](#d-008).
- **Status history:**
  - 2026-12-09T13:25:18 reported
  - 2026-12-09T13:25:57 fix prompted
  - 2026-12-09 resolved
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:25:18); [prompt 09-followup-5: Fix Farsi crash; lead with ideals not layers](/provenance/prompts/09-followup-5.md)
  - Implemented by: [commits mentioning P-001](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-001)
  - Pages affected: [translations](translations.md)
  - Supersedes or revisits: none

(p-002)=
### P-002 · Issue · resolved (2026-12-09)

**Public pages linked to local addresses**

`osos/P-002` · audience: technical · Contribution pages pointed to addresses that only work on the author's machine.

- **What happened:** The author: "dude ways to contribute with local address? bruh? say we are testing things" ([author's instructions](/provenance/direction.md) (2026-12-09T16:42:34)) and "eng to fa goes to localhost dude proper" ([author's instructions](/provenance/direction.md) (2026-12-09T16:45:16)).
- **Impact:** Public readers hit dead links to the author's private editor.
- **Fix:** Every local address was removed from the public pages. A testing-phase notice was added to every page. Checked by grepping the sources and the built HTML for local addresses ([prompt 20-followup-3: Testing-phase wording; no local addresses](/provenance/prompts/20-followup-3.md); [prompt 20-followup-1: Public hosting URLs and learn/ in build](/provenance/prompts/20-followup-1.md)). The count reported by the worker: Not recorded.
- **Status history:**
  - 2026-12-09T16:42:34 reported
  - 2026-12-09 resolved
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:42:34) and [author's instructions](/provenance/direction.md) (2026-12-09T16:45:16); [prompt 20-followup-3: Testing-phase wording; no local addresses](/provenance/prompts/20-followup-3.md)
  - Implemented by: [commits mentioning P-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-002); [f566bcd](https://ososcience.duckdns.org/git/osos/osos/commit/f566bcd)
  - Pages affected: [contribute](contribute.md), [governance](governance.md)
  - Supersedes or revisits: none

(p-003)=
### P-003 · Issue · resolved (2026-12-09)

**The Git record failed to load its files under /git/**

`osos/P-003` · audience: technical · The forge pages showed an asset error when served under a path.

- **What happened:** The author pasted the error: "Failed to load asset files ... Please make sure the asset files can be accessed" ([author's instructions](/provenance/direction.md) (2026-12-09T16:44:29)).
- **Impact:** The public Git record was unusable.
- **Fix:** Not recorded. No prompt for the fix is saved.
- **Status history:**
  - 2026-12-09T16:44:29 reported
  - 2026-12-09 resolved
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:44:29)
  - Implemented by: [commits mentioning P-003](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-003)
  - Pages affected: [how it works](how-it-works.md)
  - Supersedes or revisits: none

(p-004)=
### P-004 · Issue · open (2026-12-09)

**Level-tab explainers and the Learn view are bad UX**

`osos/P-004` · audience: feature · Readers must pick a level before reading, and there is a second navigation system. Fix: [D-011](#d-011).

- **What happened:** The explainer pages show the same explanation in tabs for five audience levels, and a separate Learn view exists (built in prompts 07, 11 and 15). The author said the UX is the priority: "THINK IN TERMS OF UX" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)). The specific complaint about the tabs is in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Impact:** A reader has to choose a level before getting any value. A second app competes with the main site. The design document names both as breaking its UX rules 2 and 6 ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 9).
- **Fix:** Retire the level tabs and the Learn view: [D-011](#d-011). Not done yet.
- **Status history:**
  - 2026-12-09 raised
  - 2026-12-09 fix accepted for the next build ([D-011](#d-011))
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T17:03:14); the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: [OSOS explainer](projects/osos/osos-explainer.md), Learn view
  - Supersedes or revisits: addressed by [D-011](#d-011)

(p-005)=
### P-005 · Issue · open (2026-12-09)

**Explanations need narrated video**

`osos/P-005` · audience: feature · The explainers are text and diagrams. The target format is narrated video.

- **What happened:** The explanations exist as text and images. An early video exists and was marked outdated in commit [3ac331e](https://ososcience.duckdns.org/git/osos/osos/commit/3ac331e). The author wrote earlier: "ALSO VIDEO WILL FIND A WAY LATER TO MAKE IT BETTER" ([author's instructions](/provenance/direction.md) (2026-12-09T14:13:14)). The request for narrated video is in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Impact:** Understanding by everyone is the platform's hardest requirement (principle 3 in the [design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 2). Not recorded: any measurement of how well the text explains.
- **Fix:** A research project, `video-explanations`, compares at least three pipelines on the same 60 to 90 second video ([design document](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/docs/DESIGN.md), section 3). Not started. See [Q-014](#q-014).
- **Status history:**
  - 2026-12-09 raised
  - 2026-12-09 research project proposed in the design document
- **Links:**
  - Source: [author's instructions](/provenance/direction.md) (2026-12-09T14:13:14); the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: [OSOS explainer](projects/osos/osos-explainer.md)
  - Supersedes or revisits: related to [Q-014](#q-014)

(p-006)=
### P-006 · Issue · open (2026-12-09)

**The sidebar project list does not make sense**

`osos/P-006` · audience: feature · The sidebar does not show projects in a way readers can follow. Fix: [D-014](#d-014) and [D-015](#d-015).

- **What happened:** The author reported it in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)). Exactly what was confusing: Not recorded. The sidebar currently mixes numbered project names (project #0, project #1) with page lists.
- **Impact:** Not recorded. The author's general rule is: "if I want to find the paper it should be easy ... navigation should be easy" ([author's instructions](/provenance/direction.md) (2026-12-09T17:03:14)).
- **Fix:** List each project by title, with only its own pages beneath it ([D-014](#d-014), [D-015](#d-015)). Not done yet.
- **Status history:**
  - 2026-12-09 raised
  - 2026-12-09 fix accepted for the next build
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: not implemented yet
  - Pages affected: every page (sidebar)
  - Supersedes or revisits: addressed by [D-014](#d-014), [D-015](#d-015)

(p-007)=
### P-007 · Issue · resolved (2026-12-09)

**Static SVG idea maps are not interactive**

`osos/P-007` · audience: feature · The idea maps were pictures: no zoom, no search, no way to follow a link without leaving the page. Resolved by [D-023](#d-023).

- **What happened:** The first idea map ([D-013](#d-013)) was built as static SVG pictures. The author rejected them in the author's instructions of 2026-12-09 (evening; the verbatim text is not yet in the [instructions log](/provenance/direction.md)): "the idea maps need to be interactive, not just a screenshot." The author said at the same time that the project dashboard "doesn't make sense in the UI we have now; it needs another web service."
- **Impact:** A reader could not search, filter, zoom or explore a neighbourhood. A static page cannot give a usable projects dashboard either. Not recorded in more detail.
- **Fix:** A separate interactive application, OSOS Explorer ([D-023](#d-023)).
- **Status history:**
  - 2026-12-09 raised
  - 2026-12-09 resolved by [D-023](#d-023)
- **Links:**
  - Source: the author's instructions of 2026-12-09 (evening)
  - Implemented by: [D-023](#d-023)
  - Pages affected: [idea map](idea-map.md), [projects](projects.md)
  - Supersedes or revisits: addressed by [D-023](#d-023); revisits [D-013](#d-013)

## wlf-propaganda: Woman Life Freedom propaganda

Questions, problems, ideas and decisions for the [Woman Life Freedom propaganda](projects/wlf-propaganda/wlf-overview.md) project. IDs belong to this project, for example `wlf-propaganda/P-001`.

(wlf-propaganda-p-001)=
### P-001 · Problem · open (2026-12-09)

**The WLF tweet data are not labelled**

`wlf-propaganda/P-001` · audience: general · No tweet in the dataset has a human label for propaganda technique or ideology. Only a few hundred hashtags were labelled by hand.

- **What happened:** The study method was built for an unlabelled dataset and names "the dataset’s lack of labels" as a main challenge ([Chapter 5](projects/wlf-propaganda/wlf-paper-5-propaganda-analysis.md)). The author labelled a few hundred hashtags, not tweets. An attempt to label tweets with a ChatGPT-assisted tool labelled about 350 tweets in three weeks and was dropped, because several labellers must agree and there were not enough resources ([Method](projects/wlf-propaganda/wlf-method.md)). The author, 2026-12-09: "I could then have a proposal to label data, cost x, as part of a methodology proposal to conduct research on dataset" (the verbatim text is not yet in the [instructions log](/provenance/direction.md)).
- **Impact:** The hashtag labels cannot be checked against tweets, and no model can be trained or tested on labelled Persian tweets. The study lists labelling tweets by propaganda technique as future work ([Chapter 7](projects/wlf-propaganda/wlf-paper-7-discussion.md)), and the planned revisions include hand-labelling a few hundred tweets ([Method](projects/wlf-propaganda/wlf-method.md)).
- **Fix:** Proposed: [Label the WLF tweet dataset](proposals/wlf-labelling.md), part of [Research methodology for the WLF dataset](proposals/wlf-research-methodology.md). Not started.
- **Status history:**
  - 2026-12-09 raised from the author's instructions and the study
- **Links:**
  - Source: the author's instructions of 2026-12-09; [Chapter 5](projects/wlf-propaganda/wlf-paper-5-propaganda-analysis.md); [Method](projects/wlf-propaganda/wlf-method.md)
  - Implemented by: not implemented yet
  - Pages affected: [Method](projects/wlf-propaganda/wlf-method.md), [Data and code](projects/wlf-propaganda/wlf-data.md)
  - Supersedes or revisits: none

<!-- provenance-footer -->
