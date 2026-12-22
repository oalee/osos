# Contributing to the OSOS platform

AI draft, not reviewed by a person.

Pick a [task](https://ososcience.duckdns.org/en/contribute/tasks/), follow the [developer guide](https://ososcience.duckdns.org/en/contribute/code/) and [run a local copy](README.md). You can prepare a patch offline. Forge registration is closed.

## Find a first task

The English task list includes starter cards tied to public sources and numbered passages. Follow the link and check the wording against the source. On the science timeline, Tree is the main view. Story walks through selected moments and links back to Tree. Check the linked profiles and evidence before treating a comparison as historical influence.

## Paper changes and platform changes

For a paper correction, [sign up](https://ososcience.duckdns.org/account/signup/) with a pen name and follow [the paper guide](https://ososcience.duckdns.org/en/contribute/#paper). Make one private copy of the released Open science paper. Start from the paper to keep your place through signup. Save your recovery codes and finish setup. Use the section links, references and figures to check a passage, then explain the correction in your proposal. Every new proposal gets a first look. If the author asks for changes, revise the same copy and send the next round under the same number. Only accepted wording earns credit. Publishing is separate. Co-writing needs an invitation.

Returning to a draft? Choose **Go to my copy** on the paper or open your account to find your saved work and read the decisions. Check there for replies while notifications are off. WLF stays outside collaborative editing.

**Built but off** are the paper logic map, AI review, LaTeX import and export, private access for your own AI agent through MCP, Git sync for paper copies, reviewer practice and applications, and notifications. The forms to propose data, offer resources or share another person’s idea with consent are also off.

For platform work, the public task list and local preview are available. Private resource offers, design reports, reader error reports and project creation are switched off. Paper proposals cannot carry code patches. The [system inventory](docs/system/02-infrastructure.md#1-today) explains which features are active.

## Clone and start a branch

On Linux use Git, Python 3.11+ with SQLite, PyYAML and Beautiful Soup 4 for the task tests. Clone the main repository from the public Git host.

```sh
git clone --depth 1 https://ososcience.duckdns.org/git/osos/osos.git
```

Choose a short branch name. Replace both example values with your public pen name and a non-identifying address. Commit metadata is public and a pen name cannot guarantee anonymity. These settings apply to this clone. Check both identities because environment variables can override them.

```sh
cd osos
git switch -c fix-task-link
git config --local user.name "River Finch"
git config --local user.email "river-finch@example.invalid"
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

## Build and run locally

From the checkout root, build a small offline site and open the printed localhost address. It includes the code guide, task lists and How OSOS works. Stop with Ctrl+C. Rerun after changing sources.

```sh
python3 -B tools/dev_preview.py site
```

For the full MyST and Astro site follow [the full build instructions](README.md#local-development) on a prepared build host. That build needs Docker, registry access and separate paper and study checkouts. A standalone clone can run the preview above.

The editor API needs only Git and Python with the project’s Python dependencies. For the browser UI, first follow the [README editor build](README.md#local-development) using Node 22 and npm in the editor directory. Use the lockfile and build the JavaScript bundle. Return to the checkout root.

```sh
python3 -B tools/dev_preview.py editor
```

Open the printed one-use links for Finch (author) and Robin (reviewer) in separate localhost browser profiles. Try suggesting a change to the sample document as Robin and inspect it as Finch. The dev configuration binds to loopback on a free port, with a temporary SQLite database, practice Git repository and review directory. Live typing and public registration are off. Use invented text only. Local fixtures have no production privacy list. Ctrl+C discards the session.

## Style and tests

Match neighboring files. Prefer small functions, descriptive names and four spaces for Python. Change source YAML, templates and shell styles. Leave generated outputs out of the diff. Keep interface strings in the existing language mapping, preserve lang and dir and use logical CSS properties. Check narrow and wide layouts and keyboard navigation. New Farsi copy is paused.

Add an offline regression test using synthetic fixtures. For this guide run the task tests and check whitespace. Node enables the optional reader check. For other changes also run the corresponding individual Python test files under tests.

```sh
python3 -B tests/test_tasks.py
git diff --check
```

For documentation changes run `python3 -B tests/test_signup_copy.py`, `python3 -B tests/test_how_diagram.py` and `python3 -B tests/test_opening_plan.py`. After editing the English How page source, run `python3 -B tools/how_page.py --text` and include the updated English Markdown copy. Keep the existing translation catalogue intact.

## Commit and prepare a patch

For a tracked change, select only relevant hunks. Inspect the staged patch before committing. Adapt the example message to the change and follow the AI disclosure rules below.

```sh
git add -p
git diff --cached
git commit -m "Fix the task link in the code guide"
git log -1 --format=fuller
```

Keep your branch local. **Patch upload and push-to-propose are off.** When preparing a proposal, include the reproduction, expected behavior, test results, privacy impact, rollback plan and desired Git credit. Keep security reports private.

A merge does not publish the site. The release maintainer checks the pending changes, runs privacy checks, builds staging and verifies the approved version before promoting it. Contributors stop at passing tests.

## Decisions for the author

Keep the pilots above off pending evidence checks, reviewer staffing, consent and retention rules, private repository access, upload limits and any provider or delivery costs. See the [opening plan](docs/design/opening-plan.md).

Public pull requests are **OFF**. Choose an intake host and confirm moderation, isolated review and pen-name attribution before inviting forks for submission.

Private code submissions are **OFF**. The [worked task and submission guide](https://ososcience.duckdns.org/en/contribute/tasks/send/) shows how to save a text patch locally with `git format-patch main --stdout > change.patch`. Do not send it to a public mirror.

Before opening intake, the author needs to approve independent review, a private queue and an isolated environment for testing changes. The `platform_proposals` switch in `editor/config.json` requires OSOS accounts, the inbox and inbox decisions, receipt withdrawal and an active review period. Rebuild the task pages after changing it. The form sends a text patch of at most 200 KB to the private Code queue. The original mail headers are discarded. Check the diff for identifying information before sending. Save the receipt to see the decision. If asked, submit a corrected patch under the same title and keep the new receipt. A reviewer must never run the patch with access to production. Acceptance does not apply or release code.

The read-only forge bridge (`forge_bridge`) mirrors approved activity in fixtures. Push-to-propose (`forge_push`) receives changes in disposable storage for private review. Both are off. Before enabling either, review the exported fields or the isolation of the receiving service, respectively.

The author also needs to decide whether to adopt the review and credit rules below.

## Who decides

[Governance](site/governance.md) gives the founder the platform decision under a sunset clause. Sign-up is open. Only the author adds [decision entries](site/decisions.md). AI may assist. People decide. Follow the [code of conduct](site/code-of-conduct.md).

**Proposed rule, not yet decided by the author**

1. Describe one problem, who encounters it, the release commit, route or source lines, a reproducible example, alternatives including doing nothing, and the expected change. Supply a small patch, offline tests, privacy impact and a way to undo the change.
2. An independent human reviewer reproduces the problem in isolation, checks both languages, accessibility and privacy, runs the tests and records objections. Ask a Persian reader to verify Persian changes. Changes to approval rules need a second person applying the previous rules. Never run outside patches with production access. Keep security reports private until fixed.
3. The founder accepts, declines or requests changes with reasons. Keep objections and the outcome on record. Link the problem, decision, commit, test and release. A merge alone grants no release permission.

## Keeping the record

Follow the [schema](schema/record.schema.json) and [rules](schema/rules.yml). For platform implementation problems use an issue in the osos scope. Link an idea or decision to the problem with addresses. Keep project-scoped IDs stable and titles, audience, status and links consistent in site/decisions.md and site/map/graph.yml. Use feature for reader-facing changes and technical for implementation. Record the claim, options, reasons, method, human decider, consequences, dated status history and links. Connect an OSOS decision to one principle. Run `python3 -B tools/records.py check` and `python3 -B tools/idea_map.py --check`.

## Code credit and privacy

**Proposed rule, not yet decided by the author**

Preserve Git commit authorship under each contributor’s chosen public name or pseudonym. With consent, list CRediT-like roles alongside the change, such as Software for implementation, Validation for testing, Conceptualization for design and Writing – review & editing for review. Code credit alone does not confer paper authorship.

Label AI-assisted changes in the proposal and commit. Identify the tool, its work and what a person checked. End unreviewed AI commits with “AI draft, not reviewed by a person.” Keep the label on generated text and translations pending human review.

Check your Git author name and email before committing. Use a non-identifying address and inspect the diff, history and screenshots. Keep credentials, invitations, private messages, reviewer identities, local paths and participant data, WLF data and account databases out of patches, prompts and logs. Use invented fixtures. Keep internal IDs off public pages. WLF stays outside collaborative editing. Do not publish, deploy or rewrite history as part of a contribution.

## Updating the task list

The build reads the gap and migration tables in [Infrastructure](docs/system/02-infrastructure.md), open OSOS issues and platform-tagged problems. The first two migration steps are complete. Mark later completed changes with `(done)` in the change column. During the translation pause reuse existing wording and keep translation hooks. Define first checks and effort estimates in [the generator](tools/tasks.py).

For a public finding, add a line like this to a tracked `docs/**/findings-*.md` file. Change `[open]` to `[closed]` to remove it. Only use public summaries. Never import private review notes.

    - [open] Check keyboard navigation | پیمایش با صفحه‌کلید را بیازمایید | S | HTML | contribute/

Use S, M or L and a destination of `contribute/`, `problems/` or `how-it-works/#parts`. Use the site preview above to check both lists.
