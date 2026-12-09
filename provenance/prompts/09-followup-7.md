---
timestamp: 2026-12-09T13:29:01
kind: follow-up
description: Replace six layers with levels × artifacts model
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

User decision (supersedes the "six layers" model everywhere you write): the six layers mixed levels of knowledge with artifact types, and the "one-liner" as a layer makes no sense. New model — an idea is a grid on independent axes:
- LEVEL OF KNOWLEDGE (how deep): No background, Child, Curious teen, Informed adult, Expert, Researcher (can reproduce).
- ARTIFACT (what form): summary, explainer text, image/infographic, video, interactive, paper, method, data, code, reviews and discussion.
- LANGUAGE: a setting (Farsi, English, ...).
- TRANSPARENCY is not a layer: every artifact in every cell carries its history, who/which AI made it, the prompt, review status, and source version.
A reader picks how deep and what form; the site shows which cells exist and which are missing (missing cells = where help is needed). A short summary exists per level, not as a layer.
Apply: (a) How it works: replace "six layers" section with this model, a small table and a sentence; drop the layers image there (it is now outdated — leave the media file, but mark it in media/manifest.yml as status: outdated, reason "six-layer model replaced"). Remove layers images from Home and the OSOS overview. (b) Each project overview page (osos-overview, wlf-overview, EN and FA): replace the six-layer list with a grid table: rows = levels, columns = artifact types that exist (explainer text, images, video, paper, method, data, code), cells link to the existing page/file or show "missing — help wanted". Use only artifacts that actually exist (e.g. OSOS explainer has 5 text levels + video + diagrams; WLF has 1 explainer level + paper + method + data). (c) Projects page cards: show the grid summary (e.g. "levels: 5 of 6, artifacts: text, images, video, paper") instead of layer links. (d) Do not edit the design doc paper page's historical description beyond adding a note at the top of its "layers of an idea" section: "Superseded on 2026-12-09 by the levels × artifacts model, see How it works." Keep content facts from existing pages only.
