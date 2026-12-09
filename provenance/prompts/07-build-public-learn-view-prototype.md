---
timestamp: 2026-12-09T13:13:29
kind: task
description: Build public Learn view prototype
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Build a clickable prototype of the PUBLIC "Learn" experience of OSOS (an open-science platform) for NON-TECHNICAL readers — the hardest target is an older person (a grandmother) who uses WhatsApp/Telegram on a phone but has no tech knowledge. The existing MyST site (<repo>/site, at 127.0.0.1:8091) is the researchers' view and feels like software documentation; this prototype is a separate, much simpler front door to the SAME content.

READ FIRST
- <repo>/site/projects/osos/osos-explainer.md (English, five levels in tabs: No tech background, Age 10, Teenager, Adult, Expert)
- <repo>/site/fa/osos-explainer-fa.md (Farsi version, same five levels)
- <repo>/osos-project-0.md sections "Who it is for" and "User flows > Public learner" for intent.
- Media from another worker may appear in <repo>/site/projects/osos/media/ (SVG/PNG diagrams *-en/*-fa, share cards card-*-en/fa.png, osos-intro-en/fa.mp4). Use what exists when you finish; where missing, use a neutral placeholder box and list it in your report.

BUILD in <repo>/learn/ : plain static HTML/CSS/vanilla JS, no framework, no build step, no external requests except optionally the Vazirmatn font (https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css). Content goes in a separate content file (content/osos.en.json and content/osos.fa.json) that you derive from the explainer pages by splitting each level into short "screens" (1-3 sentences each). Copy (do not link outside) any media you use into learn/media/.

UX SPEC (follow closely)
- Phone first (design at 375px wide, still fine on desktop centred at max ~560px). Body text ≥ 20px, line-height ≥ 1.6, high contrast, tap targets ≥ 48px, works with browser font scaling, no hover-only actions, no sidebars, no menus, no jargon in the interface.
- Language: open in Farsi (dir=rtl, Vazirmatn) if navigator.language starts with "fa", else English. One big, always-visible toggle «فارسی / English». Remember choice in localStorage.
- Home screen: a short warm greeting, then big cards for projects (project #0 "OSOS" active; project #1 "Woman Life Freedom" card shown as "coming soon"). Each card: picture, one sentence, button "Read in 1 minute" / «در ۱ دقیقه بخوانید».
- Idea reading = story mode: ONE screen at a time, big picture/diagram on top when available, short text below, a big "Next" button at the bottom (thumb reach), a "Back" button, progress dots. Swipe left/right also works. Starts at the "No tech background" level.
- Depth as a conversation, not tabs: on every screen two clear buttons "Simpler, please" / «ساده‌تر بگو» and "Tell me more" / «بیشتر بگو», which move one level down/up (No tech → Age 10 is NOT "simpler": order for simpler/more is No tech background ↔ Teenager ↔ Adult ↔ Expert; keep Age 10 as a separate "For children" entry on the home card). Switching level keeps the reader's place roughly (same position fraction in the story). Show the current level in plain words ("Simple version" / "Detailed version"), never "Expert".
- End of story screen: big buttons "Watch the 1-minute video" (if mp4 exists, plays inline with captions), "Ask a question" (opens a simple form: one text box + send; prototype just shows a thank-you, stores nothing), "Share" (WhatsApp and Telegram share links with the page URL and the one-liner, plus native navigator.share when available), and a small, quiet link "For researchers: full details →" to http://127.0.0.1:8091/osos-overview/.
- Accessibility: semantic HTML, buttons are <button>, aria-live for screen changes, visible focus, prefers-reduced-motion respected, lang/dir attributes switched with language.
- Tone of interface text: warm, respectful, everyday words; never childish.

SERVE AND CHECK: serve with Python's http.server bound to 127.0.0.1:8092 in the background (`cd <repo>/learn && nohup python3 -m http.server 8092 --bind 127.0.0.1 > /tmp/claude-1000/s/999184848974/scratchpad/learn.log 2>&1 &`). Verify with curl that index.html and both content JSON files return 200, and validate the JSON. If a headless browser is available via Docker (e.g. `sg docker -c "docker run --rm --network host -v /tmp/claude-1000/s/999184848974/scratchpad:/out ghcr.io/puppeteer/puppeteer ..."` or `mcr.microsoft.com/playwright`), take 375px-wide screenshots of: home (EN), home (FA), a story screen in each language, the end screen; look at them and fix problems (overflow, RTL issues, small text). Docker commands MUST be wrapped in `sg docker -c "..."`; never stop/remove existing containers.

Do NOT edit anything under <repo>/site/ or <repo>/dashboard/. No invented facts; text only from the explainer pages. No personal names. No emoji.

REPORT BACK concisely: files, URL, what you verified (screenshots taken or not), placeholders used, and known UX issues you'd fix next.
