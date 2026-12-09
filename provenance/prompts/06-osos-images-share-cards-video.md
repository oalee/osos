---
timestamp: 2026-12-09T13:09:20
kind: task
description: OSOS images, share cards, video
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Make media artifacts for project #0 (OSOS, an open-science platform) in <repo>/site/projects/osos/media/. Read the design doc first: <repo>/osos-project-0.md. Content strictly from it: no invented facts, numbers, dates, people or URLs; no personal names; no emoji.

Tools: everything via Docker, and every Docker command MUST be wrapped as `sg docker -c "..."`, run with `--rm --user 1000:1000 -v <repo>/site/projects/osos/media:/m -w /m`. Suggested images: ImageMagick `dpokidov/imagemagick`, ffmpeg `jrottenberg/ffmpeg` (or `linuxserver/ffmpeg`), and for SVG→PNG with good text rendering `minidocks/rsvg-convert` or librsvg inside ImageMagick. Do not stop/remove any existing containers. Persian font: download Vazirmatn (OFL licence) TTF from https://github.com/rastikerdar/vazirmatn/releases (e.g. v33.003 zip) into media/fonts/ and use it for all Farsi text; include its OFL licence file there. For Latin text use a clean sans font (e.g. download Inter, OFL, into media/fonts/ too).

Deliverables:
1. Diagrams as hand-written SVG (clean, flat, readable at 1200px wide, neutral palette with one accent colour, no gradients/shadows), each in EN and FA (Farsi right-to-left, Vazirmatn):
   - layers-en.svg / layers-fa.svg — "The six layers of an idea": one-liner → explainer → full paper → method and experiments → data and code → process log; public reads the top, researchers work deeper.
   - how-it-works-en.svg / how-it-works-fa.svg — editor → public record (Git) → public site, plus experiment runs → record and record → Zenodo archive (DOIs); readers need no account.
   - decision-cycle-en.svg / decision-cycle-fa.svg — the 7-step cycle from the design doc (frame, map opinion, propose, deliberate, decide, act, review), with the "no broad agreement → back to proposals" loop and "lessons feed the next round".
   Render each to PNG (2x) too. Check every PNG visually (view the image) for overflowing/clipped text and fix.
2. Share cards (PNG 1080x1080 for Instagram and 1280x640 for Telegram/link previews), EN and FA: card-what-en/fa (one-liner of OSOS), card-layers-en/fa (the six layers, compact), card-open-science-en/fa (open: free to read, see how it was made, anyone can contribute). Check each visually.
3. Video: (a) video-script-en.md and video-script-fa.md: a 60-90 second narration script in 6-8 scenes, each scene with on-screen text and narration; (b) storyboard.md listing scenes with which image each uses; (c) osos-intro-en.mp4 and osos-intro-fa.mp4: 1280x720, H.264, ~60-90 s captioned slideshow built from the diagrams/cards with each scene's on-screen text burned in as captions (FA captions in Vazirmatn, right-to-left), gentle crossfades, NO audio track (narration will be added later). Verify with ffprobe (duration, resolution) and grab one frame per video to view and check captions render correctly (Farsi letters joined, right-to-left).
4. media/README.md: list of every file with one line each, the fonts' licences, and the exact commands used to render (so it can be regenerated).

Keep total media size under 60 MB. Do NOT edit any .md page outside media/, and do NOT edit myst.yml (the coordinator embeds the media later).

REPORT BACK concisely: files produced (names, sizes), what you checked visually and any problems left (especially Farsi shaping in ImageMagick/ffmpeg), and render commands location.
