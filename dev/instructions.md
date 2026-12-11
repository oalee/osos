# Standing instructions from the author. The dev dashboard adds entries here; the coordinator reads them every cycle.
# Each entry: "## YYYY-MM-DD HH:MM", then "Status: active|done", then the text.


## Deliverables (B4, 2026-12-11)
- Each cycle, before new work, read `python3 tools/deliverables.py list --status sent_back` (note, who, when, tickets; also `project_deliverables.sent_back` in `/api/status`). Mark a deliverable ready with `python3 tools/deliverables.py ready <slug>/<id> --open <url> --step "..." --minutes N --evidence <shot|commit|link> --by <agent>`; there is no approve command, a person approves on the project page of the local preview.
