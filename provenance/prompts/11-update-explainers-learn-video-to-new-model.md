---
timestamp: 2026-12-09T13:46:46
kind: task
description: Update explainers, Learn, video to new model
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

The OSOS project replaced its old "six layers of an idea" model (one-liner, explainer, full paper, method, data, process log) with a new model. Update every reader-facing explainer and media item that still describes six layers.

NEW MODEL (from site/how-it-works.md — read it first, it is the authority):
- An idea is a grid. LEVEL OF KNOWLEDGE (how deep): No background, Child, Curious teen, Informed adult, Expert, Researcher (can reproduce). ARTIFACT (what form): summary, explainer text, image/infographic, video, interactive, paper, method, data, code, reviews and discussion. LANGUAGE is a setting.
- Transparency is not a layer: every artifact carries its history, who or which AI made it, the prompt, review status, source version.
- The site leads with the ideals: open science = "transparent and accessible knowledge that is shared and developed through collaborative networks" (Vicente-Saez & Martínez-Fuentes 2018) → four pillars Transparent, Accessible, Shared, Collaborative. Read site/index.md and site/what-is-open-science.md.

UPDATE (keep each level's tone, length and audience; change only what conflicts; ideals first, mechanics second):
1. <repo>/site/projects/osos/osos-explainer.md (all five level tabs) and <repo>/site-fa/osos-explainer-fa.md (Farsi equivalent; natural Persian). Replace six-layer passages with: the four pillars in level-appropriate words, and "you choose how deep and in what form; every piece shows how it was made". Keep frontmatter; set provenance prompt to "provenance/prompts/PENDING-update-explainers.md" (the coordinator will fix the path), and after editing the English file, run `python3 <repo>/check-translations.py --init` is NOT what you want — instead, since you update both EN and FA together, update the Farsi page's translation.source_hash to the new English file's hash using the same method as check-translations.py (read that script) so it is not flagged outdated.
2. Learn view <repo>/learn/content/osos.en.json and osos.fa.json: regenerate the story screens for the levels from the updated explainers (same JSON structure; 1-3 sentences per screen; keep existing img keys only where the image still fits: "steps" = how-it-works diagram, "door" = open-science card; drop "layers").
3. Media in <repo>/site/projects/osos/media/: read README.md, src/build.py and storyboard.md. Replace the six-layers diagram with a new "grid" diagram (levels × artifacts, small and readable; EN and FA): grid-en.svg/png, grid-fa.svg/png; replace card-layers-* with card-pillars-{en,fa}(-wide).png showing the four pillars. Update the video script, storyboard and re-render osos-intro-en.mp4 / osos-intro-fa.mp4 so no scene shows six layers and the first scenes present the four pillars. Use the existing render pipeline (src/render.sh; all docker via `sg docker -c "..."`; local image osos-rsvg exists). View each new PNG and at least two frames per video; fix clipping/shaping. Update media/manifest.yml (new items with provenance; old layers items stay marked outdated). Copy the new videos and grid/pillars images into <repo>/learn/media/ (names: osos-intro-{en,fa}.mp4, steps-{en,fa}.png unchanged, door-{en,fa}.png = card-pillars-{lang}-wide.png).
4. Replace remaining references to the layers image/cards on site pages with the grid image (grep for "layers-" and "card-layers" in site/ and site-fa/ .md files, excluding _build).

Then run <repo>/build-sites.sh (it rebuilds both sites; takes a few minutes) and confirm 0 warnings and that /osos-explainer/, /fa/osos-explainer-fa/ and http://127.0.0.1:8092/ load (curl 200). Grep site/, site-fa/, learn/ (excluding _build) for "six layers" / "شش لایه" and report counts (should be 0 except the superseded note in osos-paper.md).

Do NOT run git, do NOT edit <repo>-projects/, dashboard/, provenance/. No invented facts; no personal names; no emoji.
REPORT BACK concisely: files changed, media regenerated (what you viewed), build result, grep counts, open issues.
