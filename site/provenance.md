---
title: AI provenance
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/09-restructure-site-language-as-setting.md
    source: check-translations.py
    human_reviewed: false
---

# AI provenance

Every instruction given to an AI worker while building OSOS, verbatim except for redactions (local paths, personal names). Coordinator model: claude-opus-5-5. Worker model `sonnet` = claude-sonnet-5-5. Human direction came from the project author in conversation; the coordinator turned it into these prompts.

| Time (UTC) | Kind | Task | Worker model | Prompt |
|---|---|---|---|---|
| 2026-12-09T13:00:26 | task | Build MyST public site skeleton | sonnet | [01-build-myst-public-site-skeleton.md](/provenance/prompts/01-build-myst-public-site-skeleton.md) |
| 2026-12-09T13:00:40 | task | Write contribute and explainer content | sonnet | [02-write-contribute-and-explainer-content.md](/provenance/prompts/02-write-contribute-and-explainer-content.md) |
| 2026-12-09T13:05:27 | task | Fill OSOS project #0 site pages | sonnet | [03-fill-osos-project-0-site-pages.md](/provenance/prompts/03-fill-osos-project-0-site-pages.md) |
| 2026-12-09T13:07:09 | task | Convert thesis into project #1 pages | sonnet | [04-convert-thesis-into-project-1-pages.md](/provenance/prompts/04-convert-thesis-into-project-1-pages.md) |
| 2026-12-09T13:08:52 | follow-up | Include tweet table, lightly anonymised | (same worker) | [04-followup-1.md](/provenance/prompts/04-followup-1.md) |
| 2026-12-09T13:09:07 | task | OSOS explainer levels and Farsi | sonnet | [05-osos-explainer-levels-and-farsi.md](/provenance/prompts/05-osos-explainer-levels-and-farsi.md) |
| 2026-12-09T13:09:20 | task | OSOS images, share cards, video | sonnet | [06-osos-images-share-cards-video.md](/provenance/prompts/06-osos-images-share-cards-video.md) |
| 2026-12-09T13:09:26 | follow-up | Add a no-tech-knowledge level | (same worker) | [05-followup-1.md](/provenance/prompts/05-followup-1.md) |
| 2026-12-09T13:13:29 | task | Build public Learn view prototype | sonnet | [07-build-public-learn-view-prototype.md](/provenance/prompts/07-build-public-learn-view-prototype.md) |
| 2026-12-09T13:19:13 | task | Git repo and Forgejo for transparency | sonnet | [08-git-repo-and-forgejo-for-transparency.md](/provenance/prompts/08-git-repo-and-forgejo-for-transparency.md) |
| 2026-12-09T13:19:31 | task | Restructure site; language as setting | sonnet | [09-restructure-site-language-as-setting.md](/provenance/prompts/09-restructure-site-language-as-setting.md) |
| 2026-12-09T13:19:40 | follow-up | Make translations a tracked process | (same worker) | [09-followup-1.md](/provenance/prompts/09-followup-1.md) |

Each prompt file starts with a header giving its time, the worker model and the coordinator model. Every page on this site carries a footer naming the model and linking to the prompt that produced it. Pages and media also record this in their frontmatter or in `manifest.yml` (`made_by`, `prompt`, `human_reviewed`). See [translation status](translations.md) for the per-item list.

<!-- provenance-footer -->
---

*Made with AI (model claude-sonnet-5-5) from [prompt 09](/provenance/prompts/09-restructure-site-language-as-setting.md) by the script check-translations.py · not yet reviewed by a person · [history](http://127.0.0.1:3001/osos/osos/commits/branch/main/site/provenance.md) · [AI provenance](provenance.md)*
