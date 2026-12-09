---
title: Start a project
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/09-restructure-site-language-as-setting.md
    human_reviewed: false
---

# Start a project

OSOS begins as a general open-science platform, and any research idea can become a project. This page explains how to propose one and what happens next, as far as the design has been settled. Some parts are still open questions, and they are marked below.

## How to propose an idea

OSOS is at an early stage, and the process is run by the founder under a published sunset clause. The design does not yet describe a formal submission form. For now:

1. Read [how it works](how-it-works.md) to see how every project is organised by level of knowledge and artifact.
2. Read the [code of conduct](code-of-conduct.md) and [how to contribute](contribute.md).
3. Describe your idea and take part in the open process described below.

Where to send a proposal is not yet published. It will be added here.

## What happens next

Writing, comments, suggestions and review happen in the shared editor (Fidus Writer), not on the public record. You sign in there with email or ORCID, and the result is published to the public record automatically. A local test editor runs at http://127.0.0.1:8000.

A project is written by its authors in the workspace editor. The user flows in the design are:

- **Author.** Writes sections in the editor, links figures to experiment pages, invites co-authors and reviewers by email, accepts or rejects suggestions with a reply to each, and publishes versions. Publishing exports to Git, archives on Zenodo with a DOI, and rebuilds the public site.
- **Co-author or supervisor.** Signs in with email or ORCID, edits directly or in suggesting mode, and resolves comment threads with the author.
- **Reviewer.** Signs in with email or ORCID, reads the paper, leaves comments tagged as problem, question or suggestion, and proposes fixes. A fix is credited above a report.
- **Public learner.** Reads with no sign-in, goes deeper if they like, and can sign in to ask a question or flag an error.

Each flow ends with something recorded in the public process log. Nobody needs a GitHub account.

## Who decides

| Question | Now (MVP) |
| --- | --- |
| Who owns a project? | Its authors. The lead author is the maintainer. |
| Who approves changes to a paper? | Authors accept or reject each suggestion, and the reason is recorded. |
| Who approves an explainer? | The author plus one human reviewer, before release. |
| Who runs the platform? | The founder decides, under a published sunset clause. |
| Who moderates? | The founder, under a public code of conduct. |

Later, a second reviewer is planned to sign off new paper versions, and the community is planned to govern through proposals.

## Credit

Every contribution is credited. Resolving a problem counts for more than finding it, and a substantial contribution can lead to co-authorship. The authorship rule is a draft and is open for discussion: see [how to contribute](contribute.md).

## Open questions

- Which target journals accept a public draft and an open review history.
- How a pseudonymous author fits with ORCID and journal authorship.
- Where the server runs, who pays, and the backup plan.

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 09](/provenance/prompts/09-restructure-site-language-as-setting.md) · not yet reviewed by a person · [history](http://127.0.0.1:3001/osos/osos/commits/branch/main/site/start-a-project.md) · [AI provenance](provenance.md)*
