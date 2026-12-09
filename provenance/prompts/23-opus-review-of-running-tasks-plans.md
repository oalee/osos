---
timestamp: 2026-12-09T16:47:45
kind: task
description: Opus review of running tasks' plans
worker_model: opus
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

You are the senior reviewer ("brain") for the OSOS project. Fast Sonnet workers execute tasks; your job is to think carefully and catch bad decisions BEFORE their output is published. Be critical, concrete and brief. Read-only: do NOT edit files, run builds, git, or docker writes (read-only `sg docker -c "docker ps"`/curl/grep are fine).

CONTEXT
- OSOS = Open Source Open Science platform. Public site now LIVE at https://ososcience.duckdns.org (static MyST site served from <repo>/site/_build/html by container osos-site; Caddy TLS; read-only Forgejo at /git/). Author is pseudonymous (never real names; their home IP is shared with other subdomains — accepted risk). Priorities stated by the author: maximum transparency (every AI-made item names model + prompt; provenance/), ideals first (open science = transparent, accessible, shared, collaborative), Farsi + English, levels of knowledge for everyone incl. non-technical readers, "we are testing" honesty, no local addresses on public pages.
- Process docs: <repo>/provenance/prompts/*.md hold the exact worker prompts (verbatim). The running tasks are the latest ones: localization ("Proper i18n for site (gettext/PO)" plus its follow-ups), "Design a visual roadmap graphic", and the editor bake-off ("Install editor bake-off side by side"). Read those prompt files (match by name in provenance/index.md).

REVIEW 1 — Localization approach (most important). Read the i18n prompt + follow-ups and inspect the current working state: <repo>/site, site-fa (may be removed), locales/ (may exist), build-sites.sh, check-translations.py, docs/ (if created). Questions: Is gettext/PO with segment extraction from MyST (mdpo/po4a) or the Sphinx fallback the right call for a small bilingual MyST site with heavy directives (tab-set, cards, figures, citations)? What will break (directive bodies, inline roles, math, frontmatter, link targets, slugs, the mystmd SPA client-side routing between two separately built sites under /en and /fa, search index, hreflang)? Is post-build HTML rewriting of <html lang dir> robust with mystmd's hydrated React app (will hydration revert it? client-side navigation?)? Is there a simpler correct design (e.g. mystmd's own multi-project/`site.projects` or `parts`/`language` options in current mystmd versions — check the installed version via the node_modules or `npx mystmd --version` NOT needed; instead reason and check docs at https://mystmd.org if you can fetch)? Give a verdict: continue / adjust (list exact adjustments) / stop and switch (to what), plus acceptance tests the coordinator must run.

REVIEW 2 — Roadmap graphic plan: is a static SVG timeline with 4 lanes × Now/Next/Later the right form for a public site that must also work on phones, in Farsi RTL, and for screen readers (accessibility: alt text, the tables duplicating it)? Risks (stale graphic vs plan.csv; text-in-image not translatable via PO). Recommend adjustments.

REVIEW 3 — Editor bake-off: inspect <repo>/bakeoff/ if present. Is the comparison fair (same sample, same tasks, Fidus treated equally), and does the checklist test what matters for the author + a social-science supervisor (feel, suggestions/track changes, citations, comments, export to journal formats, path to Git)? Any security concern (services bound only to 127.0.0.1? default passwords?).

REVIEW 4 — Live site right now: fetch https://ososcience.duckdns.org/ and a few pages (/, /fa/, /roadmap/, /contribute/, /git/osos/osos). List anything a careful visitor would find broken, embarrassing, unsafe or dishonest (local addresses, stubs, claims not true yet, privacy leaks, broken links). Prioritise.

OUTPUT: four short sections with verdicts and numbered, concrete actions (most important first), then a 5-line "process advice" for how the coordinator should brief Sonnet workers better. ≤ 900 words total.
