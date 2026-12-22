# Joining a project

The English project home links to **Tasks and people · Ask to join**. The account page at
`/account/project-join/?project=<public-slug>` returns people to that project after sign-in.
The public build reads no account data. Tasks, pen names and credit appear on the signed-in project
page. Only the applicant and active leads can read a request and its answer. **For you** links back
to the project without quoting private text.

A lead describes the task and how to tell when it is done. Team tasks are for leads and members.
Anyone signed in with an eligible account can take a task marked **Open to all**. Only the person
who took it can mark it finished. Finishing gives helper credit. A helper has the same permissions
as any other visitor with an account.

An applicant writes a sentence about what they will do or chooses a task they took, including one
they finished. One request may wait per person per project. At 14 days **Sent, waiting** becomes
**No answer yet** on the project page. The request stays open. A different person with a lead
grant must give a reason to accept or decline. After a decline the person may ask again.
History retains the outcome and reason. No AI can decide.

## Integration

- Both the static build and the account service require `features.project_join` (false) and
  `project_join_projects` (empty list of public slugs). The server also checks the current
  `follow_release_api` directory's `projects.json` on each visit and action. Private, blind,
  withdrawn and WLF projects are excluded. The separate anonymous contact form is unchanged.
- The existing offline `identity.upgrade` on a stopped account snapshot adds `project_tasks`,
  `project_requests`, `project_members`, indexes and a deletion trigger. Include these in account
  backups. Deletion drops membership and waiting requests and frees unfinished tasks. Finished
  tasks and decided requests remain. Rebuild English project homes with matching switches.
  Turning the switch off closes the route and member projection while retaining the records.
- RECORD-EDIT can call `project_join.lead_ids(db, store, slug)` in its account transaction after
  validating a public project. It reads active `project:<slug>` author and maintainer grants,
  independent of task rollout. A global or manuscript author grant alone gives no authority.
- WRITE-COLLAB can call `project_join.member_ids(db, store, slug)` for the private set of active
  lead and member account IDs. It returns an empty set when participation is closed or unavailable.
  Recheck on each use. Never serialize this set to a page. Acceptance only adds a row in
  `project_members`. Removing that row revokes membership without changing history.
  Workspace permissions and proposal decisions stay with their respective services.

## Offline rehearsal

Run `python3 -B tests/test_project_join.py` and `python3 -B tests/e2e_rehearse.py project_join`.
The rehearsal covers open, taken, helper, lead and member views. The browser step checks keyboard
order and submission at 375 and 1366 pixels in both themes. English strings awaiting translation
are in `editor/project-join-waits-for-farsi.json`.

## Decisions for the author

Keep participation off until the author chooses the released projects and human leads, confirms
response capacity and agrees to pen-name visibility and retention of completed work and decisions.
Workspace access needs its own review. No new hosting or paid service is required.
