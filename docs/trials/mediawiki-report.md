# MediaWiki as the OSOS wiki layer: trial report (2026-12-09/10, local only)

Trial by a Sonnet worker; summary saved by the coordinator (claude-opus-5-5). Files and screenshots stay local in trial/mediawiki/ (contain secrets).

## Recommendation
**Adopt MediaWiki for the wiki layer only, conditionally** — not for papers, the graph or records. Browser editing without wikitext (VisualEditor), history/diff/undo, threaded talk pages, notifications, anonymous-edit block, spam filters, a mobile skin, RTL and page translation all worked; rebuilding them would cost far more than running one PHP application. Conditions: Git stops being the record for wiki articles (one-way mirror works); reader setting and provenance labels are custom (templates + gadget, prototype works); the phone's first screen needs template redesign; one maintainer must accept regular PHP/MariaDB upgrades. Not tested: concurrent load, 100,000 pages, pending changes, screen readers.

## Installed
MediaWiki 1.47.0 (current LTS, EOL Nov 2029), PHP 8.3, MariaDB 11.4. Bundled: VisualEditor, Cite, ConfirmEdit, AbuseFilter, Echo, Thanks, Math, ParserFunctions, Scribunto, TemplateStyles, DiscussionTools, Gadgets, TextExtracts, SpamBlacklist, TitleBlacklist, Nuke and others. Not bundled (must be matched by hand at each upgrade): Translate, UniversalLanguageSelector, cldr, MobileFrontend.

## Resources (measured)
Images: mediawiki 1.14 GB, mariadb 334 MB. RAM idle ≈ 245 MiB (1–2 GB under real traffic expected, not measured). Warm anonymous page 55–100 ms. DB dump 423 KB in 0.2 s.

## Tasks
| Task | Result |
|---|---|
| Non-technical edit (VisualEditor) | Worked, desktop and phone |
| History, diff, revert | Worked; undo form is wikitext (fine for moderators) |
| Talk page | Worked well: Add topic, Reply, automatic signatures |
| Farsi RTL (Translate) | Worked for content; fallback to English with % complete; template boxes and gadget label still English; Farsi is unreviewed AI draft |
| Anonymous edit | Blocked; account creation behind CAPTCHA; link filter for new accounts tested |
| Mobile reading | Worked (Minerva); notice boxes push the lead sentence below the fold |
| Reader setting | Template + 50-line gadget: switch, remembered, `?reading=`; no-JS shows all levels stacked; ~1 day to finish |

## Git mirror
`mw_git_mirror.py` (stdlib, ~90 lines): one file per page, one commit per revision (pseudonymous author, timestamp, edit summary, revision trailers), incremental. 25 commits over 7 pages. Limits: one-way, no Translations namespace, moves/deletions, polling.

## Fit
Explorer links via `{{OSOS item}}` work; provenance label works but is only a convention unless enforced; structured data flows one way from Git into Lua modules; scale per MediaWiki performance docs needs caching proxy and job-queue tuning (Wikipedia: 7.3 M content pages).

## Risks
1. Wiki history lives in the database; Git is a mirror. 2. Two sources of truth for seeded content. 3. Daily patrolling. 4. Update burden for one maintainer. 5. Labels are conventions. 6. Custom reader gadget (RTL/accessibility). 7. Mobile first screen. 8. Translation re-marking friction. 9. Unreviewed Farsi. 10. Load, scale, search, accessibility untested.

## Migration steps if adopted
Decision on principle 1; provision with cache, SMTP, secrets outside Git; proper composer install, better CAPTCHA, moderation rules; fix templates (lead first); finish gadget; Git→wiki importer with a bot; extend mirror; explicit sync directions; 2–3 patrollers and policy; maintenance routine; test with three people; keep static pages as fallback.
