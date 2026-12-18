## Temporary reviewer links
Run locally as the editor store owner, from the repository root.
Use the editor's OSOS_EDITOR_DB for SQLite or OSOS_EDITOR_USERS for an alternate JSON store.
```sh
python3 editor/guest.py create --root 'Sandbox' --days 2 --note 'Try comments' --out ~/guest.link
python3 editor/guest.py list
python3 editor/guest.py revoke GUEST_ID
python3 editor/guest.py revoke-expired
```
Use a configured non-WLF label. Share the new 0600 file privately, then delete it. Expiry is in Unix seconds.
