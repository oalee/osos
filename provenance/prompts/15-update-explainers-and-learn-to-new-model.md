---
timestamp: 2026-12-09T14:22:39
kind: task
description: Update explainers and Learn to new model
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

The OSOS project replaced its old "six layers of an idea" model with a new model. Update the explainers and the Learn view that still describe six layers. (A previous attempt was interrupted before changing anything.) Do NOT re-render the video: the author will improve video later; leave video files and scripts untouched.

NEW MODEL — read these first, they are the authority: <repo>/site/index.md, site/what-is-open-science.md, site/how-it-works.md. In short: the site leads with the ideals — open science is "transparent and accessible knowledge that is shared and developed through collaborative networks" (Vicente-Saez & Martínez-Fuentes 2018) → four pillars Transparent, Accessible, Shared, Collaborative. An idea is a grid: LEVEL OF KNOWLEDGE (No background, Child, Curious teen, Informed adult, Expert, Researcher) × ARTIFACT (summary, explainer, image, video, interactive, paper, method, data, code, reviews) × LANGUAGE (a setting). Transparency is on every artifact (history, who/which AI made it, prompt, review status), not a layer.

TASKS
1. <repo>/site/projects/osos/osos-explainer.md (all five level tabs) and <repo>/site-fa/osos-explainer-fa.md (Farsi; natural Persian): replace six-layer passages with the four pillars in level-appropriate words and "you choose how deep and in what form; every piece shows how it was made". Keep each level's audience, tone and length. Keep frontmatter; set provenance.prompt to "provenance/prompts/PENDING.md" (coordinator fixes it). Update the Farsi page's translation.source_hash to the new English file hash using the exact method in <repo>/check-translations.py (read it).
2. Learn view <repo>/learn/content/osos.en.json and osos.fa.json: regenerate the story screens per level from the updated explainers (same JSON structure; 1-3 sentences per screen). Images: keep "steps" (how-it-works diagram) and "door"; drop "layers". Make the FIRST screens of every level present the four pillars.
3. Media (no video): in <repo>/site/projects/osos/media/ read README.md and src/build.py; add two items using the existing pipeline (all docker via `sg docker -c "..."`; local image osos-rsvg exists): grid-{en,fa}.svg/.png (levels × artifacts grid, readable) and card-pillars-{en,fa}.png + card-pillars-{en,fa}-wide.png (four pillars). View each PNG and fix clipping and Farsi shaping. Add them to media/manifest.yml with provenance. Copy card-pillars-{lang}-wide.png to <repo>/learn/media/door-{lang}.png.
4. In site/ and site-fa/ .md files (exclude _build), replace any remaining references to layers-* or card-layers-* images with grid-*.
Then run <repo>/build-sites.sh (a few minutes): 0 warnings; curl 200 for http://127.0.0.1:8091/osos-explainer/, /fa/osos-explainer-fa/, and http://127.0.0.1:8092/. Grep site/, site-fa/, learn/ (exclude _build) for "six layers" and "شش لایه": report counts (0 expected except the superseded note in osos-paper.md and media/video scripts).

Do NOT run git; do NOT edit <repo>-projects/, dashboard/, provenance/, or the video files/scripts. No invented facts; no personal names; no emoji.
REPORT BACK concisely: files changed, media made (what you viewed), build result, grep counts, open issues.
