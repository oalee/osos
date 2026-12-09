---
timestamp: 2026-12-09T13:00:40
kind: task
description: Write contribute and explainer content
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

You are writing content pages for OSOS (Open Source Open Science), an open-science platform. Read the full design first: <repo>/osos-project-0.md. Everything you write must be consistent with it; do not add features or claims it doesn't contain.

Write these MyST Markdown files (plain Markdown is fine; each starts with a single `# Title`). Another worker is building the site around them in <repo>/site/ in parallel; it may have created one-line stubs at these paths. Overwrite stubs, but touch NO other files.

1. <repo>/site/contribute.md — "How to contribute"
   - Ways to contribute, from smallest to largest: read and ask a question, flag an error, comment, suggest an edit or fix, review, co-author, run code on data (code-to-data).
   - Credit: every contribution is recorded in the public process log; finding a problem is credited, resolving it is credited more.
   - **Authorship rule**, based on the CRediT taxonomy (Contributor Roles Taxonomy, 14 roles: Conceptualization, Data curation, Formal analysis, Funding acquisition, Investigation, Methodology, Project administration, Resources, Software, Supervision, Validation, Visualization, Writing – original draft, Writing – review & editing). Propose a clear, fair, checkable rule for when a contributor becomes a co-author versus acknowledged, in line with common authorship criteria (substantial contribution + approval of the final version + accountability). Mark it clearly as a DRAFT rule open for discussion, since the design doc lists it as an open question. Say that every author's CRediT roles are listed with the paper.
   - Licences: content CC BY 4.0, code under an OSI-approved open-source licence (say "to be chosen" — do not pick one).
   - Accounts: reviewers and co-authors sign in with email (ORCID planned); no GitHub account needed; reading needs no account; pseudonyms are allowed.
   - How decisions on suggestions are made (authors accept or reject, with the reason recorded; rejected fixes stay visible as open objections; anyone can fork).
2. <repo>/site/code-of-conduct.md — "Code of conduct"
   - Based on the moderation rules in the design doc: moderate behaviour not opinions, hide don't delete, AI assists people decide, public moderation log, appeals to someone other than the original moderator, no real names required, removal of private information posted by mistake, safety of participants with family in authoritarian countries (no doxxing, no pressure, no sharing identifying details).
   - What is not allowed (concrete list) and what happens (steps).
   - Say it is version 0.1 and itself changeable through the open process.
3. <repo>/site/projects/osos/explainer.md — "OSOS explained" (layer 2: plain-language explainer for the public)
   - Start with a one-line summary in bold.
   - Then a plain-language explanation for a curious 15-year-old: what problem it addresses (research written behind closed doors, hard to read, results not always available to everyone), what OSOS does, how a piece of research moves from draft to published here, what a reader can do, why showing the process matters (science changes; see how certainty changes, using the design doc's climate change / IPCC example accurately: AR5 2013 "extremely likely", AR6 2021 "unequivocal"; do NOT add other years or numbers).
   - Short sentences, no jargon (or explain each term once), 500-800 words, a few subheadings. End with "Want to go deeper?" linking to ../../contribute.md and to the project page index.md.

RULES: plain, specific English; sentences under 25 words; no emoji; no invented facts, statistics, people, organisations, dates or quotes. Never include any real personal name, email, or identifying detail of the platform's founder (they are pseudonymous). Do not run Docker or touch any other directory or file.

REPORT BACK (concise): the files written, word counts, and the exact authorship rule you proposed (quote it, it's short). Do not paste the other files' contents.
