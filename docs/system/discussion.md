# Rehearse public discussion

AI draft, not reviewed by a person.

Run `python3 -B tests/e2e_rehearse.py discuss` and
`python3 -B tests/test_discuss.py`. These exercises use a synthetic release,
in-memory SQLite, two writers, a reader and a site author. They open no ports.

1. With either `proposal_comments` or `moderation` off, check that the route
   refuses reads and writes. The static item keeps its closed line.
2. In the fixture only, turn both on. Use the existing account upgrade
   (`identity.upgrade`) to add the public post index and private follows.
   Keep the private review store separate. Rebuild the shell and item
   projection together. Pin `follow_release_api` to the approved API directory
   with items, projects, papers and people. Check the paper tag matches
   the reading page. Keep the separate anonymous say preview off.
3. Open an idea, problem, question, project and released paragraph. Check
   the link to Discussion. Change the text before sending a paragraph note.
   The stale form must fail. A lost paragraph keeps its thread on the paper.
   Check WLF and an excluded item have no working link.
4. Send a message. The author sees it in First look. The public reader
   sees nothing until a different person admits it. Check the first five
   submissions across papers and items in a day. The sixth must wait.
   After seven days the limit is fifty. Each revision uses one submission.
5. Reply to a reply and quote it. Mention a writer by selecting a pen name
   from the latest 50 participants. With `notifications` on, follow the thread.
   Check one in-app notice for the same reply and no outgoing mail. Unfollow.
   Report the quoted message for a privacy concern. Its history and quotes
   must disappear too. Check the Safety queue and the reporter's receipt.
6. Mark a reply as the answer on a question. Resolve with an outcome and
   public reason. Reopen. Check that removing an author's grant blocks
   another decision. Compare Newest with Most helpful. The latter puts
   marked answers first, then resolved threads, then more distinct writers
   replying. Newer threads break ties. Ten roots or twenty replies per page.
7. Check keyboard focus, headings, names and the reply form with a screen
   reader, in light and dark at 375 and 1366 pixels. The optional browser
   rehearsal checks a disclosure with Tab and Enter and rejects overflow.

Stop on any leak, stale approval, failed receipt, missing grant check or
inaccessible control. Leave both switches off. Turning off `proposal_comments`
also closes existing proposal comments. It leaves the private intake records
and Safety cases in place. Never publish a queue export.

## Decisions for the author

- Decide whether to open both uses of the shared switch after rehearsal.
  Public reading includes approved edit history and current pen names.
- Confirm staffing for First look and Safety. Site authors handle records.
  Paper authors handle their own paper. A writer cannot admit their own post.
- Decide whether to enable the existing in-app notifications switch for
  mentions, replies and thread follows. No email is needed.
