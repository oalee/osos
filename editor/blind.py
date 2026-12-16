"""Double-blind projects: reveal pseudonyms when the author marks a project published (stdlib only; used by tools/invite.py).

The real-name-to-pseudonym mapping lives only in users.local.json (mode 600, outside Git). Revealing writes <review_dir>/blind.json
(mode 600) with the time, who ran it and the mapping note that History shows, and appends a line to <review_dir>/reveal.log.
"""
import json, os, time
from pathlib import Path
import auth, pseudonym

HERE = Path(__file__).resolve().parent


def review_dir(config=None):
    cfg = json.loads(Path(config or HERE / "config.json").read_text())
    return Path(cfg.get("review_dir") or HERE.parent.parent / "osos-review"), cfg


def reveal(label, config=None, by="command line"):
    rd, cfg = review_dir(config)
    if label not in cfg.get("blind_roots", []):
        raise SystemExit(f"{label!r} is not a double-blind project (blind_roots in config.json)")
    f = rd / "blind.json"
    cur = json.loads(f.read_text()) if f.exists() else {}
    if label in cur:
        raise SystemExit("already revealed")
    users = auth.load()["users"]
    pm = pseudonym.mapping(label)
    names = {p: users[k]["name"] for k, p in pm.items() if k in users and users[k].get("name") and users[k]["name"] not in ("Guest", p)}
    for k, u in users.items():   # the author's one pen name (the site's profile) names her in this project too
        pen = auth.pseudonym_peek(u, label) if auth.is_real_author(u) else None
        if pen and u.get("name") and u["name"] not in ("Guest", pen) and not u.get("revoked"):
            names[pen] = u["name"]
    cur[label] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "by": by, "map": names}
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as h:
        json.dump(cur, h, indent=1)
    os.chmod(f, 0o600)
    lg = os.open(rd / "reveal.log", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(lg, "a") as h:
        h.write(f"{cur[label]['at']}  revealed names of {label!r} ({len(cur[label]['map'])} people) by {by}\n")
    return cur[label]
