---
title: Ideas, questions and decisions
options:
  provenance:
    made_by: "AI: claude-sonnet-5-5, coordinated by claude-opus-5-5"
    prompt: provenance/prompts/25-w1-navigation-decisions-levels.md
    human_reviewed: false
---

# Ideas, questions and decisions

This is the public record of what OSOS has asked, decided and tried. Each entry has an ID and one of four kinds:

- **Q** is a question that needs an answer. It can be open or answered.
- **P** is a problem that was found. It can be open or resolved.
- **I** is an idea that has been proposed but not decided.
- **D** is a decision, with the question it answers.

Every entry links to its source (the author's instruction or the AI prompt behind it) and to the commits that implemented it in the public Git record. IDs never change; a later decision can supersede or revisit an earlier one. While sign-up is closed, only the author can add entries. Which editor will be used to keep this record is still open ([Q-002](#q-002)); we are testing, and this page is written by hand for now.

While we are testing, nothing on this site has been verified by a person unless it says so.

(project-osos)=
## Project #0: OSOS, the platform

(q-001)=
### Q-001 · Question · answered (2026-12-09)

**Which method defines audience levels?**

- Pages affected: [how we choose levels](levels.md), [how it works](how-it-works.md)
- Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md) (2026-12-09T17:00:15)
- Implemented by: not implemented yet
- Supersedes or revisits: Answered by [D-001](#d-001). Revisits [D-007](#d-007).

(q-002)=
### Q-002 · Question · open (2026-12-09)

**Which writing and review editor?**

- Status: open. No editor is final.
- History: Fidus Writer was chosen as the first candidate ([D-010](#d-010)). The author doubted its feel. Overleaf Community Edition was researched: the free edition has no comments or track changes. A hands-on comparison of Fidus Writer, Nextcloud Collectives, Docmost and Overleaf CE is in progress.
- Pages affected: [roadmap](roadmap.md), [OSOS process log](projects/osos/osos-process-log.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T14:34:12 and 14:37:32); [prompt 13-research-overleaf-ce-vs-fidus-with-git: Research Overleaf CE vs Fidus with Git](/provenance/prompts/13-research-overleaf-ce-vs-fidus-with-git.md), [prompt 18-install-editor-bake-off-side-by-side: Install editor bake-off side by side](/provenance/prompts/18-install-editor-bake-off-side-by-side.md)
- Implemented by: [commits mentioning Q-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=Q-002)
- Supersedes or revisits: reopens [D-010](#d-010).

(q-003)=
### Q-003 · Question · open (2026-12-09)

**Citations:** can a reader cite a single section or experiment, not just a version? Should a substantial review get its own DOI, as open peer review journals do?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-004)=
### Q-004 · Question · open (2026-12-09)

**Authorship rule:** what contribution turns a reviewer into a co-author? Base it on CRediT roles and publish it before inviting anyone.

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-005)=
### Q-005 · Question · open (2026-12-09)

**Journal policy:** do the target journals accept a public draft (preprint) and an open review history? Check before the draft goes public; until then, keep the workspace private and the public site limited to project #0.

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-006)=
### Q-006 · Question · open (2026-12-09)

**ORCID login:** does Fidus Writer's login system support it as configured?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-007)=
### Q-007 · Question · open (2026-12-09)

**Identity:** the pseudonym plan in the Openroot roadmap still applies. How does a pseudonymous author fit with ORCID and journal authorship?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-008)=
### Q-008 · Question · open (2026-12-09)

**Hosting:** where does the server run, who pays, and what is the backup plan?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-009)=
### Q-009 · Question · open (2026-12-09)

**Certainty ratings:** who assigns them, how are raters chosen, and how is the rating protected from gaming and from pressure by any camp?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-010)=
### Q-010 · Question · open (2026-12-09)

**Name:** keep OSOS as the working name, or choose a public name now?

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md) (moved from the open questions list of the process log)
- Implemented by: not applicable, still open
- Supersedes or revisits: none

(q-011)=
### Q-011 · Question · open (2026-12-09)

**How is content verified before it counts as reviewed?**

There is no verification process yet. That is fine for development, but real use needs one, because of AI errors ("AI slop") and bugs. See [I-005](#i-005).

- Pages affected: [AI provenance](provenance.md), [translating](translations.md)
- Source: author instruction, 2026-12-09
- Implemented by: not implemented yet
- Supersedes or revisits: none

(d-001)=
### D-001 · Decision · accepted (2026-12-09)

**Interim audience levels**

- Question answered: Q-001: Which method defines audience levels?
- Pages affected: [how we choose levels](levels.md), [how it works](how-it-works.md), [OSOS explainer](projects/osos/osos-explainer.md)
- Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md); [author's instructions](/provenance/direction.md) (2026-12-09T17:03:14). Levels are anchored to PIAAC and ISO 24495-1. Validation not yet done.
- Implemented by: [commits mentioning D-001](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-001)
- Supersedes or revisits: Revisits [D-007](#d-007); answers [Q-001](#q-001).

(d-002)=
### D-002 · Decision · accepted (2026-12-09)

**Comments live inside the writing editor**

- Pages affected: [how it works](how-it-works.md), [contribute](contribute.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:35:29: "the comments should be in the collaborative writing platform"); [process log](projects/osos/osos-process-log.md)
- Implemented by: [commits mentioning D-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-002)
- Supersedes or revisits: none

(d-003)=
### D-003 · Decision · accepted (2026-12-09)

**No GitHub account needed to take part (email or ORCID planned)**

- Pages affected: [contribute](contribute.md), [how it works](how-it-works.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:34:28); [process log](projects/osos/osos-process-log.md)
- Implemented by: [commits mentioning D-003](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-003)
- Supersedes or revisits: none

(d-004)=
### D-004 · Decision · accepted (2026-12-09)

**Platform first; project #0 is OSOS itself**

- Pages affected: [projects](projects.md), [OSOS overview](projects/osos/osos-overview.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:30:51 and 12:33:18)
- Implemented by: [commits mentioning D-004](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-004)
- Supersedes or revisits: none

(d-005)=
### D-005 · Decision · accepted (2026-12-09)

**MyST for the public site (PubPub ruled out)**

- Pages affected: [OSOS method](projects/osos/osos-method.md), [OSOS process log](projects/osos/osos-process-log.md)
- Source: [process log](projects/osos/osos-process-log.md): tool research; PubPub was ruled out because its legacy service becomes read-only after 31 Dec 2026.
- Implemented by: [commits mentioning D-005](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-005)
- Supersedes or revisits: none

(d-006)=
### D-006 · Decision · accepted (2026-12-09)

**One public Git repository per project**

- Pages affected: [projects](projects.md), [OSOS process log](projects/osos/osos-process-log.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:26:32); [prompt 10-create-project-1-git-repository: Create project #1 Git repository](/provenance/prompts/10-create-project-1-git-repository.md); [process log](projects/osos/osos-process-log.md)
- Implemented by: [commits mentioning D-006](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-006)
- Supersedes or revisits: none

(d-007)=
### D-007 · Decision · accepted (2026-12-09)

**Levels x artifacts grid replaces the six layers**

- Pages affected: [how it works](how-it-works.md), [projects](projects.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:25:18); [prompt 09-followup-7: Replace six layers with levels × artifacts model](/provenance/prompts/09-followup-7.md)
- Implemented by: [commits mentioning D-007](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-007)
- Supersedes or revisits: Revisited by [Q-001](#q-001) and [D-001](#d-001).

(d-008)=
### D-008 · Decision · accepted (2026-12-09)

**Localization with gettext and po4a, served at /en and /fa**

- Pages affected: [translations](translations.md), [how it works](how-it-works.md)
- Source: [prompt 20-proper-i18n-for-site-gettext-po: Proper i18n for site (gettext/PO)](/provenance/prompts/20-proper-i18n-for-site-gettext-po.md)
- Implemented by: [commits mentioning D-008](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-008)
- Supersedes or revisits: none

(d-009)=
### D-009 · Decision · accepted (2026-12-09)

**Public hosting: only the static site and a read-only Git record are public; editors stay private while testing**

- Pages affected: [roadmap](roadmap.md), [how it works](how-it-works.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:39:10); [prompt 20-followup-1: Public hosting URLs and learn/ in build](/provenance/prompts/20-followup-1.md)
- Implemented by: [commits mentioning D-009](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-009)
- Supersedes or revisits: none

(d-010)=
### D-010 · Decision · accepted (2026-12-09)

**Fidus Writer chosen as first editor candidate**

- Pages affected: [OSOS process log](projects/osos/osos-process-log.md), [roadmap](roadmap.md)
- Source: [process log](projects/osos/osos-process-log.md); [author's instructions](/provenance/direction.md) (2026-12-09T14:34:12 and 14:37:32); [prompt 17-followup-1: Include Fidus Writer on equal terms](/provenance/prompts/17-followup-1.md)
- Implemented by: [commits mentioning D-010](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=D-010)
- Supersedes or revisits: Reopened by [Q-002](#q-002).

(p-001)=
### P-001 · Problem · resolved (2026-12-09)

**Language switch crashed**

- Pages affected: [translations](translations.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T13:25:18: "farsi crashes"); [prompt 09-followup-5: Fix Farsi crash; lead with ideals not layers](/provenance/prompts/09-followup-5.md)
- Implemented by: [commits mentioning P-001](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-001)
- Supersedes or revisits: none

(p-002)=
### P-002 · Problem · resolved (2026-12-09)

**Public pages linked to local addresses**

- Pages affected: [contribute](contribute.md), [about](about.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:42:34 and 16:45:16); [prompt 20-followup-3: Testing-phase wording; no local addresses](/provenance/prompts/20-followup-3.md)
- Implemented by: [commits mentioning P-002](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-002)
- Supersedes or revisits: none

(p-003)=
### P-003 · Problem · resolved (2026-12-09)

**Git record failed to load its files under /git/**

- Pages affected: [how it works](how-it-works.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T16:44:29)
- Implemented by: [commits mentioning P-003](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/search?q=P-003)
- Supersedes or revisits: none

(i-001)=
### I-001 · Idea · proposed (2026-12-09)

**MCP server so AI assistants can navigate OSOS (read-only)**

- Pages affected: [roadmap](roadmap.md)
- Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
- Implemented by: not implemented yet
- Supersedes or revisits: none

(i-002)=
### I-002 · Idea · proposed (2026-12-09)

**Questions, ideas and decisions with version history for everything**

- Pages affected: [this page](decisions.md), [roadmap](roadmap.md)
- Source: [prompt 24-opus-plan-audience-levels-q-p-i-d-mcp: Opus plan: audience levels, Q/P/I/D, MCP](/provenance/prompts/24-opus-plan-audience-levels-q-p-i-d-mcp.md)
- Implemented by: not implemented yet
- Supersedes or revisits: none

(i-003)=
### I-003 · Idea · proposed (2026-12-09)

**Pol.is-style deliberation**

- Pages affected: [vision](vision.md), [roadmap](roadmap.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:41:43)
- Implemented by: not implemented yet
- Supersedes or revisits: none

(i-004)=
### I-004 · Idea · proposed (2026-12-09)

**A history of what we know, with certainty levels**

- Pages affected: [vision](vision.md), [roadmap](roadmap.md)
- Source: [author's instructions](/provenance/direction.md) (2026-12-09T12:45:36)
- Implemented by: not implemented yet
- Supersedes or revisits: none

(i-005)=
### I-005 · Idea · proposed (2026-12-09)

**Verification process: human and expert review of AI-made content, factual checks against sources, and bug reports, before anything is marked reviewed**

- Pages affected: [AI provenance](provenance.md), [roadmap](roadmap.md)
- Source: author instruction, 2026-12-09
- Implemented by: not implemented yet
- Supersedes or revisits: none

(i-006)=
### I-006 · Idea · proposed (2026-12-09)

**Living knowledge: papers stay alive; every claim shows its history, counter-claims and how they were addressed, how many researchers accept it and why, and consensus statistics over time, including for contested topics**

- Pages affected: [vision](vision.md#living-knowledge), [roadmap](roadmap.md)
- Source: author instruction, 2026-12-09
- Implemented by: not implemented yet
- Supersedes or revisits: extends [I-004](#i-004).

(project-wlf)=
## Project #1: Woman Life Freedom propaganda

No entries yet. Questions, decisions and ideas for this project will be added here.

<!-- provenance-footer -->
