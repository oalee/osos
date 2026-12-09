---
timestamp: 2026-12-09T16:42:45
kind: follow-up
description: Testing-phase wording; no local addresses
worker_model: (same worker)
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Author feedback (blunt): pages that invite contribution point to local addresses (<local service> editor etc.) — unacceptable for a public site. Apply in the English sources (and it flows to Farsi via PO):
1. Site-wide notice at the top of every page (short, MyST admonition or theme banner if supported): "OSOS is in its testing phase. We are trying out tools and building in the open; ways to contribute will open soon." (Farsi via PO.)
2. contribute.md, start-a-project.md, how-it-works.md, roadmap.md, vision.md, projects pages, index.md: remove every local address and every instruction that depends on unreleased tools (editor sign-in, Fidus Writer, ORCID login steps, test accounts). Replace with honest present-tense wording: "We are currently testing writing and review tools. When contribution opens, you will be able to review, suggest fixes, translate and propose projects without a GitHub account." Keep the descriptions of the planned process (how authorship/credit works, code of conduct) but mark them clearly as "planned" where they are not live. Do not name a specific editor as chosen (the editor is still being compared).
3. The only live, public things to link: the site itself, the read-only public record at https://ososcience.duckdns.org/git (history), roadmap, vision.
4. Final grep over sources and built HTML for "127.0.0.1", "localhost", ":8000", "test account": 0 in public pages. Report the counts.
