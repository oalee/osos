---
title: "Carrying ideas further: open science as civic technology"
subtitle: "A view, a design, and an honest first attempt"
short_title: "Open science as civic technology"
date: 2026-12-17
license: CC-BY-4.0
keywords: [open science, civic technology, peer review, version control, digital democracy, open-source governance, continuity of ideas]
options:
  provenance:
    made_by: "AI: claude-fable-5-2, from the author's direction"
    human_reviewed: false
---

# Carrying ideas further: open science as civic technology

**Draft, written with AI from the author's ideas; not yet approved by the author.** (Drafted by claude-fable-5-2; no person has reviewed it.) Conceptual paper with a design case · 17 December 2026 · CC BY 4.0 · Working title was "Open science as civic technology"; the longer title is a proposal (see the notes file).

An earlier version of this paper was drafted by another AI (OpenAI Codex) on the same day, from the same author's direction. Section 11 says what is kept from it and credits it.

## Abstract

Open science is usually described as a set of things made open: articles, data, code, reviews. This paper argues that it is better understood as a civic process: a public procedure by which people bring claims, give evidence, raise doubts, answer them with reasons, and pick up work that others left. On that view, the software and rules that carry the procedure are civic technology, and they can be designed, criticised and changed like any other public institution. The paper has three parts. The first reviews what exists: how research is published, reviewed and corrected today, where ideas and doubts are lost, and who can take part, drawing on the literature on open science, open peer review and versioned publishing, digital democracy and open-source governance. The second states the view, including one idea that the reviewed literature treats only in passing: that an idea should outlive the person who brought it, so the public record should keep who brought it, who doubted it, who carried it on, and why. The third describes an implementation: a change request whose description is a list of claims, issue findings raised on a paper, a four-step "life strip" (Brought, Evidence, Doubted, Carried on), roles with a route of appeal, and recursive design: the platform's own design, code and rules are open to the same process as the papers on it. The working definition of open science is the human author's own, related here to the five schools of Fecher and Friesike and to UNESCO's Recommendation. One small platform, OSOS, is described as a first attempt, with what exists, what is planned and what failed as of 17 December 2026. No field trial is reported. The paper states what would falsify the view and proposes an evaluation that separates the features.

## Lay summary

When a scientist publishes a paper, most of the work around it stays out of sight: the doubts of the reviewers, the reasons an idea was rejected, the questions nobody could answer yet. If the scientist stops, the idea often stops too. This paper asks what science would look like if it were run more like a good public process, where anyone can raise a doubt, everyone can see the answer, and the record keeps who brought an idea, who doubted it and who carried it on. A real example: in 1912 Alfred Wegener proposed that the continents move. Most experts rejected it, partly for a good reason. He died in 1930. Others carried the idea on, and new measurements from the mid-1950s convinced most scientists. We describe tools that could make such a chain visible for every idea, a small website that has started to build them, and how one could test honestly whether they help. Nothing here has been tested on real users yet.

## 1. Introduction

A reader who doubts a sentence in a published paper has few options. She can write to the authors, who may not answer. She can write a comment that sits apart from the paper. She cannot usually see whether a reviewer raised the same doubt before publication, because the reviews were, in the words of eLife's editors, "discarded once a decision is made" [12, section "The urgent need to fix science publishing"]. If she is not a researcher, she may not be able to read the paper at all.

Much has been built to change this: open access, open data, public reviews, versioned papers, platforms where a paper is edited like software. Section 3 reviews that work. This paper adds two things to it.

**A view.** Open science can be read as a civic process and its infrastructure as civic technology. The question "is this paper open?" becomes "what can a person do with a claim here, and what must the people responsible do in return?" One part of the view concerns time: an idea should be able to outlive the person who brought it, and the record of who brought it, who doubted it and who carried it on is itself a public good (the author's idea, recorded as I-066 in the project's public decisions record; see section 4.3).

**An implementation.** Five connected elements: a change request that states its claims; issue findings on a paper; a life strip that shows where any item stands (Brought, Evidence, Doubted, Carried on); roles with a duty to answer and a route of appeal; and recursive design, the author's term for a platform whose own design is open to the same mechanisms, so that the people who use it improve it together (record I-072).

{~~The paper does not report that any of this works. It reports one early attempt honestly (section 6), says what would count against the view (section 7), and proposes how to test it (section 8).~>The paper does not report that any of this works. It reports one early attempt (section 6), says what would count against the view (section 7), and proposes how to test it (section 8).~~}{>>s23224e<<}

## 2. Method

This is a conceptual paper with one design case. Its claims are of three kinds, and each is supported differently.

1. **{==Claims about what exists** (section 3) rest on sources read for this paper on 17 December 2026. Appendix A lists, for each source, what was read: the full text, selected sections, or only an abstract. A source that could not be read is not cited. Every DOI in the reference list was resolved through the Crossref API on the same day (one arXiv DOI through DataCite). Quotations give a section, paragraph or page.==}{>>cbvhlb<<}
2. **Claims about the design case** (section 6) rest on the public repository and public pages of OSOS as they stood on 17 December 2026, and on the project's own design and review documents. Counts were taken by running the project's tools or reading its files that day. The worked example uses only public, aggregate descriptions of one study; no post, account or private review material is used.
3. **Claims of the view and the design** (sections 4 and 5) are proposals. They are argued, not demonstrated.

The cases in section 3 were chosen because each makes one decision visible: who may speak, who must answer, who decides, what is kept. They are not a systematic review, and the selection favours cases with open documentation in English.

**Who wrote this.** The text was drafted by an AI language model from the direction of a human author, who is the first researcher on OSOS and writes under a pen name. No person has reviewed it. The model selected and read the sources through automated retrieval; where it read only parts, Appendix A says so. A reader should treat every summary of a source as needing a human check against the original.

## 3. What exists today

### 3.1 What "open science" means

**The working definition.** This paper starts from the definition given by its human author on 17 December 2026 (record I-071 in the project's public decisions record; put into plain English there from the author's messages):

> "What is open science? Science that is open. It is not closed science that only a few can access or that sits behind a paywall. It can also be called open if everyone can understand it (the democratic school), if it is collaborative and done in the open, and if everything is transparent: its history, its changes, its arguments. With digital infrastructure we can tackle these things and innovate, combining open-source methods with science, such as open-sourcing a paper so it can be updated when mistakes are found."

The author adds a practical clause (record I-072): "Practically we can do some of this, but we can collaborate to work towards the vision. The platform itself is open, so we can make it better together."

Read as a definition, this has five elements and one stance:

1. **Not closed.** Science that is not reserved for a few and does not sit behind a paywall.
2. **Open to understand.** Access to a file is not enough; a person must be able to understand what it says.
3. **Collaborative and done in the open.** The work, and not only its result, is visible while it is done, and others can join it.
4. **Transparent in everything: its history, its changes and its arguments.** This is the widest element. It asks for the record of how a claim came to be, how it was altered and what was said for and against it.
5. **Carried by digital infrastructure and open-source methods.** The example is the definition's own: a paper that is open-sourced so that it is updated when mistakes are found.

The stance is that the definition describes a direction. A project does parts of it and works with others towards the rest, and the platform that carries it is open to the same improvement (recursive design, section 5.7).

The definition is the author's. What follows, relating it to the literature, is this paper's reading and has not been checked by the author.

**Against the five schools.** Fecher and Friesike call open science "an umbrella term that encompasses a multitude of assumptions about the future of knowledge creation and dissemination" and sort the discourse into five schools: infrastructure (technological architecture), public (accessibility of knowledge creation), measurement (alternative impact measurement), democratic (access to knowledge) and pragmatic (collaborative research) [2, abstract]. The schools describe motivations, and they can pull apart: a platform may serve the infrastructure school well while doing nothing for the public school.

| Element of the author's definition | School in Fecher and Friesike [2] | Note |
|---|---|---|
| Not closed, no paywall | Democratic (access to knowledge) | A direct match |
| Open to understand | Public (accessibility of knowledge creation, which in their account includes the comprehensibility of the result) | The author names the democratic school here. In Fecher and Friesike's scheme, understanding belongs to the public school and access to the democratic one. The author's wording joins the two: access that a person cannot understand is not yet access. The paper keeps the author's point and notes the difference in labels |
| Collaborative, done in the open | Pragmatic (collaborative research) and public (the research process made accessible) | |
| Transparent history, changes, arguments | No school of its own | The schools are sorted by motive, and none has the record of changes and arguments as its aim. It is the element this paper develops most (sections 3.3, 4.3, 5.1) |
| Digital infrastructure, open-source methods | Infrastructure (technological architecture) | For the author it is the means to the other four, not a fifth goal |
| (not named) | Measurement (alternative impact measurement) | Absent from the author's definition. Section 4.3 touches it through credit for doubts and continuations, but the paper does not treat measurement |

**Against UNESCO.** UNESCO's 2021 Recommendation defines open science as "an inclusive construct that combines various movements and practices aiming to make multilingual scientific knowledge openly available, accessible and reusable for everyone, to increase scientific collaborations and sharing of information for the benefits of science and society, and to open the processes of scientific knowledge creation, evaluation and communication to societal actors beyond the traditional scientific community" [1, para. 6]. The two definitions agree on access ("openly available, accessible and reusable for everyone"), on collaboration, and on opening the processes and not only the outputs, which is the author's "done in the open". They differ in three places. UNESCO adds multilingualism, which the author's "everyone can understand" implies without naming. UNESCO names dialogue with other knowledge systems and sets limits on openness (below), on which the author's definition is silent. And the author's definition is more specific than UNESCO's on one point: it asks for the history, the changes and the arguments to be open, and it names a mechanism, the open-sourced paper that is corrected when a mistake is found. The Recommendation names "open engagement of societal actors" and "open dialogue with other knowledge systems" among its pillars [1, paras. 10 and 11], and it does not equate openness with exposure: access should be "as open as possible", with restrictions that are "proportionate and justified" [1, para. 8].

**Limits.** Two sets of data principles mark the tension between openness and control, which a definition that begins with "not closed" must keep in view. The FAIR principles ask that data be findable, accessible, interoperable and reusable, and they allow controlled access: a retrieval protocol may include "an authentication and authorization procedure, where necessary" [3, Box 2, A1.2]. The CARE principles for Indigenous data governance were written to complement FAIR's data-centred approach with principles that are "people- and purpose-oriented": collective benefit, authority to control, responsibility, ethics [4, abstract]. Openness in the first sense does not supply permission in the second.

### 3.2 How research is published, reviewed and corrected

**The problem that drove reform.** Ioannidis argued in 2005 that under common conditions of small studies, flexible analysis and competition, "most claimed research findings are false" [5, introduction]. A decade later a collaboration repeated 100 studies from three psychology journals: 97% of the originals had reported statistically significant results and 36% of the replications did [7, abstract; only the abstract was read]. Munafò and colleagues list the threats along the research cycle (low power, flexible analysis, hypothesising after the results are known, publication bias) and note that whether "crisis" is the right word "is debatable" [6, introduction and figure 1]. What the evidence does show is that the published record over-represents positive results, and that the route by which errors are corrected is slow.

**Reviewing the question before the answer.** Registered Reports are publications "in which study proposals are peer reviewed and pre-accepted before research is undertaken" [9, abstract; only the abstract was read]. Scheel and colleagues compared the first hypothesis in 71 Registered Reports with 152 standard reports in psychology and found "96% positive results in standard reports, but only 44% positive results in Registered Reports" [8, abstract]. Chambers and Tzavella caution that the format is "not a universal solution for irreproducibility" [9, abstract]. For this paper the point is structural: the format moves the decision to a moment when doubts can still change the work, and it makes a null result publishable.

**Opening the review.** "Open peer review" has no single meaning. Ross-Hellauer found 122 definitions in the literature, forming "22 distinct configurations of seven traits", and proposed treating the phrase as "an umbrella term for a number of overlapping ways that peer review models can be adapted in line with the aims of Open Science" [10, abstract]. The traits include open identities, open reports (reviews "published alongside the relevant article") and open participation ("the wider community are able to contribute to the review process") [10, section on the schema of traits]. They are independent. A platform can publish reports while hiding names, which is the combination section 6 describes.

**Separating review from the publishing decision.** F1000Research publishes an article after checks and before review; reviewers' "reports and names are published alongside the article", each with a status (Approved, Approved with Reservations, Not Approved), and "all versions of an article are linked and independently citable" [16, "How it Works"]. In 2022 eLife announced it was "eliminating accept/reject decisions after peer review": every paper sent for review is published as a Reviewed Preprint with the reviews and a short assessment, authors may answer and revise, and the paper keeps "a DOI that will remain constant over versions" [12, impact statement and section "Reviewed Preprints at eLife"]. The editors state a principle this paper adopts: "Works of science should be reviewed by multiple relevant groups and individuals throughout their useful lifespan" [12, section "What the future of science publishing should look like"]. Tennant and colleagues survey this wave of "decoupling" experiments at length [11, section 1.1.3].

**Publishing the parts.** Octopus breaks the paper into eight linked publication types, from a research problem and a hypothesis through methods, results and analysis to peer review. It describes itself as acting "like a 'patent office' to record who has done what and when"; publications "are linked, forming branching chains"; a reader can raise a "red flag" that appears on the publication at once [15, About page and FAQ]. Of the systems reviewed here it is the closest to a record of the kind this paper argues for. It records priority and linkage; it does not, on the pages read, describe who must answer a flag or how a decision is appealed.

**Writing papers as software is written.** Manubot manages a manuscript in Git: "the official version of the manuscript is forked by individual contributors, creating a copy they can freely modify", and changes return as pull requests that anyone can comment on [13, section on collaborative writing]. The Journal of Open Source Software runs its whole review in a public issue tracker, where "interactions between authors, reviewer(s), and editor proceed in the open" [14, section "Open peer review on GitHub"]. Tennant and colleagues note that GitHub holds features that "might be transferable to a system of peer review", naming openness, version control and a "system of accreditation and attribution for contributions" [11, section 3.4]. On the web layer, the W3C Web Annotation Data Model gives "a structured model and format to enable annotations to be shared and reused across different hardware and software platforms" [17, abstract], so a doubt attached to a sentence need not be locked into one site.

A pull request is, in GitHub's words, one of the "proposals to merge code changes into a project" [28]. These tools show the proposal mechanism works for manuscripts among people who already use Git. They ask the contributor to describe a change. They do not ask what the change claims.

### 3.3 Where ideas and doubts get lost

Three kinds of loss can be named from the sources above.

*Doubts are lost at the decision.* In the standard model the reviews are written for the editor and then discarded [12]. A rejected paper leaves no public trace of why.

*Negative results are lost before publication.* The gap between 96% and 44% positive results [8] is a measure of what the standard literature does not contain.

*Ideas are lost when attention moves on.* Ke and colleagues analysed 22 million papers over more than a century and found that delayed recognition "is not exceptional": there is "a continuous spectrum" of papers that lie unnoticed for years and are then taken up, often in a different discipline from the one they were published in [29, abstract and significance statement; the full text was not read]. Their finding has two sides. Ideas do get carried on after long gaps, so a durable record matters. The paper as a unit preserves the claim; it does not preserve the doubts that met it or the reasons it was set aside.

**A historical case.** On 6 January 1912 Alfred Wegener, a meteorologist, presented to a geological meeting in Frankfurt the idea that the continents had once been joined and had moved apart; his book followed in 1915 [34, section "Just a few months later…"]. The idea was not wholly new: the fit of the coastlines had been remarked on centuries earlier, and an American geologist had published a similar theory in 1910 that "most of his colleagues had simply ignored" [34, "The Wrath of Science"; 35]. Wegener brought evidence from several fields: matching fossils and rock formations across oceans, and traces of ancient climates that made sense only if the continents had been elsewhere [35].

The doubt had two parts, and the record should keep them apart. One was a reasoned objection: nobody could name a force that would move a continent. The US Geological Survey's account says the geophysicist Harold Jeffreys "argued correctly that it was physically impossible for a large mass of solid rock to plow through the ocean floor without breaking up" [35, "Historical perspective"]. Wegener agreed that the question was open. In his last revision (1929) he wrote: "The Newton of drift theory has not yet appeared" [34, "The Wrath of Science", quoting Wegener]. The other part was not an argument. NASA's account says "most of the blistering attacks were aimed at Wegener himself, an outsider who seemed to be attacking the very foundations of geology" [34, same section].

Wegener died in Greenland in 1930. A few advocates continued. "Then, beginning in the mid-1950s, a series of confirming discoveries in paleomagnetism and oceanography finally convinced most scientists that continents do indeed move" [34, "Vindication of a Visionary"]. The mechanism that emerged, seafloor spreading, was not the one Wegener had proposed, and Jeffreys' objection to his mechanism stood. The USGS notes that one of the chief outstanding questions remains "the one Wegener failed to resolve: What is the nature of the forces propelling the plates?" [35].

Three observations follow for design. The person who brought the idea had stated its open question himself, and that statement was useful to those who came later. The strongest doubt was partly right, so a record that showed only "rejected, then accepted" would misreport what happened. And the continuity was carried by print: books in several editions and translations. The case does not show that a new kind of record was needed. It shows what a good record contains.

These accounts are popular institutional histories; the historical literature on the reception of continental drift was not read for this paper (see the notes file).

### 3.4 Who can take part

**In science.** A scoping review by Ross-Hellauer and colleagues found threats to equity in every area of open science and warns that "making processes open will not per se drive wide reuse or participation unless also accompanied by the capacity (in terms of knowledge, skills, financial resources, technological readiness and motivation) to do so" [30, abstract]. Among the key threats it names asymmetries in open science's relations "with industry and the public, which privileges the former and fails to fully include the latter" [30, abstract]. Opening a door does not bring people through it, and the people who come first are those already advantaged.

**In public decisions.** Digital democracy projects have faced the same problem with higher stakes, and their designs are instructive mainly for what they bind.

vTaiwan runs an issue through four stages (proposal, opinion, reflection, legislation). Two rules stand out. An issue "will not move into the vTaiwan process without a government authority being accountable for the issue and a facilitator taking charge of the issue" [18, section 3.1], and during the opinion stage the discussion platform is used so as to require "competent authorities to reply to stakeholders' comments within seven days" [18, section 3.2]. The paper, written by organisers of the process, reports that more than 80% of 26 issues led to "decisive government action" [18, section 3.4], and is frank about limits: "very few cases are proposed by citizens", and "if a government authority refuses to discuss a public issue, the sensitive topic will not go through the vTaiwan process" [18, section 5]. Participation without a party bound to answer produced nothing; the binding was also the gate.

Polis, used in that process, collects short statements and votes and clusters participants into opinion groups; its authors describe it as "collecting and synthesizing feedback from people in a scalable and distributed fashion" [19, abstract; only the abstract was read]. It maps what participants think. It is not a method for deciding what is true.

Decidim, the participatory platform that began in Barcelona, binds every installation to a social contract. One clause is close to this paper's subject: the platform "must at all times show how, why, by whom and with what guarantees a certain type of object of a participatory process was dismissed, approved or blocked" [20, "Transparency, traceability and integrity"]. Traceability there is defined as the ability "to fully track backward (past) and forward (future) what happened" to a proposal.

Wikipedia shows open participation at scale with explicit decision rules. Consensus "does not require unanimity (which is ideal but rarely achievable), nor is it the result of a vote" [21]; a discussion may end in "no consensus" as a recorded outcome distinct from rejection [21, "No consensus after discussion"]; and an elected Arbitration Committee acts as "a final binding decision-maker primarily for serious conduct disputes the community has been unable to resolve" [23, "Scope and responsibilities"]. Wikipedia also draws a line this paper must respect: it "does not publish original thought" [22, nutshell]. Its governance settles what an article says about published sources. It was never meant to settle what is true in a new study.

**In open-source projects.** Open-source communities have long experience with the question "who decides when a stranger proposes a change?" Three features recur.

*A proposal carries its reasons.* A Python Enhancement Proposal must give "a rationale for the feature", and its author "is responsible for building consensus within the community and documenting dissenting opinions" [24, "What is a PEP?"]. Rust's template for a Request for Comments has, beside the proposal, required sections named Motivation, Drawbacks ("Why should we *not* do this?"), Rationale and alternatives, Prior art and Unresolved questions [25, template]. The proposer must write down the case against the proposal.

*Rejection is kept.* In a PEP, ideas not accepted "should be recorded along with the reasoning as to why they were rejected", which "helps record the thought process" and prevents "people from bringing up the same rejected idea again" [24, "What belongs in a successful PEP?"]. Because proposals live in a versioned repository, "their revision history is the historical record of the feature proposal" [24, "What is a PEP?"]. Rust closes some proposals as "postponed": not rejected, not to be evaluated until later [25, "RFC Postponement"].

*A proposal can change hands.* PEP 1 has a rule for it: "It occasionally becomes necessary to transfer ownership of PEPs to a new champion", for example when the original author "no longer has the time or interest", and the original author is preferably kept as co-author [24, "Transferring PEP Ownership"]. If consensus cannot be reached, "an author can always submit a competing PEP" [24, same section]. This is the continuity idea of this paper, stated as an engineering rule.

*Someone decides, and it is written down who.* "The final authority for PEP approval is the Steering Council" [24, "PEP Review & Resolution"]. Debian's constitution lists its decision-making bodies and gives each developer the power to "make any technical or nontechnical decision with regard to their own work" and to propose and vote on general resolutions [26, section 3.1; only sections 1 to 3 were read].

There is also a warning. Eghbal's report for the Ford Foundation documents that widely used open-source infrastructure is often maintained by very few people with little funding; at the time of the Heartbleed flaw, "two-thirds of the Web relied on encryption software maintained by just one full-time employee" [27, the OpenSSL case]. Open rules do not pay for the work of answering.

### 3.5 What is missing

| Need | Closest existing practice | What it leaves open |
|---|---|---|
| A reader can see the doubts a paper met | Published reviews (F1000Research, eLife) [12, 16] | Doubts raised later, or by non-reviewers; doubts about rejected work |
| A paper can be changed by others in the open | Git-based writing (Manubot), issue-based review (JOSS) [13, 14] | The contributor must know Git; a change is described, its claims are not asked for |
| The record shows who did what and when | Octopus's linked publications [15] | Who must answer; how to appeal; what happens when the author is gone |
| Someone is bound to answer | vTaiwan's accountable authority and seven-day reply [18] | No equivalent duty in scholarly publishing |
| Rejected proposals stay on record with reasons | PEPs and RFCs [24, 25] | Not practised for scientific claims |
| An idea can pass to another person | PEP ownership transfer [24] | Not practised for research questions, except informally |
| People outside the field can take part | Citizen science, public commenting [1, 30] | Capacity and standing: who is heard, and whether an objection can change anything |

Each row has a working precedent. No system reviewed here combines them for research, and none treats the passing of an idea from one person to another as something the record should show.

## 4. The view: open science as civic technology

### 4.1 Civic technology

"Civic technology" has no settled definition. Zhang and colleagues, reviewing 224 papers in human-computer interaction and cooperative work, describe it as "initiatives that take advantage of information and communication technologies to serve civic purposes", and they close by urging the field toward the phase of "by the citizens" [31, abstract]. Their review shows that many systems called civic tech are services designed for citizens with little input from them [31, section on definitions]. Audrey Tang, one of the authors of the vTaiwan paper, puts the distinction in a sentence, which this paper cites as a source it read and does not attribute to its own author: "social innovation is innovation with people, not for people" [32, pp. 34–35].

We use the term in the demanding sense. A system is civic technology when the people it affects can take part in the decisions it carries, and can take part in changing the system. A portal that publishes open-access papers is a public service. It becomes civic technology when a reader can do something to a claim and the people responsible must do something in return.

### 4.2 Science as a civic process

Read through that lens, a research community is a small polity with a constitution, mostly unwritten. It has rules about who may make a claim (authorship), who may challenge it (peer review, comment), who must answer (often nobody), who decides (editors), what is recorded (the accepted version) and what is thrown away (most of the rest). Section 3 shows these rules are already being rewritten piecemeal. The view proposed here is that they should be written down, shown to the people subject to them, and be open to challenge by the same procedure as a scientific claim.

Three commitments follow.

1. **A claim needs evidence, and a doubt needs a reason.** Both are contributions, and both are attributed. (The first half is the author's wording on the project's vision page.)
2. **A doubt is owed a reasoned response.** The response may be "you are right", "you are wrong, because", "we do not know yet", or "we disagree, and both readings stay". Silence is shown as silence. This transfers vTaiwan's reply duty [18] and Decidim's traceability clause [20] to research.
3. **The rules are part of the record.** The platform, its code, its categories and its decisions can be doubted and changed by the same mechanisms. The author calls this recursive design (section 5.7). Kelty's term "recursive public", which the vTaiwan authors apply to themselves [18, section 2], names this property: a public that can work on the conditions of its own existence. (Kelty's text was not read for this paper; the term is used as the vTaiwan paper uses it.)

### 4.3 Continuity: an idea outlives the person who brought it

The author's formulation, recorded on the project's public decisions page, is: "We make it with a person behind it, but it is more than that: someone can bring the idea, and even a hundred years later someone else can work on it." The record should keep the chain: who brought it, who doubted it, who carried it on, and why.

This turns a fact about science into a design requirement. The fact is documented: delayed uptake is common [29], and in the Wegener case the idea crossed about half a century and the death of its proponent [34, 35]. The requirement is that the unit of the record be the idea with its history, where today it is the paper with its author list. In practice this asks for four things:

- an idea is recorded with its evidence and its open questions, as Wegener recorded his;
- a doubt is attached to the idea with its reason and its author, and is never deleted, including when it turns out to be wrong, and including when the idea turns out to be right;
- anyone may carry an idea on without the permission of the person who brought it, and the record links the continuation to its origin (the PEP rule [24]);
- the record survives the platform: open formats, full copies that anyone can make.

Continuity also changes how credit is drawn. In the usual account Wegener was right and his critics were wrong. In a record of the kind proposed, Jeffreys' objection is a contribution with his name on it, the objection to the mechanism is marked as upheld, and the people who measured the sea floor are shown as having carried on an idea that came to them with its open question already stated.

### 4.4 Where the analogy stops

The civic analogy fails in specific places, and the design must respect each of them.

*Decisions about text are not decisions about truth.* The earlier version of this paper put it well: "A maintainer can decide which implementation ships. A maintainer cannot settle a scientific dispute by merging a sentence." A software project needs one main branch. A scientific question may need two analyses standing side by side for years. An editor may choose a wording for an abstract; the disagreement must stay findable.

*Agreement is not evidence.* Opinion mapping can show which questions people care about and which statements divide them [19]. In the earlier version's words, a majority preference for one temperature estimate "supplies no additional thermometer reading". Deliberation is the right tool for choosing what to study, how to present it and how to govern the platform. It is the wrong tool for deciding whether an inference holds.

*Openness is not permission.* CARE [4], the UNESCO limits [1, para. 8] and ordinary research ethics all mean that some records cannot be public. A permanent public history is a poor place for sensitive observations.

*Participation costs.* Writing a precise objection takes time, and so does reading it. Open invitations favour people with time, fluent English and confidence [30]. And the work of answering falls on few people [27].

## 5. An implementation

The elements below are stated as a design: the record and its life strip (5.1), the change request with claims (5.2), issue findings (5.3), roles and appeal (5.4), moderation (5.5), funding (5.6) and recursive design (5.7). Together they are one way to carry out the working definition of section 3.1: 5.1 to 5.3 make the history, the changes and the arguments transparent; 5.2 is the open-sourced paper that is updated when a mistake is found; 5.7 applies all of it to the platform. Section 6 says which exist.

### 5.1 One record, and a life strip on every item

Everything is a record with a stable identifier, a kind (question, problem, idea, claim, study, decision and others), a provenance field (who made it, a person or a named AI model, and whether a person has reviewed it) and typed links to other records (supports, contradicts, addresses, led to). Text and records live in Git, so every change has an author, a date and a reason.

On every page that shows an idea or a problem, a strip of four steps shows where it is in its life:

```
 Brought  ──►  Evidence  ──►  Doubted  ──►  Carried on
 by whom,      which study     by whom,      by whom, and how
 and when      or source       and why       (a new study, a new version, a decision)
```

Each step lists the linked records. An empty step is shown as empty ("No one has doubted this on record yet"). The strip invents nothing; it is a view of links that exist. Its purpose is to make the state of the civic process visible at a glance: an idea with evidence and no doubts has not been tested by anyone, and the page says so.

### 5.2 A change request that carries its claims

Anyone may make a copy of a paper, change it, and send the change back as a request (the author's idea I-069: "a pull request where the description is your claims"). The difference from a pull request is the form. The request cannot be sent with a free-text description alone. It asks, in plain words:

1. **What do you claim?** One sentence per claim. ("The paper says X caused Y. The data show only that X came before Y.")
2. **What does each claim rest on?** A source, a calculation, a passage of the paper itself.
3. **What would show you are wrong?**
4. **What does this change in the paper?** The system shows the difference.
5. **What are you unsure about?**

The form borrows from the RFC template, which makes a proposer write down the drawbacks and the unresolved questions [25], and from Registered Reports, which make the question explicit before the answer [9]. A request need not contain a change: a person who lacks the knowledge to rewrite a sentence can still file the claims as an issue finding (5.3).

The decision on a request is made per claim, and has more outcomes than accept and reject:

- **accepted**: the change is merged and the claim is recorded with who made it;
- **accepted in part**;
- **declined, with a reason**: the request and the reason stay on the paper's record, as rejected ideas do in a PEP [24];
- **kept as a second reading**: the text is not changed, and the request is linked from the passage as a standing disagreement;
- **not decided**: shown with its age.

A declined requester may publish the copy as a version of their own, linked to the original. This is the fork as a right of exit, and the scientific form of the "competing PEP" [24].

### 5.3 Issue findings

A reader selects words in a paper and raises one of a few typed items: a question, a possible error, "this needs evidence", or an idea. For a claim that needs evidence, the form asks one more thing: what would settle it? Each item has an author, a place in the text, a state (open, answered, settled, declined with a reason) and a link to the version it was raised against. The paper carries a public register of its open items, so a reader sees a paper together with what is known to be unproven in it. This is the paper's version of a bug tracker (the author's idea I-067), with one change of meaning: an open item is not a defect in the product. It is the honest state of a piece of research.

### 5.4 Roles, decisions and appeal

The design names five roles. One person may hold several, and the page of each project shows who holds which.

| Role | May | Must |
|---|---|---|
| **Reader** | read everything public; raise items; file change requests | give a reason with a doubt |
| **Author** | change the text; answer items; decide requests on their own paper | answer every item within a stated time, with one of the outcomes above |
| **Reviewer** | be invited to examine a paper before publication | state competing interests |
| **Facilitator** | close an item or decide a request when the author is a party to it; write the summary of a disagreement | not decide on their own work |
| **Maintainer** | change the platform and its rules, through the same change requests | publish every rule change with its reason |

Four rules bind the roles.

1. **Nobody closes a doubt about their own work alone.** An author may answer; if the person who raised the item says once "this does not answer it", the item reopens and goes to a facilitator.
2. **Every decision names who made it and why.** The Decidim clause [20], applied to claims.
3. **Appeal.** A person whose request was declined may ask once for a second decision by someone who took no part in the first. The appeal decides only whether the first decision gave reasons that address the claims. It cannot rule on scientific truth, and its strongest outcome is "kept as a second reading".
4. **An AI cannot accept.** A language model may draft, check and propose; it cannot set a record to accepted, and whatever it writes is labelled as AI-made until a person has reviewed it. Medical journal editors give the reason: such tools "cannot be responsible for the accuracy, integrity, and originality of the work" [33, section V.A].

Rule 3 is deliberately weak. A strong appeal body would decide scientific disputes by authority, which is the thing the design tries to avoid. A weak one can only guarantee that a doubt receives a reasoned response and remains visible.

### 5.5 Moderation and privacy

A public record needs a private intake. A well-meant correction can contain a home address or identify a participant. In the design, what a person writes is read by a person before it becomes public; a moderator may remove identifying detail and asks the writer to confirm that the edited text still says what was meant; the public record states that something was withheld and why. Where review is blind, the review lives in a private repository beside the public one, and moves into the public record only with each writer's consent. Where data belong to a community with authority over them, the terms are that community's to set [4].

Identity is the hard trade. Verification by phone number resists flooding and coordinated voting, and it endangers participants in some countries. Pseudonyms protect people and make manipulation cheaper. The design chooses pseudonyms with moderation and accepts that any count of opinions must then be read as "what participants said", never as "what people think".

### 5.6 Funding

The duty to answer (5.4) is labour. The design's only answer so far is transparency: each project shows what it has cost and who paid, and a proposal carries an estimate. That does not fund a facilitator. Section 7 treats this as the most likely point of failure.

### 5.7 Recursive design: the platform under its own process

Recursive design is the author's term (record I-072): "The platform itself is open, so we can make it better together … the design of the system is open too." It is an element of the implementation in its own right, and it has four parts.

1. **The design is a record.** The platform's code, design documents, rules, decisions and costs are records like any other, in the same repositories, with the same provenance labels and the same life strip. A rule has a "Brought" step (who proposed it and why) and a "Doubted" step.
2. **The same tools apply.** A reader can raise an issue finding on a rule or a page, and file a change request with claims against the code, a design document or the wording of the vision. The form of 5.2 is unchanged: what do you claim, what does it rest on, what would show you are wrong.
3. **The same duties apply.** A maintainer owes a doubt about the platform a reasoned response with one of the outcomes of 5.2, cannot close a doubt about their own design alone (5.4, rule 1), and publishes every rule change with its reason. A declined proposal stays on record with the reason, and the proposer may run a changed copy: the code and content licences permit a fork.
4. **The current design is explained where people arrive.** The author asks that the first page say how the system works now and that it can be changed, so that the invitation to improve the design is not hidden in a repository.

Recursion has a floor. Some rules cannot be changed by the ordinary process without removing its protections: that a person reads what becomes public, that an AI cannot accept, that private review material is not published without consent. The design treats these as needing a slower procedure with a public notice period, which is not yet specified.

It also has a known failure. vTaiwan describes itself as a recursive public, open to "transformation and reformulation" [18, section 2], and reports that very few issues were proposed by citizens [18, section 5]. Open-source projects are open to change by anyone and are in practice changed by few [27]. An open design that only its maintainers change is open in licence and closed in fact.

So the claim that makes the platform civic technology in the sense of 4.1 is stated as a test: over a period, did anyone other than the maintainers change a rule, a page or the code, and can the record show who proposed it, who doubted it and who decided?

## 6. A design case: OSOS on 17 December 2026

OSOS (Open Source Open Science) is a small platform at ososcience.duckdns.org, begun on 9 December 2026. It is described here as a first attempt at section 5, eight days old, by an author with an obvious interest in it. Nothing in this section is evidence that the design works.

### 6.1 What exists, what is planned, what failed

**Scale.** One researcher, who writes under a pen name and holds every human role. The repository has about 600 commits; almost all text and code were written by AI models under the researcher's direction, and are labelled as such. The record holds 896 items and 1,327 typed links, among them 70 ideas, 140 claims and 8 problems. Only 4 links are of the type "contradicts". The project's public cost page puts AI use at about €565 at list prices, without the server or the researcher's time (the project's own figure, not audited).

| Mechanism (section) | State on 2026-12-17 |
|---|---|
| Record with schema, typed links, provenance field (5.1) | **Exists.** One loader and checker over all records; changes are committed with trailers naming the record, the change and who made it |
| Provenance labels | **Exists.** Pages state "AI draft, not reviewed by a person" until a person reviews them. Almost every page still carries the label, because almost nothing has been reviewed |
| Rule that an AI cannot set "accepted" (5.4) | **Exists** in the record tool. It depends on an environment setting that an AI agent with shell access could set; it is a rule, not a security boundary |
| Life strip (5.1) | **Exists** since 17 December on idea and problem pages, in English and a draft Farsi. Built from existing links. Most "Doubted" steps are empty |
| Papers in Git, editor on top | **Exists.** A browser editor with comments, suggestions, history and named versions, committing to Git |
| Issue findings (5.3) | **Partly.** Invited reviewers can raise a question, an error, "this needs evidence" or an idea on selected words; the author can promote one to the public record after a privacy scan. A public register of open checks exists for one study. A reader who is not invited cannot raise anything |
| Pen-name review | **Exists.** Reviewers enter by a personal link and appear under a generated pen name; review threads are private until each writer agrees to publication |
| Change request with claims (5.2) | **Planned.** Recorded as an idea on 17 December. No code |
| Facilitator role, appeal (5.4) | **Planned.** The software knows two roles, author and reviewer. With one person on the platform, no appeal is possible |
| Recursive design (5.7) | **Partly.** The code, the design documents, every decision with its reason, the costs and the earlier versions of pages are public and under open licences, and the design documents record where the AI designer disagreed with the author. But every change so far was made by the author or by AI models working for the author; a visitor has no working way to raise an issue or file a change against the platform; and the first page does not yet explain the design as changeable |
| Public writing | **Off by decision.** Writing is by invitation until a public checklist is met: review within a stated time, limits against flooding, a way to report and remove, a privacy text in two languages, a signed threat model, and hosting with an off-site backup |
| Problems with facts, positions, proposals (after vTaiwan) | **Partly.** Seven problems are written up with sourced facts. The positions for and against were written by an AI from sources. No person has taken part in a round; no owner or answer date is set |

**Use.** As of the project's own measurement on 16 December, the editor had been used for 2 real commits and 0 real review threads. The reviewer's path has been walked twice, by an AI, on a scratch copy with invented text. No person outside the project has used any of it.

**What failed or was withdrawn.** A bright "Add" button stood on every page for days and led to a form that could not send; it was removed on 17 December. Five explanatory videos were made and withdrawn for quality. The editor's private history drifted from the paper's public repository, so that the next save would have attributed two weeks of other changes to whoever saved; this was found in a design review and fixed. The Git host was found to be several major versions behind, and the threat model is unsigned. The project's own review of 17 December found that the site's navigation was "a list of our tools, not of what a person came to do".

### 6.2 A worked example: claims, doubts and revision in one study

The first study on the platform asks about propaganda in the online conversation around the Woman Life Freedom protests in Iran. Its public pages give a method in outline: accounts were grouped by the hashtags they used, the groups were labelled by political side, and the common phrases of each group were followed over time. The study's public summary states its own limits: one dataset, one method, groups set by hashtags alone, some users certainly placed in the wrong group. The underlying posts and accounts are not public and are not discussed here.

What can be followed in public is the life of the study's claims over one week.

**The question was revised.** The case page records that the question was first worded as who was pushing what, and now reads: what was the propaganda, and how did it *seem* to shape the conversation. The earlier wording is kept beside the new one.

**A claim was doubted by its own author.** The paper's wording had described one group's strategies as the most influential on users outside the groups. The author's correction of 12 December, recorded on the case page, is that the paper shows what appeared together and "makes no causal claims". In the public register this is an open item of the kind "possible error": words such as *impact* and *influence* suggest cause; the author is to decide, sentence by sentence, whether to keep, soften or remove each.

**A register of open checks was published with the paper.** It holds 16 items: 12 of the kind "proof needed" (all open), 3 "possible error" (2 open, 1 settled) and 1 statement of context. Each says what would settle it. In aggregate they say, among other things: how much of the dataset was analysed is not yet known; that propaganda groups use hashtags heavily is assumed, not measured; the settings of the grouping were chosen by hand and group sizes may depend on them; the few hundred hashtag labels were made by one person and checked by nobody; peaks were found by looking at plots. Most items came from the author's own corrections and from limits the study had already stated; two were found by an AI while it corrected summaries, one of which (a mismatch between the described and the coded filter) is the one settled item.

**A problem was opened for what the study could not do.** The problem record states that no post in the dataset carries a human label for propaganda technique, that an earlier attempt to label posts reached about 350 in three weeks and was dropped for lack of people, and that until labelled data exist neither a reader nor a model can test who pushed what. Two proposals with cost estimates are linked. Neither is funded.

**What the example shows and does not show.** It shows that the mechanism of 5.3 can hold a study's doubts beside its text, that a revision can keep its earlier wording, and that a platform can publish a study with sixteen acknowledged gaps without presenting it as finished. It does not show a civic process. Every doubt so far was raised by the author or by an AI working for the author. No independent reviewer has raised an item, none has been answered within a stated time, none has been declined, and no appeal has occurred. The "Doubted" step of this study is full only because its author filled it.

### 6.3 The historical case on the strip

The Wegener case of section 3.3, laid on the four steps, reads as follows. It is used on the platform's first page as the example of what the record should keep.

| Step | Wegener's idea |
|---|---|
| **Brought** | 1912, by Wegener, a meteorologist; with earlier observations of the fitting coastlines and a similar, ignored theory of 1910 linked as what it came from [34, 35] |
| **Evidence** | Matching fossils and rock formations across oceans; traces of past climates [35]. Stated open question, by Wegener himself: what force moves a continent [34] |
| **Doubted** | Jeffreys: a continent cannot plough through the ocean floor. *Upheld as to the mechanism* [35]. Also on record, and marked as not an argument: attacks on Wegener as an outsider [34] |
| **Carried on** | A few advocates through the 1930s and 1940s; from the mid-1950s, paleomagnetism and oceanography; seafloor spreading; plate tectonics [34, 35]. Still open: the forces that drive the plates [35] |

The strip can hold the case. That is a check on the vocabulary, not a result.

## 7. Limits, and what would falsify the view

**Limits of the paper.** It is a conceptual argument by an AI, unreviewed. Its literature is selective and in English. Its only design case is eight days old, has one user, and is described from inside. The civic-technology literature was read through one review [31]; the philosophy and sociology of science on public participation in knowledge were not read at all (see the notes file), and a reader from those fields will find the argument thin where it is most ambitious.

**Limits of the design.**

- *The duty to answer does not scale by itself.* One author cannot answer a hundred doubts. Without funded facilitators the reply duty becomes either a queue or a fiction [27].
- *An open record is a target.* The first study on the platform concerns coordinated manipulation; the same techniques can flood a doubt box. Pre-moderation protects the record and concentrates power in the moderator.
- *A permanent record cannot forget.* One private file has already entered the public history (6.1). A system that promises "nothing is deleted" must still be able to delete.
- *Claims forms can exclude.* Asking for claims and evidence in writing favours the educated and fluent [30]. The form may raise the quality of contributions by removing contributors.
- *Continuity needs institutions, not only formats.* A hundred-year record needs someone to hold the copies. The platform runs on one small server and has no arrangement for lasting copies; its vision page says so.
- *One person holds all roles.* Until that changes, sections 5.4 and 5.7 describe intentions.

**What would count against the view.** The view makes claims that observation could contradict.

1. *If asking for claims does not improve contributions.* If, in the experiment of section 8, readers given the claims form identify unsupported inferences no better than readers given a comment box, or if far fewer of them contribute at all, the change request of 5.2 is the wrong mechanism.
2. *If the life strip does not change what readers conclude.* If readers shown the strip judge the standing of a claim no more accurately than readers shown the paper alone, the strip is decoration.
3. *If doubts from outside do not change anything.* If, after a year of open participation, the share of items raised by people other than authors and maintainers that led to a change in a text or a rule is near zero, the platform is a public service with a suggestion box, and calling it civic technology is wrong.
4. *If the rules are never changed from outside.* The same test for 5.7.
5. *If nobody carries anything on.* If ideas recorded with their open questions are not picked up by other people at a higher rate than comparable ideas published as ordinary papers or posts, the continuity record has no effect in practice. This is the slowest test, and the Wegener case warns that its time scale may exceed any study.
6. *If the record misattributes.* If audits find that the "who brought, who doubted" chain is wrong or contested in a substantial share of cases, the record harms what it claims to protect.

## 8. A proposed evaluation

The evaluation separates the features, since an interface that bundles evidence navigation with a revision tool cannot say which of them helped (a weakness the earlier version's author identified in its own proposal).

### 8.1 Experiment: two features, crossed

**Design.** A 2 × 2 between-subjects experiment.

- Factor A, *how a reader contributes*: a free comment box, or the claims form of 5.2.
- Factor B, *what a reader sees*: the paper alone, or the paper with its register of open checks and the life strip.

**Materials.** Real texts. Short published papers or preprints for which a later correction, published review or failed replication documents a specific unsupported inference, used in their earlier version; matched with texts in which the comparable inference is sound, so that false alarms can be measured. Open reviews of the kind F1000Research and eLife publish [12, 16] make such material available with a documented ground truth. No fictional example is used.

**Participants.** Two strata, researchers and non-researchers, randomised to the four cells within each stratum.

**Primary outcome.** The proportion of participants who identify the documented unsupported inference and give a reason that matches the documented one, scored by two raters who do not know the cell, against a rubric fixed in advance; agreement between raters is reported.

**Secondary outcomes.** False alarms on the sound texts; whether the participant submitted anything; time; abandonment; a rating of how hard the task was; and, scored by the authors of a sample of the texts if they agree, how useful each contribution would be to them.

**Sample size.** There are no pilot data, so the baseline is an assumption: 40% of readers in a control condition succeed on the primary outcome. For a comparison of two proportions with a two-sided test, the number per group is n = ((z₁₋α/₂ + z₁₋β) / h)², where h = 2·arcsin√p₂ − 2·arcsin√p₁. With two main effects tested, α is set at 0.025 each; power is 0.80.

| Assumed effect of a factor | Per level of the factor | Total N (two levels) | With 15% attrition |
|---|---|---|---|
| 40% → 60% | 59 | 118 | about 140 |
| 40% → 55% | 105 | 210 | about 250 |

In a 2 × 2 design each main effect compares two halves of the sample, so 210 completed participants (about 53 per cell) give 80% power for a 15-point main effect of either factor. This sample cannot detect an interaction of moderate size, nor a difference between the two strata; both would be reported as exploratory. If a pilot of 20 to 30 people shows a baseline far from 40%, the numbers are recomputed before the main study, and the plan is registered before data collection [6, 9].

**What it cannot show.** A laboratory task with strangers says nothing about legitimacy, about who chooses to take part, or about time.

### 8.2 Field observation

For any platform that implements section 5, including OSOS once it has users, the following are published at fixed intervals, as counts only:

- items raised, by role of the person raising them (author, invited reviewer, other reader, AI);
- the share answered, and the time to a first reasoned response;
- outcomes: accepted, accepted in part, declined with a reason, kept as a second reading, not decided;
- the share of items from people other than authors and maintainers that changed a text, and the share that changed a rule or the code;
- appeals and their outcomes;
- hours spent on answering and moderation, and who paid for them;
- ideas carried on by someone other than the person who brought them.

These numbers are the tests of falsifiers 3 to 5. The ones that matter most (whose doubts change anything, and whether anything is carried on) need at least a year and, for continuity, far longer. They should be read together with direct testimony from people who tried to take part and gave up.

## 9. Discussion

The parts of this proposal are borrowed. Published reviews come from open peer review; forks and change requests from open source; the duty to answer from vTaiwan; traceability of decisions from Decidim; recorded rejection and transferable ownership from the PEP process; pre-stated questions from Registered Reports. What the paper adds is a reading that connects them (research as a procedure that people can enter, with duties on both sides) and one requirement that none of them states for science: that the record be built so an idea can pass from the person who brought it to someone who comes later, with its doubts attached.

The reading has a cost. It makes visible how much of current practice depends on nobody being bound to answer. A design that binds someone must say who, and must pay for it. On this the paper has no solution, and the one working precedent it reviewed, vTaiwan, worked while a government office was committed and, by its own account, struggled with autonomy from that office [18, section 5].

The design case is too young to count as support. Its most honest result so far is a negative one: a platform built to hold doubts has, in its first week, collected doubts only from its own author. Whether others come, whether their doubts change anything, and whether anyone carries anything on are the questions that matter, and they are open.

## 10. Conclusion

Open science can be seen as a civic process: claims are brought with evidence, doubts are raised with reasons, responses are owed, decisions are recorded with who made them, and the rules are open to the same treatment. The tools that carry this are civic technology and can be judged as such. A change request that states its claims, issue findings on a paper, a strip that shows who brought, evidenced, doubted and carried on an idea, roles with an appeal, and a platform whose own design is open to the same process are one way to build it. The definition it starts from, the author's, is that open science is science that is not closed: open to reach, open to understand, done together in the open, and transparent in its history, its changes and its arguments. The test of the view is plain: a person who doubts a sentence should be able to say so, receive a reasoned response, see what became of the doubt, and, years later, someone else should be able to find all of it and continue.

## 11. Earlier version and credit

An earlier draft of this paper was written on 17 December 2026 by OpenAI Codex from the same author's direction (commit `d6021f3` of the OSOS repository). This version keeps from it, with credit: the sentence that a maintainer cannot settle a scientific dispute by merging a sentence, and the observation that two analyses may warrant parallel publication (4.4); the point that a majority preference adds no measurement (4.4); the idea of a reasoned response as the core of the civic claim (4.2); the private intake stage before a public record (5.5); the limits drawn from the CARE principles (3.1, 4.4); the attention to participation costs (4.4); and the rule that a person should not adjudicate an appeal against their own decision (5.4). Codex's own list of the draft's weaknesses, in the project's coordination notes, set much of the agenda for this version.

The ideas of the view and the design are the human author's, as recorded in the project's public decisions record on 10, 11 and 17 December 2026 (I-017, I-024, I-065 to I-072). The working definition of open science in section 3.1 (I-071) and the term and idea of recursive design in section 5.7 (I-072) are the author's; the mapping of the definition onto the five schools and UNESCO is the AI's reading. The wording, the selection and reading of sources, and all errors are the AI's.

## References

Every DOI below was resolved through the Crossref API (reference 31 through DataCite) on 17 December 2026. Web pages were read on the same day. Appendix A says how much of each source was read.

[1] UNESCO (2021). *UNESCO Recommendation on Open Science*. Paris: UNESCO. https://doi.org/10.54677/MNMH8546

[2] Fecher, B. & Friesike, S. (2013). *Open Science: One Term, Five Schools of Thought*. RatSWD Working Paper No. 218. https://www.konsortswd.de/wp-content/uploads/RatSWD_WP_218.pdf. Published version (not the one read): in Bartling, S. & Friesike, S. (eds), *Opening Science*, Springer, pp. 17–47. https://doi.org/10.1007/978-3-319-00026-8_2

[3] Wilkinson, M. D. et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data*, 3, 160018. https://doi.org/10.1038/sdata.2016.18

[4] Carroll, S. R. et al. (2020). The CARE Principles for Indigenous Data Governance. *Data Science Journal*, 19, 43. https://doi.org/10.5334/dsj-2020-043

[5] Ioannidis, J. P. A. (2005). Why Most Published Research Findings Are False. *PLoS Medicine*, 2(8), e124. https://doi.org/10.1371/journal.pmed.0020124

[6] Munafò, M. R. et al. (2017). A manifesto for reproducible science. *Nature Human Behaviour*, 1, 0021. https://doi.org/10.1038/s41562-016-0021

[7] Open Science Collaboration (2015). Estimating the reproducibility of psychological science. *Science*, 349(6251), aac4716. https://doi.org/10.1126/science.aac4716

[8] Scheel, A. M., Schijen, M. R. M. J. & Lakens, D. (2021). An Excess of Positive Results: Comparing the Standard Psychology Literature With Registered Reports. *Advances in Methods and Practices in Psychological Science*, 4(2). https://doi.org/10.1177/25152459211007467 (read as the authors' preprint, https://osf.io/p6e9c/)

[9] Chambers, C. D. & Tzavella, L. (2022). The past, present and future of Registered Reports. *Nature Human Behaviour*, 6, 29–42. https://doi.org/10.1038/s41562-021-01193-7

[10] Ross-Hellauer, T. (2017). What is open peer review? A systematic review [version 2]. *F1000Research*, 6, 588. https://doi.org/10.12688/f1000research.11369.2

[11] Tennant, J. P. et al. (2017). A multi-disciplinary perspective on emergent and future innovations in peer review [version 3]. *F1000Research*, 6, 1151. https://doi.org/10.12688/f1000research.12037.3

[12] Eisen, M. B. et al. (2022). Peer review without gatekeeping. *eLife*, 11, e83889. https://doi.org/10.7554/eLife.83889

[13] Himmelstein, D. S. et al. (2019). Open collaborative writing with Manubot. *PLOS Computational Biology*, 15(6), e1007128. https://doi.org/10.1371/journal.pcbi.1007128

[14] Smith, A. M. et al. (2018). Journal of Open Source Software (JOSS): design and first-year review. *PeerJ Computer Science*, 4, e147. https://doi.org/10.7717/peerj-cs.147

[15] Octopus. *About Octopus* and *Frequently asked questions*. https://www.octopus.ac/about and https://www.octopus.ac/faq

[16] F1000Research. *How it Works*. https://f1000research.com/about

[17] Sanderson, R., Ciccarese, P. & Young, B. (eds) (2017). *Web Annotation Data Model*. W3C Recommendation. https://www.w3.org/TR/annotation-model/

[18] Hsiao, Y.-T., Lin, S.-Y., Tang, A., Narayanan, D. & Sarahe, C. (2018). vTaiwan: An Empirical Study of Open Consultation Process in Taiwan. SocArXiv preprint. https://doi.org/10.31235/osf.io/xyhft

[19] Small, C., Bjorkegren, M., Erkkilä, T., Shaw, L. & Megill, C. (2021). Polis: Scaling deliberation by mapping high dimensional opinion spaces. *Recerca. Revista de Pensament i Anàlisi*, 26(2). https://doi.org/10.6035/recerca.5516

[20] Decidim. *Social Contract*. https://docs.decidim.org/en/develop/understand/social-contract.html

[21] Wikipedia. *Wikipedia:Consensus* (policy). https://en.wikipedia.org/wiki/Wikipedia:Consensus

[22] Wikipedia. *Wikipedia:No original research* (policy). https://en.wikipedia.org/wiki/Wikipedia:No_original_research

[23] Wikipedia. *Wikipedia:Arbitration/Policy*. https://en.wikipedia.org/wiki/Wikipedia:Arbitration/Policy

[24] Warsaw, B., Hylton, J., Goodger, D. & Coghlan, A. *PEP 1: PEP Purpose and Guidelines*. Python Software Foundation (page last modified 16 December 2026). https://peps.python.org/pep-0001/

[25] The Rust Project. *Rust RFCs* (README) and *RFC template*. https://github.com/rust-lang/rfcs

[26] The Debian Project. *Debian Constitution*. https://www.debian.org/devel/constitution

[27] Eghbal, N. (2016). *Roads and Bridges: The Unseen Labor Behind Our Digital Infrastructure*. Ford Foundation. https://www.fordfoundation.org/wp-content/uploads/2016/07/roads-and-bridges-the-unseen-labor-behind-our-digital-infrastructure.pdf

[28] GitHub Docs. *Pull requests*. https://docs.github.com/en/pull-requests/reference/pull-requests

[29] Ke, Q., Ferrara, E., Radicchi, F. & Flammini, A. (2015). Defining and identifying Sleeping Beauties in science. *Proceedings of the National Academy of Sciences*, 112(24), 7426–7431. https://doi.org/10.1073/pnas.1424329112

[30] Ross-Hellauer, T., Reichmann, S., Cole, N. L., Fessl, A., Klebel, T. & Pontika, N. (2022). Dynamics of cumulative advantage and threats to equity in open science: a scoping review. *Royal Society Open Science*, 9(1), 211032. https://doi.org/10.1098/rsos.211032

[31] Zhang, W., Lim, G., Perrault, S. & Wang, C. (2022). A Review of Research on Civic Technology: Definitions, Theories, History and Insights. arXiv:2204.11461. https://doi.org/10.48550/arXiv.2204.11461

[32] Tang, A. (2019). The Future of Democracy: an interview with Audrey Tang. *Ding Magazine*, 2 (Futures), pp. 32–37. https://dingdingding.org/wordpress/wp-content/uploads/2018/12/Ding_Magazine_2-Futures-2019.pdf

[33] International Committee of Medical Journal Editors. *Recommendations*, section V.A, Use of AI by Authors. https://www.icmje.org/recommendations/browse/artificial-intelligence/ai-use-by-authors.html

[34] NASA Earth Observatory (2001). *Alfred Wegener*. https://science.nasa.gov/earth/earth-observatory/alfred-wegener

[35] US Geological Survey. *This Dynamic Earth: The Story of Plate Tectonics*, online edition, chapters "Historical perspective" and "Developing the theory". https://pubs.usgs.gov/gip/dynamic/historical.html and https://pubs.usgs.gov/gip/dynamic/developing.html

## Appendix A. Sources and reading

All reading was done on 17 December 2026 by the AI model, by downloading each source and reading the text or searching it for the passages used. "Full" means the whole text was read. "Parts" means the named sections were read and the rest was searched or skipped. Quotations were checked against the downloaded text. No source was read by a person for this paper.

| Ref. | What was read | How much |
|---|---|---|
| 1 | Zenodo copy of the Recommendation (PDF) | Parts: preamble, paras. 5 to 11, part of para. 18 |
| 2 | The 2013 working paper, not the Springer chapter (the publisher's page did not load for the reader) | Parts: abstract, introduction, passages on the public and democratic schools. The placing of "comprehensibility of the research result" in the public school rests on the introduction; the public-school section itself was not read in full. The chapter may differ in wording |
| 3 | Article page at nature.com | Parts: Box 2 (the principles), the passage on machine-actionability |
| 4 | Article page at the journal | Parts: abstract, background, development of the principles |
| 5 | Article page at PLOS | Parts: summary, introduction, corollaries |
| 6 | Article page at nature.com | Parts: introduction, figure 1 caption, passages on preregistration and Registered Reports |
| 7 | Abstract only, from Europe PMC | Abstract. The full text is behind a paywall |
| 8 | Authors' preprint (PDF, OSF) | Parts: abstract, results paragraph with the confidence intervals. The published version's DOI was verified, its text not read |
| 9 | Abstract only, from Europe PMC | Abstract |
| 10 | Article page, version 2 | Parts: abstract, introduction, definitions of the seven traits |
| 11 | Full text from PubMed Central | Parts: section 1.1.3, the table of traits, sections 3.4 and 3.5 (opening). It is a long review; most of it was not read |
| 12 | Full text from PubMed Central | Full |
| 13 | Article page at PLOS | Parts: abstract, author summary, the description of the pull-request workflow |
| 14 | Full text from PubMed Central | Parts: review process, submission criteria, discussion of open review |
| 15 | Both web pages | About: full. FAQ: parts |
| 16 | Web page | Parts: process description, reviewer statuses, versions |
| 17 | W3C Recommendation | Abstract only |
| 18 | Preprint PDF | Full (five pages) |
| 19 | Journal landing page | Abstract only (English) |
| 20 | Web page | Parts: clauses on free software and on transparency, traceability and integrity |
| 21, 22, 23 | Wiki source of each policy page as of the day | Parts: lead and the quoted sections. These pages change; the wording is that of 17 December 2026 |
| 24 | Web page | Parts: What is a PEP?, review and resolution, what belongs in a PEP, status paths, transferring ownership |
| 25 | README and template, raw files | Template: full. README: parts (when to follow the process, postponement) |
| 26 | Web page | Parts: sections 1 to 3 only |
| 27 | PDF | Parts: executive summary, the OpenSSL case. A 140-page report; most was not read |
| 28 | Web page | Opening section |
| 29 | PubMed Central record | Abstract and significance statement only |
| 30 | Full text from PubMed Central | Parts: abstract, introduction |
| 31 | arXiv PDF | Parts: abstract, method, section on definitions |
| 32 | Magazine PDF | The interview, pp. 32–37 |
| 33 | Web page | Full (one section) |
| 34 | Web page | Parts: from the 1912 presentation to "Vindication of a Visionary" |
| 35 | Two web pages | "Historical perspective": full. "Developing the theory": parts |

**OSOS materials** (not external sources): the public decisions record (ideas I-017, I-024, I-065 to I-072), the vision file, the system redesign and editor-on-Git design documents, the reviewer build log and second reviewer-journey review, the threat-model draft, the vTaiwan-for-OSOS note, the record tool and schema, the life-strip tool and its words file, the public case file, problem record and checks register of the first study, the landing text, and the output of the record checker, all as of 17 December 2026.

**Looked for and not used.** Vicente-Saez and Martinez-Fuentes (2018), the integrated definition cited in the earlier version: the publisher's page refused the reader, so it is not cited. PubPub's and Hypothes.is's own descriptions and the COPE position on AI tools could not be retrieved or gave nothing quotable; PubPub and Hypothes.is are therefore not discussed, and the W3C annotation standard [17] and the ICMJE text [33] stand in for the points they would have supported. Wegener's 1912 paper (Geologische Rundschau 3, 276–292, DOI 10.1007/BF02202896, verified through Crossref) was not read.

## Appendix B. The change request form, in full

The plain-language form of section 5.2, as proposed. Fields 1 to 3 repeat for each claim.

```
You are proposing a change to:  <paper, version, passage>

1. What do you claim?                         (one sentence)
2. What does it rest on?                      (a source, a calculation, a passage of this paper)
3. What would show you are wrong?
4. What changes in the paper?                 (shown as a difference; may be empty: "I can't fix it, but it is wrong")
5. What are you unsure about?
6. Anything that might bias you?              (competing interests)

Who will read this: the author and <n> invited reviewers. A person reads it before it is public.
You will get one of: accepted · accepted in part · declined with a reason · kept as a second reading.
If you are declined, you can ask once for a second decision by someone else, and you can publish your copy as your own version.
```
