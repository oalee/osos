---
title: Open science as civic technology
options:
  provenance:
    made_by: "AI: OpenAI Codex, with the project author's direction"
    human_reviewed: false
---

# Open science as civic technology

AI draft, not reviewed by a person · Conceptual paper · 17 December 2026 · CC BY 4.0

## Abstract

A resident finds a number on a public heat map and asks where the sensor was. The map shows an estimate. No instrument was installed on that street. What would it take for the resident to discover this, correct a misleading description and change how future maps are made? This paper defines open science through the practical ability to learn from, examine, reuse and contribute to research. It compares practices from participatory science, open source software and digital democracy. It proposes a revision process connecting questions, claims, evidence and decisions, including decisions about the platform itself. The central argument is that a research platform becomes civic technology when affected people can challenge how knowledge is produced and receive a reasoned response. A worked example and a proposed evaluation make that argument testable. The paper reports no field trial.

## 1. What is open science?

Science develops explanations that can be challenged by observation, argument and further inquiry. Openness concerns who can take part in that challenge and under what conditions. An article can be freely available while the calculation behind its headline remains inaccessible. A complete calculation can be public while the people represented in it have no way to dispute a category. Each arrangement opens a different part of science.

Vicente-Saez and Martinez-Fuentes describe open science in terms of accessible, transparent knowledge developed and shared through collaboration [1]. UNESCO’s 2021 recommendation extends the discussion to research infrastructure, participation beyond professional science and dialogue among knowledge systems [2]. Taken together, these accounts suggest a practical definition.

> Open science is the practice of making research understandable, inspectable and reusable, and of giving people a meaningful opportunity to contribute to the questions, methods and interpretations that shape it.

This definition is a proposal for design. It does not imply that every research participant must publish personal information or that any individual can change a result unilaterally. It asks which parts of an inquiry can be shared responsibly, who controls the exceptions and what opportunities for scrutiny remain.

## 2. Five tests of openness

Fecher and Friesike distinguish five schools of thought [3]. They describe different motivations for openness. A designer can turn each motivation into a test that a particular research project might pass or fail.

### Democratic access

Can someone read and reuse the work without paying or obtaining institutional credentials? Reading rights and reuse rights differ. A free article with unclear licensing leaves a teacher uncertain about whether a diagram can be translated. A project can state the terms beside each object and provide an accessible explanation that links to the technical argument.

### Public participation

Who chose the question? Residents may care about heat at an uncovered bus stop while a research team measures the citywide average. Inviting residents to collect more measurements of the average would leave their question unanswered. The first contribution may be a change in what gets studied.

### Collaboration

Can another team build on the work without reconstructing the decisions behind it? An exclusion log can save a collaborator from repeating an error. It can also reveal a legitimate disagreement about whether the exclusion was justified.

### Infrastructure

Can people locate the relevant version, interpret its contents and use it with other tools? The FAIR principles call attention to findability, accessibility, interoperability and reusability [4]. A dataset can have a public description and an authorization procedure for sensitive records. A download button alone says little about whether the file can be understood.

### Measurement and credit

What work gets recognized? A paper may be cited many times while the person who caught a unit error remains invisible. Recording contributions separately allows a project to credit verification, translation and maintenance. Counting edits would introduce another easily manipulated target. A contribution record should say what changed and why it mattered.

## 3. What can we borrow from existing practice?

This is a conceptual comparison of selected examples. The cases were chosen because each makes a different decision visible. Their documentation describes how the systems work. It cannot establish that combining their features will improve scientific reliability or political legitimacy.

### Observations and review

The eBird review process gives volunteer reviewers a role in checking observations and checklists [5]. The useful distinction is between contributing an observation and assessing whether the available documentation supports it. A civic research platform could preserve a contributor’s account, request more information and explain how a disputed observation was treated in a particular analysis.

### Public review of research software

Open source licenses grant permissions to use, modify and redistribute software under specified conditions [6]. The pull request is a separate practice. It places a proposed change beside the existing version so reviewers can inspect the difference, ask questions and request revisions [7]. The Journal of Open Source Software uses public issues for peer review [8]. These practices make the exchange around an artifact available for inspection.

There is an important limit to the analogy. A maintainer can decide which implementation ships. A maintainer cannot settle a scientific dispute by merging a sentence. Two analyses can fit the available evidence and warrant parallel publication. A platform should make that disagreement easy to find, even when an editor chooses one formulation for an abstract.

### Participation in public decisions

The vTaiwan process connects public input, reflection and deliberation with institutional decision-making [9]. Audrey Tang describes social innovation as work undertaken with the people affected by it [10]. We apply that principle to the design of research institutions. If residents can point out a misleading legend, they should also be able to propose a rule for how the next map distinguishes observations from estimates.

Opinion mapping can expose agreement about which questions deserve attention. A majority preference for one temperature estimate supplies no additional thermometer reading. The strength of a scientific inference and the legitimacy of a collective decision require different kinds of justification.

## 4. A question, a project and a paper

Consider a platform with three ways into the same inquiry. The question states what someone wants to know. The project is the continuing work of answering it, including the code, people, records and unresolved issues. The paper is a citable academic account of what the project can defend at a particular point in time.

A project may address several questions. One question may lead to competing papers. The links should therefore be explicit, with a description of what each paper contributes. A question about whether a policy works might link to a methods paper explaining how to measure an outcome, an empirical estimate and a critique of that estimate. These are three contributions to a question that may remain open.

Each paper should keep a stable address for its latest text and a permanent reference to each cited edition. A version should specify the evidence, code and environment it used. Amending an analysis should flag dependent claims for inspection. Automatically rewriting a conclusion would conceal an interpretive decision.

### A revision proposal in ordinary language

A reader selects a sentence and sees the wording and version under discussion. The reader can suggest a replacement, explain the reason and point to a source. A report that something is wrong can stand on its own when a reader lacks the information to write a correction.

A reviewer checks whether the evidence bears on the exact claim. An editor records a decision to accept, revise, decline or retain competing explanations. The explanation identifies what could change the decision. A contributor can request another review when new evidence appears or a conflict of interest emerges.

Git can record versions of text and code behind this interface. The reader need never learn a command. An export should carry the question identifiers, contribution records and decision history alongside the source files. Otherwise a copy of the repository would preserve the prose while losing the arguments that shaped it.

### What the software would store

A minimal implementation needs a stable identifier for each question and each claim. A revision points to the exact version it challenges, the replacement text, the reason and any supporting material. A separate review record names the role of the decision maker, the outcome, the reasoning and the revision it considered. If two readers edit the same sentence, both proposals remain attached to the original. The second reviewer can see what changed before applying either proposal to the current text.

A public record needs a private intake stage. A well-intentioned correction might include a home address or identify a participant. A moderator should remove sensitive details before publication and ask the contributor to confirm that the edited proposal still conveys the objection. The public record can state that material was withheld and why without preserving the material itself.

## 5. A worked example from a fictional city

Suppose a city map reports temperatures of 30 °C and 34 °C at sensors A and B. The point midway between them has no sensor. A simple interpolation gives it equal weight from each endpoint, so its estimate is (30 + 34) / 2 = 32 °C. These invented values illustrate provenance. They provide no evidence about the temperature of any real street.

> Original claim — A sensor measured 32 °C on Oak Street.
>
> Proposed revision — The model estimated 32 °C on Oak Street from two nearby sensors.
>
> Reason — The sensor register contains A and B only. The analysis calculates the third value. Calling it a measurement implies independent evidence that the project does not have.

The arithmetic survives review. The description changes. To challenge the number itself, a reviewer could ask whether shade, building materials or airflow make the midpoint unlike the two sensor sites. The next study could install a sensor there and compare readings with predictions made before those readings were available.

The same reader might propose a change to the map software. Every plotted value should indicate its origin in text and in the downloadable data. An automated check could flag entries labelled as measurements without a sensor identifier. A public review could consider accessibility and whether showing exact sensor locations would expose participating households.

A third question concerns action. Should the city install the next sensor on Oak Street or outside a school? Uncertainty, exposure, cost and fairness all matter. Residents can deliberate about priorities. Researchers can explain what each choice would help establish. The resulting decision should identify the responsible institution and when it will revisit the choice.

## 6. Who can change the rules?

A civic platform needs a process for challenging its own categories and procedures. In the example, a research correction concerns one sentence. A software proposal concerns future maps. A governance proposal concerns who approves the presentation standard. Treating them as separate linked proposals makes responsibility visible.

We propose that domain reviewers assess evidence, maintainers assess implementation and a group including affected participants review participation rules. Each role needs a public remit, a route for appeal and a way to disclose competing interests. In a small project one person may hold several roles. That concentration of authority should be visible. The same person should not adjudicate an appeal against their own decision.

### Responsible limits

A permanent public Git history is a poor location for sensitive observations. Store restricted records separately. Publish a description, the basis for access decisions and, where appropriate, a route for independent verification in a controlled environment. A synthetic dataset can demonstrate that code runs. It cannot establish that a conclusion holds for the original participants.

The CARE principles for Indigenous data governance emphasize collective benefit, authority to control, responsibility and ethics [11]. Where Indigenous communities have authority over data, the terms of collection, use and release must be worked out with those communities. A project cannot assume that a general commitment to openness supplies permission.

### Participation costs

Writing a technically precise objection takes time. Reading and moderating it takes time too. An open invitation can privilege those with flexible schedules, fluent English or confidence in academic settings. Budgeting for translation, facilitation and paid review is part of the infrastructure. A low-bandwidth text form and an assisted offline submission route could be more valuable than another visualization.

## 7. How could we test the proposal?

The central hypothesis is that a reader who can trace a claim to its source and propose a specific revision will more often identify and explain an unsupported inference than a reader given the same documents and a general comment box. A second hypothesis is that allowing proposals about the tool itself will reduce the recurrence of the same error in later work.

For a first study, recruit residents and researchers, record prior experience and randomly assign participants within experience groups to the two interfaces. Use the same fictional map, source register and instructions. Include correctly labelled estimates as well as misleading ones. Ask participants to explain what was observed and what was inferred. Reviewers unaware of the assigned interface should score the answers against a rubric specified in advance.

The primary outcome would be the proportion who correctly identify the unsupported claim and justify their answer from the register. Track false alarms, time, abandonment, accessibility problems and reviewer workload separately. Report differences with uncertainty and show who was excluded by recruitment. An increase in the number of submitted edits could simply reflect a more prominent button.

Test the second hypothesis separately. Give independent teams new mapping tasks with and without the proposed origin labels and validation rule. Compare how often estimates are presented as observations. Then observe a real project over several releases to see whose proposals receive answers, how long decisions take and whether rejected arguments remain discoverable.

If the interface raises participation while worsening accuracy, or improves accuracy only for expert readers, the design needs revision. A short experiment cannot establish the legitimacy of a governance arrangement. That requires longer observation and direct testimony from people who had difficulty being heard.

## 8. Conclusion

In the heat map example, a resident can make a valuable scientific contribution without changing a single number. Identifying the origin of the number changes what the paper can claim. Changing the map’s default labels can prevent the same mistake elsewhere. Asking who sets those defaults opens the institution itself to scrutiny.

This is the case for treating open science as civic technology. People need access to evidence, a way to propose improvements and an accountable process for deciding what happens next. The practical test is whether a person can follow a question into a paper, challenge the reasoning and find out what became of that challenge.

## References

[1] Vicente-Saez, R. & Martinez-Fuentes, C. (2018). Open Science now. A systematic literature review for an integrated definition. Journal of Business Research, 88, 428–436. https://www.sciencedirect.com/science/article/pii/S0148296317305441

[2] UNESCO (2021). Recommendation on Open Science. https://www.unesco.org/en/legal-affairs/recommendation-open-science

[3] Fecher, B. & Friesike, S. (2014). Open Science. One Term, Five Schools of Thought. Opening Science, 17–47. https://doi.org/10.1007/978-3-319-00026-8_2

[4] Wilkinson, M. D. et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, 3, 160018. https://doi.org/10.1038/sdata.2016.18

[5] Cornell Lab of Ornithology. eBird Data Quality. https://support.ebird.org/en/support/solutions/articles/48000795278-the-ebird-review-process

[6] Open Source Initiative. The Open Source Definition. https://opensource.org/osd

[7] GitHub Docs. Reviewing proposed changes in a pull request. https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request

[8] Journal of Open Source Software. JOSS Paper Format. https://joss.readthedocs.io/en/latest/paper.html

[9] Hsiao, Y.-T., Lin, S.-Y., Tang, A., Narayanan, D. & Sarahe, C. (2018). vTaiwan. An Empirical Study of Open Consultation Process in Taiwan. SocArXiv preprint. https://doi.org/10.31235/osf.io/xyhft

[10] Tang, A. Interview in The Future of Democracy. Ding Magazine, issue 2, pp. 34–35. https://dingdingding.org/wordpress/wp-content/uploads/2018/12/Ding_Magazine_2-Futures-2019.pdf#page=20

[11] Carroll, S. R. et al. (2020). The CARE Principles for Indigenous Data Governance. Data Science Journal, 19, 43. https://doi.org/10.5334/dsj-2020-043
