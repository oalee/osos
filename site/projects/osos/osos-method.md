---
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/03-fill-osos-project-0-site-pages.md
    human_reviewed: false
---

# Method and experiments

OSOS is run as a scientific project. This page states the hypothesis, the first experiment and what will be measured.

:::{important}
There are no results yet. The first experiment has not been run. This page describes the plan.
:::

## Hypothesis

Writing, reviewing and recording research in the open improves its quality and makes it more understandable to the public. The platform's own history is the evidence, and a methodology paper will report it.

## The first experiment: the MVP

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
- [ ] Put the platform project (the design) and the propaganda study (the Woman Life Freedom paper) in it.
- [ ] Public repo for each project, filled from the editor's Git export.
- [ ] Public site built with MyST or Quarto: one-liner, explainer, paper, experiment pages, process log.
- [ ] Zenodo linked to the repo, so each release gets a DOI.
- [ ] A "How to contribute" page with the authorship and credit rule.
- [ ] Invite the supervisor, then two or three academics in the field.

**Gate:** the supervisor completes one review round in the editor, and at least one reader outside academia says the explainer makes sense.

## What to measure

These metrics test the hypothesis, so they are logged from the first review round. They become the evidence for the methodology paper.

| Area | Metric |
| --- | --- |
| Review | Suggestions made, accepted and rejected; time from suggestion to decision |
| Contribution | Problems reported versus problems resolved, per contributor |
| Quality | Errors found before versus after publication |
| Reproducibility | Share of figures linked to a run that can be repeated |
| Public learning | Visitors by layer reached (one-liner to data), questions asked, questions that led to an edit |
| Reviewer experience | Short survey after each review round: was it easier or harder than email, Word or Overleaf? |

See the [full paper](osos-paper.md) for the design, and the [process log](osos-process-log.md) for what has happened so far.

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 03](/provenance/prompts/03-fill-osos-project-0-site-pages.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/projects/osos/osos-method.md) · [AI provenance](provenance.md)*
