---
timestamp: 2026-12-09T13:25:57
kind: follow-up
description: Fix Farsi crash; lead with ideals not layers
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Two urgent fixes from the user.

1) FARSI CRASHES. Reproduced: on http://127.0.0.1:8091/ clicking the "فارسی" nav link navigates client-side to /fa/index.html and shows "Unexpected Error Occurred — No result found for routeId routes/$" (plus React hydration error #418). Cause: the English MyST app handles the link as an internal route. Fix: make the language switch force a full page load — use absolute URLs in site.nav (http://127.0.0.1:8091/fa/ and http://127.0.0.1:8091/ ) so MyST treats them as external, or another reliable method; point to /fa/ not /fa/index.html. Also check the reverse direction (Farsi → English) and the links inside Farsi pages. Old slugs /index-fa/ and /osos-explainer-fa/ now 404; fine, but make sure nothing links to them. VERIFY by clicking in a real headless browser, not curl: a Playwright script in mcr.microsoft.com/playwright:v1.49.0-noble (run `npm i playwright@1.49.0` inside /tmp in the container, capture page.on('pageerror')), click the switch both ways and confirm no "Unexpected Error" in body text and no pageerror. Example script: /tmp/claude-1000/s/999184848974/scratchpad/shots/click.js.

2) CONTENT ORDER — user, emphatically: "Don't start with each idea's 6 layers. START WITH OPEN SCIENCE AND OPEN SOURCE, TRANSPARENCY, ACCESSIBILITY — THE IDEA, NOT DETAILS OF IMPLEMENTATION." So the Home page (EN and FA) must lead with the values and the why: what open science is (UNESCO definition, the four pillars in plain words), open source, radical transparency (the whole process — drafts, reviews, decisions, money, AI use — is public), accessibility (free to read, plain language at every level, in people's own language). Then why this matters (trust in knowledge; science changes and you can see how — the IPCC example from the doc). Only then, briefly, "how OSOS does it", linking to How it works. Remove the six-layers diagram from Home (keep it on How it works). Same principle on How it works: open with the principles, then the mechanics. The OSOS project overview may keep its layers. Content strictly from the design doc and existing pages.
