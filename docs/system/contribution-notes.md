# Contribution door and private notes

AI draft, not reviewed by a person.

The static door builds six separate intent pages and embeds the same choices in
native dialogs. The existing guide remains under “How taking part grows”.
Open skill rows point to generated task subsets. The question and claim lists
use the existing static help and check filters. A closed row gives a reading
alternative. The meter accepts only integer totals from a reviewed snapshot
in `site/chipin.yml`. With no snapshot it reports unavailable. The public
builder never opens the inbox.

For example, the reader can link to
`/en/contribute/?do=error&on=%2Fen%2Fpapers%2Fopen-science-civic-tech%2F%23p-intro-1`.
The router also accepts a trailing paragraph fragment. Enabled static actions
link directly to the equivalent `/say?note&lang=en&do=error&on=…` for script-free
browsers. Static HTML alone cannot interpret a hand-typed query. A GET reads
only the local public build selected by `OSOS_NOTE_PUBLIC`, never an external URL.
The form posts to `/say?note`. The 2,000-character acceptance limit supersedes
the 1,000-character sketch. Source references are inert text.

Each submission in the existing private queue has its own receipt digest.
Submissions of the same kind at the same place share a group key. A withdrawal
deletes only that submission, including when it was first in the group. The
existing status form asks for confirmation. No raw submissions may be promoted
by the dashboard. The separate inbox preview commit is only for the base
before CJ-05. Omit it when integrating the CJ-05 queue adapter, which owns
grouped decisions and AI attribution.

Run `python3 -B tests/test_contribution_door.py` and
`python3 -B tests/test_contribution_notes.py`. The fixtures supply all settings,
reader files and scan words. The optional layout check accepts `FIREFOX` pointing
to a local binary. The preview also uses `tests/test_collab_inbox.py`.

## Decisions for the author

* Leave both lists in `note_kinds` empty, `features.reader_reports` and
  `receipt_withdraw` false. Enabling a kind requires all three gates, an
  unpaused queue, a configured public build and a working private scanner.
  Rebuild static pages with the matching settings. The legacy report intake
  also depends on the reader reports switch. Review both before any activation.
* Before inviting writing, review the threat model with an expert familiar
  with Iran, hosting and Tor access, proxy and error logs, the Persian wording,
  and retention after an answer. The form only describes its own storage.
  Review the additional sensitivity of paragraph-level duplicate counts.
* Choose whether to release aggregate counts, how to maintain the snapshot,
  and the initial allowed scope. A single-paper pilot needs a further scope
  restriction before activation. WLF collaboration remains excluded.
