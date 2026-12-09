---
timestamp: 2026-12-09T16:50:31
kind: follow-up
description: Opus review fixes required before done
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Coordinator: a senior (Opus) review of your approach says CONTINUE WITH CHANGES. Your new build is already live at https://ososcience.duckdns.org (/en/, /fa/). Before reporting done, implement and prove these:
1. Cross-language links must be FULL page loads: the switcher and any /en/↔/fa/ link inside pages (e.g. the fallback notice "[English](/en/slug/)") — a root-relative URL is treated as an internal route by the mystmd Remix router of the other app. Use absolute https://ososcience.duckdns.org/... URLs or force reload in your i18n JS.
2. Backtick-fenced directives (```{figure}, ```{bibliography} …) must be handled like colon fences (captions translatable, syntax preserved); fix nested colon-fence closing logic.
3. Keep markers (<!--dir-->, <!-- provenance-footer -->, etc.) out of PO files.
4. Make `i18n.py lint` a build gate + check every page keeps identical link targets (citations, math, URLs, roles) in both languages; fail the build on diff.
5. Post-build <html lang dir> rewrite: TEST it (below). State on the Translations page that the theme's interface words stay English.
6. Process sitemap.xml/robots.txt (currently http://pre.render) → per-language sitemaps with absolute https://ososcience.duckdns.org URLs + hreflang.
7. Translations page is 2.1 MB — summarise/paginate.
8. NEVER rewrite anything inside provenance/ (verbatim record). Publish the provenance folder at /provenance-files/ (not /provenance/, which collides with the Provenance page) and point page footers' prompt links there. I already placed a copy at site/_build/html/provenance-files/ — make build-sites.sh do this from <repo>/provenance.
9. Add redirects from old URLs (/how-it-works/, /roadmap/, /vision/, /contribute/, etc. and old /fa/osos-explainer-fa/) to the new /en/ or /fa/ equivalents (static redirect pages are fine).
10. Include site/vision.md (exists now) per my earlier message; /en/vision/ must return 200.
ACCEPTANCE (run against the PUBLIC URL with Playwright and paste the output): for 5 pages: load /en/X, click switcher → /fa/X with document.documentElement.lang=='fa' and dir=='rtl'; then click two FA sidebar links and re-check lang/dir; toggle dark mode and re-check; no pageerror. FA search returns FA pages. / redirects per Accept-Language (fa vs en). Grep public HTML/JSON for 127.0.0.1|localhost|pre.render|PENDING → 0 (excluding provenance-files). Both builds 0 warnings. Screenshots of /fa/osos-explainer/ and a math page. Report failures first.
