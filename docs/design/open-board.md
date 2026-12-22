# One open task board for building OSOS

AI draft (claude-opus-5-5, 2026-12-22), not reviewed by a person.

## Why
The author, 2026-12-22: "we had so many tasks; store them properly so we can continue, maybe a Jira board, so that development of
the platform is open too." Today work lives in five places: builder prompts in a private folder (osos-coordination/tasks, 37
files, statuses stale), two logs (CLAUDE.md, CODEX.md), task lists inside design documents (RPR-01..05, ORG-01..07), the opening
plan's steps, and questions for the author in chat. Nobody outside can see what is being built or why, and a new session has to
dig through all five.

## Choice: the forge's issues and board, not Jira
- **Jira** is closed software on someone else's server: the opposite of Open Source Open Science.
- **Our Forgejo** (`/git/osos/osos`, open source, already public read-only) has issues, labels, milestones and kanban project
  boards. Zero new software. Anyone can read; today only the admin writes.
- **OSOS's own issue lists** (`issue_lists`, Step 3 of the opening plan) are per paper and switched off. Later, platform work
  should become issues of the OSOS project on OSOS itself (`forge_bridge` exists for this): that is the end state, not the start.

## Shape
- **One issue per piece of work.** Title in plain words; body: goal, why (the author's words, in plain English), done-when,
  links to the idea/problem record it serves and the design document. Never: private paths, account links, WLF content, secrets.
- **Labels.** `owner:claude`, `owner:codex`, `owner:author` (a decision only the author can make); `area:` contribute, organize,
  people, learn, video, release, infra; `kind:` build, fix, rehearse, design, decision.
- **Board columns.** Waiting on the author · Ready · In progress · In review · Done.
- **Milestones.** The opening plan's steps 1-6, plus "Organize at scale" and "Researcher pull requests".
- **Builder prompts stay** in osos-coordination/tasks (they carry local paths) and name their issue number; the issue is the
  public record.
- **History in Git.** `tools/board_sync.py export` writes `docs/board/issues.yml` at each release, so the board survives the forge
  and its history is in the record like everything else.

## Later
When OSOS accounts can comment, link each issue to a discussion on the matching OSOS record, so contributors can pick up work.

## Operating the board

The 22 December 2026 inventory is a curated snapshot. Use a stable public task ID even when the title changes.
Keep the ID in the hidden issue marker. Group repeated handoffs under that ID. A merged implementation or a
completed review counts as done. A builder handoff awaiting integration is in review. Opening a feature is a
separate decision from completing its rehearsal. The cancelled film draft is represented by the decision on
whether to commission it. The English Git guide was delivered with C16. The history covers work packages from
the preceding week, combining individual commits, retries and release bookkeeping.

Each row links a public record to a design or system note. Use plain English in the four prose fields.
Keep links in the links list. Validate every change before committing. The tool screens the original YAML,
the parsed fields and the rendered issues using the existing private-word scanner. Keep the lists private.
The inventory uses PyYAML block format with keys in insertion order and a wrap width of 110. Review public
wording by hand too. A scanner cannot judge whether a description reveals private circumstances.

1. Run `python3 -B tools/board_sync.py` or append `plan`. This reads local files only. It assumes an empty board
   until the first export. Later plans compare against that snapshot and cannot detect newer edits on the forge.
2. Run `python3 -B tests/test_board_sync.py` for the offline fixture. The tests use PyYAML and Beautiful Soup.
3. Claude checks the plan and runs `python3 -B tools/board_sync.py apply` from the integration checkout.
   The script uses the mirror tool's admin login only for online operations. Forgejo 15 uses the repository
   REST API for issues, labels and milestones and the session web API for projects. Both go directly to the
   local forge. Check the Projects and Issues features are enabled. Verify the five columns including closed
   issues, and check signed-out visibility. The session routes and markup need verification on a forge upgrade.
4. Claude runs `python3 -B tools/board_sync.py export` after reconciliation and at each release. Review and
   commit `docs/board/issues.yml` alongside the release. The snapshot contains issue numbers, open or closed
   state, board positions and managed fields only. Comments, participants and unrelated labels stay on the forge.

The inventory controls the next apply. Export any manual changes first and reconcile them in the inventory.
Apply can reopen an issue or move it back. It never deletes missing rows. Keep finished rows with status
`done`. Only one operator should apply at a time. If interrupted, inspect the board and retry with the same
IDs. Stop on duplicate markers, unexpected columns or a rejected export. Resolve the discrepancy before retrying.

## Decisions for the author

The waiting column lists decisions about participation, visibility, editorial policy, production and expenses.
The board grants no permissions and changes no feature switches. Consider linking it to record discussions
only after a staffed discussion trial.
