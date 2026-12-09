---
title: How it works
---

# How it works

OSOS has two faces. The **collaborative workspace** is where researchers write, comment and review. The **public education site** (this site) is where anyone can learn from the same work at the depth they choose. Reviewers never need to see Git, and public readers never need an account.

## The six layers of an idea

Every project on OSOS, including OSOS itself, is published as the same six layers. The public mostly reads layers 1 and 2; researchers work mainly in layers 3 to 6. Each layer links to the next.

:::{figure} projects/osos/media/layers-en.png
:alt: The six layers of an idea, from one-liner to process log.
The six layers of an idea.
:::

1. **One-liner:** the claim in a sentence.
2. **Explainer:** plain language with visuals, in English and later Farsi and other languages.
3. **Full paper:** written in the workspace editor and exported to the journal's LaTeX template.
4. **Method and experiments:** interactive results, parameter choices, sensitivity checks, and reproducible runs.
5. **Data and code:** open where possible. Where the data is private, outsiders send code that runs on it (code-to-data).
6. **Process log:** every suggestion, comment, problem, fix and decision, with who made it and when.

## The workflow

The editor is where people work; the Git repository is the public record; everything the public sees is built from that record. The only custom code is the glue: export on publish, the site build, and the experiment runs.

:::{figure} projects/osos/media/how-it-works-en.png
:alt: Diagram: authors write in the editor, publishing exports to Git, the site is rebuilt from Git, and Zenodo gives each released version a DOI.
How the pieces fit together.
:::

1. An author writes a section in the editor, with citations from Zotero, and links each figure to its experiment page.
2. Co-authors and reviewers are invited by email. They comment, tag each comment as a problem, a question or a suggestion, and propose fixes.
3. The author accepts or rejects suggestions and replies to each, so the reason is on record.
4. Publishing a version exports it to Git, archives it on Zenodo with a DOI, and rebuilds the public site and explainer.
5. Readers arrive with no sign-in, read the one-liner and explainer, and go deeper if they like. They can sign in to ask a question or flag an error. Authors answer in public.

## Transparency

OSOS is run in the open from day one. Its decisions, rules, money and moderation are public, just like the research on it.

- Every page has a public history of changes.
- Every suggestion, comment, problem, fix and decision is recorded in the project's process log.
- The platform's code, design documents and decision log are public. Costs, donations and spending are to appear in a public ledger.
- AI use is disclosed: every AI-assisted artifact says so.
- Moderation follows a public [code of conduct](code-of-conduct.md). Moderated content is hidden with a reason, not deleted, and every moderation action is logged in public.

### Translations and media

Each translation records which version of its English source it came from, who made it and who reviewed it. When the source changes, the translation is marked outdated. The status of every translation and every diagram, card and video is public on the [translation status](translations.md) page.

## Who decides, now

| Question | Now (MVP) | Later |
| --- | --- | --- |
| Who owns a project? | Its authors; the lead author is the maintainer | The same; a project can be handed over or forked |
| Who approves changes to a paper? | Authors accept or reject each suggestion, and the reason is recorded | A second reviewer signs off before a new version is published |
| Who approves an explainer? | The author plus one human reviewer, before release | A pool of subject reviewers |
| Who runs the platform? | The founder decides, under a published sunset clause | The community governs through proposals |
| Who moderates? | The founder, under a public code of conduct | Rotating or elected moderators, with appeals |

More on the [about page](about.md).

## Next

See the [projects](projects.md), or [start a project](start-a-project.md).
