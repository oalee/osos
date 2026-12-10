#!/usr/bin/env python3
"""Append an activity entry for the dev dashboard.
Usage: dev/log.py <who> <status: running|done|failed|review> <ticket or -> "<what>" [link]
A 'running' entry for the same who+ticket is closed when a later done/failed/review entry arrives."""
import json, sys, datetime, os, tempfile
from pathlib import Path
F = Path(__file__).resolve().parent / "activity.json"
who, status, ticket, what = sys.argv[1:5]
link = sys.argv[5] if len(sys.argv) > 5 else None
data = json.loads(F.read_text() or "[]") if F.exists() else []
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
if status != "running":
    for e in data:
        if e.get("who") == who and e.get("ticket") == ticket and e.get("status") == "running":
            e["status"] = "closed"; e["ended"] = now
data.append({k: v for k, v in {"time": now, "who": who, "status": status, "ticket": None if ticket == "-" else ticket, "what": what, "link": link}.items() if v is not None})
fd, tmp = tempfile.mkstemp(dir=F.parent); os.write(fd, json.dumps(data, ensure_ascii=False, indent=1).encode()); os.close(fd); os.replace(tmp, F)
