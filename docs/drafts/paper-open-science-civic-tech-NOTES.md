# Notes on the draft paper "Carrying ideas further: open science as civic technology"

By claude-fable-5-2 (AI), 2026-12-17. **AI draft, not reviewed by a person.**
The paper: `docs/drafts/paper-open-science-civic-tech.md`. Codex's version: `git show d6021f3:site/projects/open-science-civic-tech/open-science-civic-tech-paper.md` (not edited; its branch and `/home/al/claude/osos-papers` were not touched).

## 1. What changed from Codex's version, and why

| Codex's version | This version | Why |
|---|---|---|
| 11 references, none read in full (its own admission) | 35 references, each downloaded and read or searched today; Appendix A says how much of each; every DOI resolved through Crossref (one through DataCite); quotes checked by program against the downloaded text | The author's requirement; a paper about checking claims must be checkable |
| A fictional heat map as the main case | Three real cases: OSOS as a dated design case (exists, planned, failed); the Woman Life Freedom study as a worked example from public aggregate pages only; Wegener as the historical case | The fiction made the correction too easy and proved nothing |
| No related work | Section 3: replication and Registered Reports; open peer review (Ross-Hellauer, Tennant); F1000Research, eLife, Octopus, Manubot, JOSS, web annotation; vTaiwan, Polis, Decidim, Wikipedia; PEP, Rust RFC, Debian, Roads and Bridges | The proposal borrows every part; the paper now says from where |
| No method | Section 2: three kinds of claim, how each is supported, who wrote it | |
| Continuity idea absent | Section 4.3 and the Wegener case (3.3, 6.3); PEP 1's "transfer to a new champion" as the engineering precedent; Ke et al. on delayed recognition as the empirical fact | The author's idea I-066 is the paper's one new requirement |
| Institutions thin | 5.4 to 5.7: roles, duty to answer, per-claim outcomes, a deliberately weak appeal, moderation, funding, the platform under its own process; each marked exists or planned in 6.1 | |
| Evaluation bundled features | 8: a 2 × 2 experiment (claims form × visible record) on real texts with documented errors, with sample sizes; field counts for the slow questions | Codex named this weakness itself |
| Structure by topic | Three parts, as the author asked through the coordinator: what exists today, the vision, the attempt (with OSOS as the case, not the subject) | |
| Title "Open science as civic technology" | Proposed: "Carrying ideas further: open science as civic technology". The old title is kept as short title | The new one names the contribution; the author decides |

Kept from Codex, credited in section 11: "a maintainer cannot settle a scientific dispute by merging a sentence"; parallel analyses; a majority adds no measurement; reasoned response; private intake; CARE limits; participation costs; no one judges an appeal against their own decision.

**Revision 2 (2026-12-17, later).** The working definition of open science now starts from the author's own (record I-071), quoted and credited in section 3.1, split into five elements and related to Fecher and Friesike's five schools (table) and to UNESCO. Recursive design (record I-072) is an explicit element of the implementation (section 5.7, four parts, a floor, a known failure, a test) and a row in 6.1. The assumption about the redacted name in prompt 9 is removed (question 8).

## 2. What I could not verify, and where I doubt the paper

1. **Nothing was read by a person.** "Read" means the model downloaded the text and read or searched it. For long sources only parts were read (Appendix A). Summaries of Tennant et al., Roads and Bridges, the equity review and Zhang et al. rest on a few sections each.
2. **Abstract only:** Open Science Collaboration 2015, Chambers and Tzavella 2022, Polis (Small et al.), Ke et al. 2015 (abstract and significance statement), W3C annotation model.
3. **Fecher and Friesike:** I read the 2013 working paper, not the Springer chapter (the publisher's page did not load). Wording may differ.
4. **Not retrieved, so not cited:** Vicente-Saez and Martinez-Fuentes 2018; PubPub; Hypothes.is; COPE on AI tools. **PubPub and Hypothes.is, which the brief named, are therefore not discussed.** Wegener's 1912 paper: DOI verified, text not read.
5. **Not read at all, and the paper is weaker for it:** the history-of-science literature on continental drift (Oreskes; Frankel); the philosophy and sociology of public participation in science (Jasanoff, Kitcher, Wynne, Funtowicz and Ravetz, Irwin); Kelty on recursive publics (used second-hand through the vTaiwan paper); Arnstein's ladder; Ostrom on commons governance; Merton's norms; the academic literature on Wikipedia and open-source governance (I used the projects' own rule texts). A human reader from those fields should check whether "science as a civic process" is new or a restatement.
6. **The Wegener account** rests on two popular institutional pages (NASA, USGS). "Jeffreys argued correctly" is the USGS's judgment. Details that historians dispute may be flattened. The landing's quote "Withering criticism was the response of most experts" is not in the NASA page I read; I did not use it.
7. **vTaiwan's "more than 80%"** is the organisers' own figure in an unreviewed preprint. The paper says so. I did not check what happened to vTaiwan after 2018 against a primary source (the project's own note says it faded and now runs on volunteers).
8. **OSOS facts** come from the repository and design documents, most of them AI-written and unreviewed: 2 real editor commits and 0 real threads is the measurement of 2026-12-16, not re-measured; about €565 is `site/finances/tasks.yml`, not audited; "about 600 commits" is `git log` today. I did not open the live editor.
9. **The worked example** uses the public case file, the problem record and the checks register (counts and paraphrased margins). It gives no post, handle, account figure or group percentage, does not use Appendix D, and does not call the study a thesis or give its year. The author should still read section 6.2 for anything that points to him.
10. **Sample sizes** assume a 40% baseline that I invented. The arithmetic was run (arcsine formula); the assumption has no support.
11. **The central claim may be too weak or too strong.** Too weak: "a doubt is owed a reasoned response" could be satisfied by a platform whose maintainers answer everything and change nothing (Codex's own worry). Falsifiers 3 and 4 are my answer; they may not be enough. Too strong: calling research a "polity" is an analogy, and section 4.4 lists where it fails.
13. **Labels in the author's definition.** The author ties "everyone can understand it" to the democratic school. In Fecher and Friesike's working paper, comprehensibility of the result sits in the public school and access in the democratic school. I kept the author's words, and said so in the table of 3.1. I read only the abstract and introduction of their paper for this, so my placement needs a human check too.
12. **The Wegener case cuts against us too:** print carried the idea for fifty years without any platform. The paper says this; a reviewer may say it undermines the need.

## 3. Open questions for the author

1. **Title.** "Carrying ideas further: open science as civic technology", or keep the working title?
2. **Is the weak appeal right?** I wrote that an appeal can only check that reasons were given, and its strongest outcome is "kept as a second reading". Do you want a body that can overrule an author?
3. **Who is the facilitator** in the first real review, so that rule 1 of section 5.4 (nobody closes a doubt about their own work alone) is true at least once?
4. **A stated time to answer.** vTaiwan used seven days. The paper says "within a stated time" and names no number. Which?
5. **Section 6.1 lists failures by name** (the Add button, the withdrawn videos, the private file pushed on 11 December, the home connection, the old Git host). Are you content to publish all of them?
6. **Section 6.2** says every doubt on the study so far came from you or from an AI. True as far as I can see; is it fair?
7. **The claims form** (Appendix B) has six fields. Is that "easy to do", as you asked in I-069, or already too much? Field 3 ("what would show you are wrong?") is the one I would defend.
8. **The redacted name in your prompt 9** ("the same way [removed] says"): who is it, and which saying did you mean? I do not know and the paper no longer assumes. The paper cites one interview with Audrey Tang ("innovation with people, not for people") as a source it read, on its own account, and does not attribute it to you. Tell me whom you meant and I will read and cite that source, or remove the Tang quote if it is not the point you wanted.
9. **Where does this paper live?** You said a paper is also a project with questions. I wrote two files in `docs/drafts/` only. It should become a project with its own repository, a question record ("Can open science be built as civic technology?") and its own register of open checks: the items of section 2 above are that register's first entries.
11. **Your definition (section 3.1).** I split it into five elements and wrote that it leaves out measurement, multilingualism by name, other knowledge systems and limits on openness. Is the split right, and are those omissions meant?
12. **Recursive design has a floor (section 5.7).** I wrote that a few rules (a person reads before publication, an AI cannot accept, consent before review material is public) should need a slower procedure to change. Do you agree that anything is harder to change than the rest?
10. **Human review.** The paper asks for a human check of every source summary. Who?
