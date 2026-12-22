# Copies of this paper

A member can compare a private copy with the latest release or its starting version. With `open_copies`, the owner can preview an update, choose the final wording for each conflict and undo the last update. Only released text comes in. **Propose these changes** opens the existing proposal form. Sending still needs a separate action. The existing `copy_updates` switch controls the additional invited workspace rollout.

With `public_copies`, the original shows a count and links to the list. Each page shows up to 50 public saves. The family tree groups the page by source version. Ahead counts paragraphs changed, added or removed from that version. Behind counts later releases. The last change is the manuscript commit date captured when the owner offers a save. Older entries fall back to the date offered. Later private edits stay out of public views. The picker and comparison each check access to the other public save again.

With `own_paper_from_this`, an eligible writer can start a separate private paper. It keeps the released source credit and licence. A public save also needs `public_copies`, consent and a human first look. The reading page shows up to three based papers and links to all of them. See [project start](project-start.md) for ideas and problems.

## Waits for Farsi

* Copy pages in `editor/public_copies.py` use the page translator. Pending strings cover the copies heading, public notice, search and filters, family tree, version and date labels, comparison picker, paragraph and screen reader labels, update and proposal links, and independent paper title.
* The English paper bar in `shell/paper-bar.js` adds copies, based papers, author, version and start labels. The editor dictionary in `editor/writer.yml` changes the English text for `behind`, `copyOnly` and `unmatched`.
* The item translator in `tools/items_index.py` adds “Start a project from this” and “Projects built on this”. The account translator covers “Built on”, source unavailable and changed credit in `editor/project_start.py` and `say/project_lineage.py`.

## Decisions for the author

* Keep public copies off until a person can handle first looks, reports and removals.
* Keep independent papers off until the licence, source credit, assets, storage and removal rules are confirmed.
* Keep project starts off until review and release arrangements are confirmed. A person chooses each public project.
