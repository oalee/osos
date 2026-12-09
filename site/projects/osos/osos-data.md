---
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/03-fill-osos-project-0-site-pages.md
    human_reviewed: false
---

# Data and code

:::{important}
**All of the platform's code and content is public:** [ososcience.duckdns.org/git/osos/osos](https://ososcience.duckdns.org/git/osos/osos), with its [full history of changes](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main). Project #1 has its own repository: [osos/wlf-propaganda](https://ososcience.duckdns.org/git/osos/wlf-propaganda). Metrics and Zenodo DOIs are not published yet.
:::

## What is in the repository now

| Folder or file | What it is |
|---|---|
| [`site/`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/site) | The source of this website (MyST Markdown) |
| [`learn/`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/learn) | The phone-first Learn view (HTML, CSS, JavaScript) |
| [`provenance/`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/provenance) | Every instruction given to AI, verbatim, the author's direction and the initial plan |
| [`osos-project-0.md`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/osos-project-0.md) | The design document |
| [`build-sites.sh`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/build-sites.sh), [`publish.sh`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/publish.sh) | How the site is built, privacy-checked and published |
| [`dashboard/`](https://ososcience.duckdns.org/git/osos/osos/src/branch/main/dashboard) | The live plan tracker and the script that extracts the AI provenance log |

OSOS follows the open-science rule that data and code are open where possible. This page lists what project #0 will publish and where.

## What will be published

- **Process log:** every suggestion, comment, problem, fix and decision, with who made it and when. A public version is on the [process log](osos-process-log.md) page.
- **Metrics:** the measures listed under "What to measure" in the [method](osos-method.md) page (review, contribution, quality, reproducibility, public learning and reviewer experience), published as they are logged from the first review round. Moderation actions and personal data are handled as the design document says: actions are logged in public, personal data is left out.
- **Platform code:** the glue code (export on publish, the site build and the experiment runs) and the design documents, including the [full paper](osos-paper.md).

## Where

- **Git repository:** the public record. Every version, comment and decision is kept there. Link to be added.
- **Zenodo:** each released version gets a DOI. DOIs to be added after the first release.

Backups follow the same rule: the Git repository, Zenodo and a local Markdown copy mean no single service holds the only copy.

Content is licensed under CC BY 4.0, and data and results follow the FAIR principles.

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 03](/provenance/prompts/03-fill-osos-project-0-site-pages.md) · not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/projects/osos/osos-data.md) · [AI provenance](provenance.md)*
