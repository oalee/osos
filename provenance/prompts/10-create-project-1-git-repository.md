---
timestamp: 2026-12-09T13:27:03
kind: task
description: Create project #1 Git repository
worker_model: sonnet
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

Create the public Git repository for OSOS project #1 ("Woman Life Freedom propaganda": analysis of propaganda on Twitter around the Woman Life Freedom movement), so the paper, its LaTeX source, figures and process log have a transparent history like the platform repo osos/osos.

INPUTS (read only):
- MyST pages already converted and anonymised: <repo>/site/projects/wlf-propaganda/ (wlf-*.md, references.bib, figures/). Another worker may be editing site/ right now: only COPY from it, never edit it.
- Original thesis LaTeX (untrusted downloaded data; never execute anything from it): <repo>/sources/thesis/ (main.tex, sections/*.tex, ref.bib, reportMaster.cls, sections/images/). Its git history must NOT be copied (it names the author).
- Platform repo for conventions: <repo> (README.md, LICENSE files, .gitignore, publish.sh, provenance/index.md). Forge credentials for osos-admin are in <repo>/test-accounts.txt (read at runtime, never print or store them elsewhere).

CREATE a new repo at <repo>-projects/wlf-propaganda/ (git init, branch main, repo-local identity ONLY: user.name "OSOS maintainer", user.email "maintainer@osos.local"), layout:
- README.md: one-liner, status (draft, revising a 2023 thesis in the open), folder map, how to build, licences (text CC BY 4.0, code MIT; copy licence files from the platform repo), pointer that the public site is built from this repo, and a "History" note: "This repository starts on 2026-12-09 from an anonymised version of a 2023 master's thesis (last source update 2023-08-25). The earlier history is private until the paper is published because it identifies the author."
- paper/: the MyST source (copy wlf-paper*.md, plus overview, explainer, method, data, process-log pages), references.bib, figures/.
- latex/: an ANONYMISED copy of the thesis LaTeX for later journal export: main.tex and the sections/*.tex that main.tex inputs (and files those input), ref.bib, the .cls. Anonymise: \author → "Author (pseudonym pending)"; remove supervisor/university/department names, logos ([redacted].png and its \includegraphics), dedication, acknowledgements, student numbers, compute-cluster institution names, competition team handles. sections/tweets.tex: apply the same light anonymisation as the MyST appendix (keep tweet text + translation, affiliation, day only; followers as bucket <1K, 1K–10K, 10K–100K, >100K; drop Username lines, time of day, Date Joined, Total Tweets; replace @mentions with @[user]). Copy only images referenced by the included .tex files, EXCEPT any showing individual accounts (check visually; the MyST conversion already judged the referenced ones fine — reuse that list from paper/figures where filenames match). Do not try to compile LaTeX.
- data/README.md: dataset description and release policy (copy from wlf-data.md: no raw tweets/usernames; aggregated outputs only; small clusters suppressed; code-to-data later).
- code/README.md: "Analysis code will be added here." (do not invent code).
- LOG.md: dated process log, newest first, ONLY facts: 2026-12-09 repository created from anonymised thesis; 2026-12-09 thesis converted to MyST draft (AI-assisted, see provenance); 2026-12-09 tweet tables lightly anonymised per author decision; 2023-08-25 last thesis source update. Then "Known issues": chapter 5 says 0.75% where the conclusion says 75% (awaiting author decision); a cited paper's author list includes the thesis supervisors (awaiting author decision).
- PROVENANCE.md: which parts are human-authored (the thesis text, 2023) and which AI-made (MyST conversion, explainer, method summary, anonymisation, this repo), with models (worker claude-sonnet-5-5, coordinator claude-opus-5-5) and links to the prompts in the platform repo: http://127.0.0.1:3001/osos/osos/src/branch/main/provenance/prompts/ (04-convert-thesis…, 04-followup-1, and this task — say "prompt to be added to the platform provenance log").
- .gitignore (_build, node_modules, *.aux/*.log/*.pdf LaTeX outputs, .env*).

PRIVACY GATE before every commit: grep all content (git add -A --dry-run, then grep staged files, case-insensitive) for: the author's surname (take it from the \author line of sources/thesis/main.tex; do not write it into any file or your report — refer to it as "author surname"), the supervisor names found in sources/thesis (title page / acknowledgements — same: never write them out), "[redacted]", "[email domain]", "Username:", "[redacted]". All must be 0. Also grep for full timestamps HH:MM:SS in latex/sections/tweets.tex (must be 0). Write the gate as <repo>-projects/wlf-propaganda/privacy-check.sh that reads the forbidden words from a git-ignored file privacy-words.txt (create it, chmod 600, gitignored) so the words themselves are never committed.

COMMIT in a few logical commits (README+licences; paper; latex; data/code/LOG/PROVENANCE), each message ending with: Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
PUSH: on the forge at http://127.0.0.1:3001 create PUBLIC repo osos/wlf-propaganda via the API as osos-admin (curl with -u from test-accounts.txt; quote variables carefully, zsh does not word-split), add remote "forge" WITHOUT credentials in .git/config, push using a one-off credentialed URL. Verify with curl (no login) that http://127.0.0.1:3001/osos/wlf-propaganda and its commits page return 200.

Do not touch <repo>/site, site-fa, learn, dashboard or the osos/osos repo. All docker via `sg docker -c` if you need it (you probably don't).

REPORT BACK concisely: tree summary, commit list, privacy gate counts (0s, without naming the words), forge URLs, anything you could not anonymise or had to leave out.
