# Opening a project: plan (coordinator, claude-opus-5-5, 2026-12-10)

The author: "I still cannot open a project." Today `/en/start-a-project/` is only a template page. Projects are hand-registered in `site/map/graph.yml`, and only `wlf-propaganda` has its own repository. The author asked for all ways to be possible.

## Principle
One record per project: a Git repository in the `osos` organisation on Forgejo containing `project.yml` and an `index.md`. The site, the Explorer, the API and the editors read only that record. Reuse Forgejo's built-in template repositories; do not build a project database.

## project.yml (the record)
```yaml
title: Plain title
summary: What is wanted and why, at most 60 plain words
status: idea | proposal | active | paused | done
topics: [propaganda, education]       # existing topic slugs; found by topic, never by number
serves: way/w-3                        # optional: goal or way it serves
links: [{type: supports, to: osos}]
licence: CC-BY-4.0 (text), MIT (code)
reviewed: false
```

## Three ways in (all end in the same record)
1. **Author, directly:** `tools/new_project.py "<title>"` creates the repository from the template through the Forgejo API, fills `project.yml`, and the next build shows it. *Needs:* a Forgejo API token with repository rights, stored in a git-ignored file the author creates (question A-011).
2. **Anyone with a Forgejo account:** sign up, press "Use this template" on `osos/project-template`, and give the repository the topic `osos-project`. The build discovers it through the public Forgejo API (no token), and its page is marked "unreviewed" until the author approves. *Needs:* open sign-up on Forgejo, which is an account setting (question A-012).
3. **Anyone, no account:** a three-question form on the site ("What is the problem or idea? Who is it for? What would help?"). It sends a request that appears in the author's dev dashboard. "Approve" runs way 1. *Needs:* a small form endpoint behind the public web server, so a route must be added with sudo, like the MCP route (question A-013), and spam protection (a rate limit and a simple question).

## Site changes
- The build reads `project.yml` from every repository with topic `osos-project`, plus the existing ones. It replaces the hand list in `graph.yml` (existing entries are migrated into their repositories or kept as stubs until then).
- `/en/projects/` gets an "Open a project" button at the top. It explains the three ways in one screen and starts the form.
- A new project page shows the overview, the status and an "Open in editor" button. That button appears once the editors are chosen (A-002): Overleaf-like for source and LaTeX writers, Google-Docs-like for rich text. Both save into the same repository.

## Order
1. Template repository plus way 1 (needs A-011), and site discovery plus way 2 (works with read-only access).
2. The form plus dashboard approval (way 3, needs A-013).
3. The "Open in editor" button for both editors (needs A-002).

## User stories covered
US-70–US-74 (guided proposal), US-103 (propose under a goal or way), W-10 (proposals anyone can write).
