# Section review and the contribution meter

AI draft, not reviewed by a person.

## C24

The private editor config has a disabled `features.part_maintainers` switch.
A `part_grants` entry maps an account ID to exact editor document keys and
lists of heading names. For instance, a fixture can use

```json
{"part_grants": {"oak": {"One/text.md": ["Methods", "Materials"]}}}
```

The account still needs an explicit reviewer grant on that paper, a current
person session and the editor's person decision setting. The Changes dialog
offers Accept on eligible proposal paragraphs. The server checks the current
version, submitted marks and shown wording under the save lock. A heading
name must be unique. Each Markdown hash heading starts a separate section,
including subheadings. Ambiguous, structural and unplaced changes go to the
owner. Self-review, agent accounts, private or blind roots, WLF and copies
are excluded. No new right to edit, decline, undo, invite or publish.

## CJ-15

The disabled `contribution_meter` setting in `site/chipin.yml` gates
`kind_pauses`, a mapping from intake kinds such as `idea` to ISO dates.
The date is the first day open again, in UTC. A pause can only narrow an
existing intake. Safety reports, name removal, withdrawal and status stay
available under their existing access rules.

For author controls, the editor, say service and builder need the same
reviewed snapshot, selected with `OSOS_CONTRIBUTION_METER`. Use a separate
private directory outside Git and any public tree. The editor writes
`contribution-meter.json` there with mode 0600. The builder only needs
a read-only copy of that file. Keep preview separate. An empty fixture starts with

```json
{"counts":{"waiting":0,"total":0,"median":0,"done":0,"ads":0,"names":0},"pauses":{}}
```

With the snapshot configured it supplies both counts and dates in place
of the manual settings. A signed-in site author uses **Pause kinds** in the
decision inbox. **Refresh counts**, Pause and Resume each replace the snapshot
under the queue lock. Forms read it on request. Rebuild the static door and
video pages after refreshing, changing or expiring a pause. Nothing schedules
refreshes or releases. Refresh before the first build with real counts.

The meter covers the private notes and open-writing queue, excluding returned
drafts from waiting. It uses the retained outcomes log for answers, including
returns and declines. The 30-day window includes today. The last 20 answers
with known submission dates determine the median in calendar days, including
half days. The displayed promise is at least seven days and at least the
configured answer time. Separate account, join, manuscript and legacy report
stores are outside this meter. No message, reason text, key or identity goes
to the builder. Only the two designated decline categories have public counts.

## Decisions for the author

Keep both switches off pending approval of named human reviewers and sections,
aggregate visibility, the private snapshot location and refresh responsibility.
No database migration for these two features. Rebuild the editor assets for
the new controls. The CJ-P1 prerequisites are described in [contribution-p1.md](contribution-p1.md).

Offline checks use `python3 -B tests/test_c24.py`, `python3 -B tests/test_cj15.py`
and `python3 -B tests/test_cjp1.py`.
