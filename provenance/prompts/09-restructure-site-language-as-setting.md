---
timestamp: 2026-12-09T13:19:31
kind: task
description: Restructure site; language as setting
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Restructure the OSOS public MyST site at <repo>/site/ (preview container osos-site serves _build/html at http://127.0.0.1:8091). Read myst.yml, index.md, all of fa/, projects/osos/*.md, projects/osos/media/README.md, and <repo>/osos-project-0.md first.

The user's feedback to fix:
A) "The platform opens directly on the projects." The home page must present THE PLATFORM itself (what OSOS is, how it works, how to take part), with a separate "Projects" section listing all projects as cards and a "Start a project" / "Propose an idea" page. Project #0 is still a project in that list (the platform studies itself), but the home page is not project #0's page.
   New structure (TOC): Home (index.md: the platform: one-liner, the layers diagram, how it works diagram, three entry buttons: Learn / Read the research / Take part) → "How it works" (new how-it-works.md: the six layers, the workflow, transparency: every page has a public history in Git, a short explanation, governance summary, embed the media) → "Projects" (new projects.md: grid of project cards: #0 OSOS, #1 Woman Life Freedom propaganda, each with one-liner, status, layer links; plus a card "Start a project" linking to start-a-project.md) with the existing project pages as children (unchanged paths) → start-a-project.md (new: how to propose an idea and what happens next, from the design doc's governance and user-flow sections; no invented process beyond the doc) → contribute.md, code-of-conduct.md, about.md.
B) "Farsi is not a subject but a setting." Remove the فارسی section from the TOC. Language must be a site setting: build the Farsi site as a SEPARATE MyST project at <repo>/site-fa/ (its own myst.yml, same structure; Farsi pages: index, how-it-works, projects, the OSOS overview and explainer (move the existing fa/*.md content there), start-a-project; pages not yet translated get a short Farsi stub saying the translation is pending with a link to the English page). Use rtl.css there (copy) applied site-wide so the whole page is right-to-left. Output: build site-fa with base url /fa so it can be served under http://127.0.0.1:8091/fa/ — use the env var BASE_URL=/fa when building (mystmd supports BASE_URL) and copy site-fa/_build/html into site/_build/html/fa/ after both builds. Add a visible language switch "فارسی / English" in both sites: use myst.yml site.nav entries (English site nav: "فارسی" → /fa/; Farsi site nav: "English" → /). Delete <repo>/site/fa/ after moving its content.
   Write <repo>/build-sites.sh doing both builds plus the copy and `sg docker -c "docker restart osos-site"`. Build command template (ALL docker via sg docker -c):
   sg docker -c "docker run --rm --sysctl net.ipv6.conf.all.disable_ipv6=1 --user 1000:1000 -e HOME=/tmp -e npm_config_cache=/tmp/.npm [-e BASE_URL=/fa] -v <dir>:/site -w /site node:22-slim npx -y mystmd build --html"
C) Embed the media from projects/osos/media/ where it helps: layers-en.png on Home and How it works and the OSOS overview; how-it-works-en.png on How it works and the paper's Architecture section (keep the mermaid too or replace it, your call — prefer the image); decision-cycle-en.png in the paper's deliberative democracy section; osos-intro-en.mp4 on the OSOS explainer page (MyST supports video via the figure/image directive with an .mp4). Farsi site uses the -fa variants (copy the needed media files into site-fa).
D) Add a "History" note to every project page footer is NOT needed yet (another worker is setting up Git); just leave a single sentence on How it works: "Every page has a public history of changes." — the link will be added later.

Do NOT touch <repo>/learn/, dashboard/, sources/, fiduswriter-docker/, osos-project-0.md, and do not run any git commands (another worker is initialising Git at <repo>). Content only from the design doc and existing pages; no invented facts, names or URLs; no emoji.

VERIFY: run build-sites.sh; zero warnings from your pages; curl 200 for /, /how-it-works/, /projects/, /start-a-project/, /fa/, /fa/how-it-works/, /fa/osos-explainer-fa/ (or whatever slug you used), and an image URL from each. Then take full-page screenshots of / and /fa/ with: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v /tmp/claude-1000/s/999184848974/scratchpad/shots:/out mcr.microsoft.com/playwright:v1.49.0-noble npx -y playwright@1.49.0 screenshot --full-page --viewport-size=1280,900 --wait-for-timeout=4000 <url> /out/<name>.png" and look at them (downscale with dpokidov/imagemagick if needed); fix layout problems (Farsi must be right-to-left everywhere, language switch visible).

REPORT BACK concisely: new structure, files created/moved/deleted, build warnings, curl results, what the screenshots showed, anything left.
