#!/usr/bin/env python3
"""Personal invite links for the OSOS editor (https://ososcience.duckdns.org/edit/). The invitation link signs a browser in without requiring separate sign-up.

  tools/invite.py create --name "Name as shown on commits" --role author|reviewer [--roots "WLF paper"]
  tools/invite.py list
  tools/invite.py revoke USER_ID
  tools/invite.py guest [--role reviewer|author] [--roots "WLF paper"] [--start FILE]   a guest with a random pseudonym
  tools/invite.py bundle [--roots "WLF paper"] [--question "..."] [--start FILE] [--note "for me only"]
                                          ONE link for a reviewer: the paper in the editor, and the same person (same pseudonym, same
                                          token) in the ideas workspace and the reply box of the site (invite file of tools/chipin.py)
  tools/invite.py reveal "WLF paper"      the project is published: names are shown instead of pseudonyms (logged; old saves keep pseudonyms).
                                          Refuses first if a comment or reply contains an entry of the private word list (tools/privacy_scan.py, R9).

Double-blind projects ("blind_roots" in editor/config.json): everybody, the author too, is shown under a pseudonym; only
this local command line (and editor/users.local.json, mode 600) knows who is who. `list` prints the mapping for the author.

`create` writes the link ONLY into editor/invites.local.txt (git-ignored, mode 600; OSOS_INVITES_FILE names another file, for tests) and prints just the user id.
Tokens are stored hashed (editor/users.local.json); a lost link cannot be recovered: revoke and create a new one.
Revoking ends that person's sessions at once.
"""
import argparse, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "editor"))
import auth, pseudonym  # noqa: E402

BASE = os.environ.get("OSOS_EDIT_URL", "https://ososcience.duckdns.org/edit")
OUT = Path(os.environ.get("OSOS_INVITES_FILE") or ROOT / "editor" / "invites.local.txt")   # a test sets OSOS_INVITES_FILE so the real file is never touched


def _shown(p):
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def write_link(stream, name, token):
    stream.write(f"{name}\n{BASE}/i/{token}\n\n")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--name", required=True); c.add_argument("--role", required=True, choices=auth.ROLES)
    c.add_argument("--start", help="document the link opens, e.g. 'WLF paper/wlf-paper-5-propaganda-analysis.md'")
    c.add_argument("--roots", help="comma-separated root labels a reviewer may open, e.g. 'WLF paper'")
    g = sub.add_parser("guest"); g.add_argument("--role", default="reviewer", choices=auth.ROLES); g.add_argument("--roots", default="WLF paper"); g.add_argument("--start")
    b = sub.add_parser("bundle"); b.add_argument("--roots", default="WLF paper"); b.add_argument("--start")
    b.add_argument("--question", default="Which claim in the paper do you trust least, and why?"); b.add_argument("--note", default="")
    v = sub.add_parser("reveal"); v.add_argument("project"); v.add_argument("--force", action="store_true", help="publish even though the word-list scan found hits")
    sub.add_parser("renew").add_argument("id")
    sub.add_parser("list")
    r = sub.add_parser("revoke"); r.add_argument("id")
    a = ap.parse_args()
    if a.cmd == "renew":
        try:
            token = auth.renew(a.id)
        except ValueError as e:
            sys.exit(str(e))
        fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            write_link(f, f"{a.id}  renewed", token)
        print(f"renewed {a.id}")
    elif a.cmd == "create":
        roots = [x.strip() for x in a.roots.split(",")] if a.roots else None
        if a.role == "reviewer" and not roots:
            sys.exit("a reviewer needs --roots")
        uid, token = auth.create(a.name, a.role, roots, a.start)
        fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(f"{uid}  {a.role:8}  {a.name}\n{BASE}/i/{token}\n\n")
        os.chmod(OUT, 0o600)
        print(f"created {uid} ({a.role}, {a.name}); link written to {_shown(OUT)}")
    elif a.cmd == "guest":
        roots = [x.strip() for x in a.roots.split(",")]
        uid, token = auth.create_guest(a.role, roots, a.start)
        pseud = pseudonym.get(roots[0], uid)
        fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(f"{uid}  {a.role:8}  guest {pseud}\n{BASE}/i/{token}\n\n")
        os.chmod(OUT, 0o600)
        print(f"created guest {uid} ({a.role}, pseudonym {pseud}); link written to {_shown(OUT)}")
    elif a.cmd == "bundle":
        import hashlib, secrets as _s, fcntl
        sys.path.insert(0, str(ROOT / "tools"))
        import chipin
        roots = [x.strip() for x in a.roots.split(",")]
        if len(a.question) > 200:
            sys.exit("keep the question under 200 characters")
        author = chipin.author_name()
        if not author:
            sys.exit("no author profile yet: run tools/chipin.py profile-init")
        tok = _s.token_urlsafe(16)
        uid, _ = auth.create_guest("reviewer", roots, a.start, token=tok, bundle=True, question=a.question)
        pseud = pseudonym.get(roots[0], uid)
        p = os.environ.get("OSOS_CHIPIN_INVITES") or chipin.DEFAULT
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".lock", "a") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            rows = chipin.load(p)
            from datetime import datetime
            rows.append({"id": "i-" + _s.token_hex(4), "hash": hashlib.sha256(tok.encode()).hexdigest(), "pseudonym": pseud, "field": "",
                         "profile": chipin.profile_slug(author), "persona": "academic", "question": {"text": a.question}, "note": a.note,
                         "created": datetime.now().strftime("%Y-%m-%d %H:%M"), "first_opened": None, "last_seen": None, "revoked": False})
            chipin.save(p, rows)
        fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(f"{uid}  reviewer  bundle {pseud}\n{BASE}/i/{tok}\n\n")
        os.chmod(OUT, 0o600)
        print(f"created bundle {uid} (reviewer, pseudonym {pseud}); ONE link written to {_shown(OUT)}; ideas invite in {p}")
    elif a.cmd == "reveal":
        import blind
        sys.path.insert(0, str(ROOT / "tools"))
        import privacy_scan   # R9: comments are scanned against the private word list before names and comments are published
        hits = [(l, privacy_scan.scan(t)) for l, t in privacy_scan.comment_texts(root=a.project)]
        hits = [h for h in hits if h[1]]
        if hits and not a.force:
            sys.exit(f"STOPPED: {len(hits)} comment part(s) contain entries of the private word list (words are not printed):\n" + "\n".join(f"  {l}" for l, _ in hits[:20]) + "\nEdit or remove them, or run again with --force.")
        r = blind.reveal(a.project)
        print(f"revealed {a.project}: {len(r['map'])} names; logged")
    elif a.cmd == "list":
        users = auth.load()["users"]
        for u in auth.listing():
            names = [(p, auth.pseudonym_peek(users[u["id"]], p)) for p in pseudonym._load()]
            as_ = ", ".join(f"{p}: {n}" for p, n in names if n) or "-"
            print(f"{u['id']}  {u['role']:8}  {'REVOKED' if u['revoked'] else 'active':7}  {u['name']}  as {as_}  roots={','.join(u['roots'])}  last_seen={u['last_seen'] or '-'}")
    else:
        u = auth.load()["users"].get(a.id)
        ok = auth.revoke(a.id)
        if ok and u and u.get("bundle"):   # the same token also opens the ideas workspace: end that too
            sys.path.insert(0, str(ROOT / "tools"))
            import chipin
            p = os.environ.get("OSOS_CHIPIN_INVITES") or chipin.DEFAULT
            rows = chipin.load(p)
            for x in rows:
                if x["hash"] == u["token_hash"]:
                    x["revoked"] = True
            chipin.save(p, rows)
        print("revoked" if ok else "no such user")


if __name__ == "__main__":
    main()
