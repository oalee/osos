# Contributing to the OSOS platform

AI draft, not reviewed by a person.

Pick a [task](https://ososcience.duckdns.org/en/contribute/tasks/), read the [design](docs/system/) and [run a local copy](README.md). You can prepare a patch offline. Forge registration is closed.

## Decisions for the author

Private code submissions are **OFF**. The [worked task and submission guide](https://ososcience.duckdns.org/en/contribute/tasks/send/) shows how to save a text patch locally with `git format-patch main --stdout > change.patch`. Do not send it to a public mirror.

Before opening intake, the author needs to approve independent review, a private queue and an isolated environment for testing changes. The `platform_proposals` switch in `editor/config.json` requires OSOS accounts, the inbox and inbox decisions, receipt withdrawal and an active review period. Rebuild the task pages after changing it. The form sends a text patch of at most 200 KB to the private Code queue. The original mail headers are discarded. Check the diff for identifying information before sending. Save the receipt to see the decision. If asked, submit a corrected patch under the same title and keep the new receipt. A reviewer must never run the patch with access to production. Acceptance does not apply or release code.

The author also needs to decide whether to adopt the review and credit rules below.

## Who decides

[Governance](site/governance.md) gives the founder the platform decision under a sunset clause. While sign-up is closed only the author adds [decision entries](site/decisions.md). AI may assist. People decide. Follow the [code of conduct](site/code-of-conduct.md).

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

Check your Git author name and email before committing. Use a non-identifying address and inspect the diff, history and screenshots. Keep credentials, invitations, private messages, reviewer identities, local paths and participant data out of patches, prompts and logs. Use invented fixtures. Keep internal IDs off public pages. WLF stays outside collaborative editing. Do not publish, deploy or rewrite history as part of a contribution.

## Updating the task list

The build reads the gap and migration tables in [Infrastructure](docs/system/02-infrastructure.md), open OSOS issues and platform-tagged problems. The first two migration steps are complete. Mark later completed changes with `(done)` in the change column. Add bilingual first checks and effort estimates in [the generator](tools/tasks.py).

For a public finding, add a line like this to a tracked `docs/**/findings-*.md` file. Change `[open]` to `[closed]` to remove it. Only use public summaries. Never import private review notes.

    - [open] Check keyboard navigation | پیمایش با صفحه‌کلید را بیازمایید | S | HTML | contribute/

Use S, M or L and a destination of `contribute/`, `problems/` or `how-it-works/#parts`. Run `python3 -B tools/tasks.py "$DEV/html"` to preview both lists.
