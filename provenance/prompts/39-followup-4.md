---
timestamp: 2026-12-09T22:01:48
kind: follow-up
description: Evaluate MyST vs wiki engines, unbiased
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author (verbatim): "like i dont know if MyST is the best solution for this thing we want? maybe more wikipedia like? but dont be biased based only on me". Add a section to docs/UX.md (or a separate docs/platform-options.md, linked): an unbiased evaluation of the platform foundation against the goal (accessible knowledge), the personas/stories, and DESIGN.md requirements (Git as the record and version history; multilingual with RTL; reader length/difficulty setting; claims/records as structured data; map/timelines/argument views; collaborative writing and review; proposals by non-experts; scale to ~100k topics and 10,000 projects; open source, self-hostable, one person maintaining it now). Candidates at least: MyST (current), Quarto, MediaWiki (+ Wikibase/Semantic MediaWiki), Wiki.js, BookStack/Outline/Docmost-like knowledge bases, Docusaurus/Astro Starlight, a custom app (e.g. SvelteKit/Next on a JSON/Git API), and hybrids (e.g. Git as source + MediaWiki or a custom reader). For each: fit per requirement, cost to migrate, maintenance burden, licence, risks; evidence with sources (docs, real deployments). Do not just agree with the author: say plainly if MyST is the better choice for some parts (e.g. papers) and something else for others (e.g. the wiki layer). End with a recommendation, the deciding factors, and what would change the recommendation. Mark this as a decision record proposal (Q/D) for the author to decide.
