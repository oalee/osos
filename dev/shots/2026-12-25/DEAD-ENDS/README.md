# Tried, didn’t work

25 December 2026 · AI draft, not reviewed by a person.

The 40 Chromium captures cover English and Persian at 390 and 1366 pixels in light and dark themes. Each combination shows the landing wall, the platform project, the index, a filtered result and the proposal form. The form uses a synthetic signed-in member with intake enabled only in the fixture. The public screens use the checked-in switches. The landing fixture uses sample problem counts.

Run `tests/pw_dead_ends.py` with its two documented commands. The first builds the affected pages from local public static inputs. The second runs offline in the existing browser image. It also checks paging, reset, no matches, project links and an opt-in fixture with a public reason. The account handler tests live in `tests/test_dead_ends.py`.

## Release review

The project builder writes both indexes and the two assets. Each eligible project has one list in `site/projects/<slug>/dead-ends.yml`. Summaries of dropped explorations and rejected videos are AI drafts. Their evidence links point to the earlier English records.

The `dead_end_proposals` switch is off pending owner coverage. When enabled in the editor and rebuilt site, selecting a project offers a private proposal. Only an active author with the matching project grant can decide another member’s proposal. After acceptance, the owner downloads a patch for the normal reviewed release. Check it with `git apply --check dead-ends.patch` against the release source. It appends accepted records without the decision notes, ticket or account details. No database migration or automatic publication is involved.

Public copies are separately off. When enabled, an author can add a public explanation to a declined public proposal. Only that explanation appears alongside the public title and pen name while the revision and decision remain current. Private reasons are never copied. No private editor data is needed by the static build.
