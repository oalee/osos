---
title: How it works
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/09-restructure-site-language-as-setting.md
    human_reviewed: false
---

# How it works

## The principles

OSOS is built on open science, open source, radical transparency and accessibility. The [basics](what-is-science.md) explain these values. In short:

- **Open science and open source.** Knowledge, code and data are free to read and reuse, and the tools are open and can be self-hosted.
- **Transparency.** Not only the results but the whole process is public: drafts, reviews, decisions, money and the use of AI.
- **Accessibility.** Free to read, with no account, in plain language at several levels and in people's own language.

The rest of this page shows how OSOS puts these principles into practice.

OSOS has two faces. The **collaborative workspace** is where researchers write, comment and review. The **public education site** (this site) is where anyone can learn from the same work at the depth they choose. Reviewers never need to see Git, and public readers never need an account.

## Levels, artifacts and language

An idea on OSOS is not a stack of layers. It is a grid with independent axes, and a reader picks a cell.

| Axis | Choices |
| --- | --- |
| Level of knowledge (how deep) | Easy (with a variant for children), Standard, Informed, Expert, and Research (the paper, method, data and code) |
| Artifact (what form) | Summary, explainer text, image or infographic, video, interactive, paper, method, data, code, reviews and discussion |
| Language | A site setting: Farsi, English, more later |

The levels come from a method, described on [how audience levels are chosen](decisions.md#d-001) (interim decision D-001, validation not yet done). A short summary exists for each level, rather than as a layer of its own. Each project page shows which cells exist and which are missing. Missing cells are where help is needed.

Transparency is not an axis. Every artifact in every cell carries its history, which person or AI made it, the prompt, its review status and the version of its source.

## The workflow

We are currently testing writing and review tools. When contribution opens, you will be able to review, suggest fixes, translate and propose projects without a GitHub account. The public record is read-only: nobody edits it directly. What follows is the planned workflow.

The editor is where people work; the Git repository is the public record; everything the public sees is built from that record. The only custom code is the glue: export on publish, the site build, and the experiment runs.

:::{figure} projects/osos/media/how-it-works-en.png
:alt: Diagram: authors write in the editor, publishing exports to Git, the site is rebuilt from Git, and Zenodo gives each released version a DOI.
How the pieces fit together.
:::

1. An author writes a section in the editor, with citations from Zotero, and links each figure to its experiment page.
2. Co-authors and reviewers are invited by email. They comment, tag each comment as a problem, a question or a suggestion, and propose fixes.
3. The author accepts or rejects suggestions and replies to each, so the reason is on record.
4. Publishing a version exports it to Git, archives it on Zenodo with a DOI, and rebuilds the public site and explainer.
5. Readers arrive with no sign-in, read the one-liner and explainer, and go deeper if they like. Planned: they can ask a question or flag an error, and authors answer in public.

## Transparency

OSOS is run in the open from day one. Its decisions, rules, money and moderation are public, just like the research on it.

- [Every page has a public history of changes.](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main)
- Every suggestion, comment, problem, fix and decision is recorded in the project's process log.
- The platform's code, design documents and decision log are public. Costs, donations and spending are to appear in a public ledger.
- AI use is disclosed: every page says in its footer which AI model made it and links to the exact prompt. The full list is on the [AI provenance](provenance.md) page.
- Moderation follows a public [code of conduct](code-of-conduct.md). Moderated content is hidden with a reason, not deleted, and every moderation action is logged in public.

### Translations and media

Each translation records which version of its English source it came from, who made it and who reviewed it. When the source changes, the translation is marked outdated. The status of every translation and every diagram, card and video is public on the [translation status](translations.md) page, together with the AI model and prompt that made it.

## Who decides, now

| Question | Now (MVP) | Later |
| --- | --- | --- |
| Who owns a project? | Its authors; the lead author is the maintainer | The same; a project can be handed over or forked |
| Who approves changes to a paper? | Authors accept or reject each suggestion, and the reason is recorded | A second reviewer signs off before a new version is published |
| Who approves an explainer? | The author plus one human reviewer, before release | A pool of subject reviewers |
| Who runs the platform? | The founder decides, under a published sunset clause | The community governs through proposals |
| Who moderates? | The founder, under a public code of conduct | Rotating or elected moderators, with appeals |

More on the [governance page](governance.md).

## Connect your AI assistant

OSOS has a read-only [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server, so an AI assistant can search and read OSOS for you and give you links to the sources. It will be available at `https://ososcience.duckdns.org/mcp` once it is switched on. Until then, it does not answer.

What the assistant can do: search the pages in English or Farsi; read a page, or just one audience level of an explainer; list the projects, the audience levels and the public record of questions, problems, ideas and decisions; and show a page's Git history, AI provenance and place in the site. It cannot change anything, read private data or reach other websites through OSOS. Every answer carries the public URL of its source. Because OSOS is in testing, most content is an AI draft that no person has verified.

For an assistant that accepts a remote MCP server with Streamable HTTP, add this to its settings (the exact file and field names depend on the assistant):

```json
{
  "mcpServers": {
    "osos": { "type": "http", "url": "https://ososcience.duckdns.org/mcp" }
  }
}
```

Assistants that read web pages instead can start from [llms.txt](https://ososcience.duckdns.org/llms.txt), a plain list of the main pages.

## Next

See the [projects](projects.md), or [start a project](start-a-project.md).

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 09](/provenance/prompts/09-restructure-site-language-as-setting.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/how-it-works.md) · [AI provenance](provenance.md)*
