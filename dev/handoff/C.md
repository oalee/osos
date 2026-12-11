# For stream C: server changes needed after your handoff (from builder-workbench)

Do not edit while C works. When C is done, in `dashboard/server.py`:

1. `say_path()` (about line 631) defaults to `/home/al/claude/osos-say/pending.jsonl`. Make it `None` when `say_pending` is not in the config (messages feature off: `read_messages()` returns `[]`, Approve endpoints say "messages not configured") and resolve a configured value against `ROOT` like other paths (today it is relative to the working directory).
2. Approved messages write to `ROOT/"site/messages/..."` (about lines 700-750). Read the folder from config (`messages_dir`) and disable the feature when absent.
3. Lock `activity.json` writes in the server with the same lock as `dev/log.py`: `fcntl.flock` exclusive on `<activity>.lock` around read-modify-write (log.py already does this; the server's writers do not).
4. `activity.json` rows can now have `status: "closed"` plus `stale: true` (stale running rows swept by log.py). "Working now" should list only `status == running` without `ended`; optional label for `stale` in the Activity tab.
5. Start with a clear error when a data file is missing or malformed (`tools/check_workbench.py` shows how: it names file and line). Today a bad `activity.json` reads as empty.
6. `by: "author"` is hard-coded; add `user` to config.
7. `index.html`: "OSOS" strings and `osos.*` localStorage keys (task 9 of docs/WORKBENCH-REVIEW.md); README promises none of them.
8. Optional: `dashboard/demo/config.json` runs on port 8137 (8091 was taken); `docs_allow` there is `["*.md","docs/**"]`.
9. Packaging: move or copy `dev/log.py` and `tools/check_workbench.py` into the workbench folder when it gets its own name; README then needs the paths updated.
