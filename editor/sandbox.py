#!/usr/bin/env python3
"""The practice sandbox of the OSOS editor: "Try it as a guest" (stdlib only; used by server.py).

A visitor of the entry page presses one button and gets a guest account (random pseudonym, shown as "Guest Quiet Heron"),
signed in at once, who can open ONE root only: the sandbox root ("sandbox" in editor/config.json). Its folder lies outside
every paper and site repository and has its own local Git repository without a remote; the editor never pushes, and nothing in
it is ever published. Guests expire after `hours` (default 24); the sandbox is reset to its sample text by

    python3 editor/sandbox.py reset      expire old guests, delete all guest files, comments and history, restore the sample
    python3 editor/sandbox.py cleanup    only remove expired guests (their pseudonyms too)
    python3 editor/sandbox.py status     live guests, cap

Run `reset` once a day (deploy/osos-sandbox-reset.timer, for the author to install). Cleanup of expired guests also
happens whenever a new guest is made. The cap on live guests and the per-minute limit on new guests are kept in memory;
no address is stored or logged. Changing config: {"sandbox": {"root": "Sandbox", "max_guests": 50, "hours": 24, "per_minute": 6}}.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auth, pseudonym  # noqa: E402

HERE = Path(__file__).resolve().parent
START = "try-me.md"
SEED = """# Try the OSOS editor

This is a practice document. Everything you write here is deleted within a day and is never published. Other visitors may be typing in it too. The editor opens in Rich text view; click "Source" at the top to see the Markdown.

## What to try

1. **Write.** Click in this paragraph and type a sentence of your own. It is saved by itself.
2. **Comment.** Select a few words of the next paragraph, click Comment, type a note and press Enter. Then reply to your own note.
3. **Suggest.** Switch from Editing to Suggesting (Rich text view, top right of the writing area) and change a word in the next paragraph. Your change is recorded, not applied.
4. **Accept.** Open the list of comments and suggestions and accept or decline your suggestion. Accepting changes the text.
5. **Raise.** Select a few words, click Raise and choose "Ask a question", "Report an error", "Needs evidence" or "Propose an idea". Nothing you raise here goes to anyone.
6. **History.** Click History to see every save, who made it, and what changed. You can put an older version back.

## A paragraph to practise on

Open science means that the data, the code and the text of a study are open to everybody, so that anyone can check the work and build on it. Try changing the word "check" here.

## Your own notes

Write anything below this line.
"""


def cfg_of(cfg):
    s = cfg.get("sandbox")
    if not s:
        return None
    s = dict(s)
    return {"root": s.get("root", "Sandbox"), "max_guests": int(s.get("max_guests", 50)), "hours": float(s.get("hours", 24)), "per_minute": int(s.get("per_minute", 6))}


def _git(d, *a):
    return subprocess.run(["git", "-C", str(d), "-c", "commit.gpgsign=false", "-c", "user.name=Sandbox", "-c", "user.email=sandbox@editor.osos.local", *a],
                          capture_output=True, text=True)


def seed(path):
    """Make the folder with the sample document and its own Git repository (no remote)."""
    path = Path(path); path.mkdir(parents=True, exist_ok=True)
    (path / START).write_text(SEED)
    if not (path / ".git").exists():
        subprocess.run(["git", "init", "-q", str(path)], capture_output=True)
    _git(path, "add", "-A"); _git(path, "commit", "-qm", "Sample document")


def live_guests():
    return [u for u in auth.load()["users"].values() if u.get("sandbox") and not u["revoked"] and not auth.expired(u)]


def cleanup(rd=None):
    """Remove expired (or revoked) sandbox guests, their sessions and their pseudonyms. Returns how many."""
    with auth.locked():
        d = auth.load()
        gone = [k for k, u in d["users"].items() if u.get("sandbox") and (u["revoked"] or auth.expired(u))]
        for k in gone:
            del d["users"][k]
        d["sessions"] = {k: v for k, v in d["sessions"].items() if v["uid"] in d["users"]}
        if gone:
            auth.save(d)
    if rd:
        try:
            import proposals
            proposals.discard_uids(rd, set(gone))   # their copies go with them
            proposals.sweep(rd, set(auth.load()["users"]))   # and any copy an earlier cleanup could not remove: tried again every time
        except Exception as e:
            sys.stderr.write(f"sandbox cleanup of copies failed, will be tried again: {e}\n")
    if gone:
        with pseudonym._locked():
            p = pseudonym._load()
            for label in p:
                for k in gone:
                    p[label].pop(k, None)
            pseudonym._save(p)
    return len(gone)


def create(sc, rd=None):
    """A new sandbox guest. Returns (user id, token, shown name) or raises ValueError('full')."""
    cleanup(rd)
    if len(live_guests()) >= sc["max_guests"]:
        raise ValueError("full")
    uid, token = auth.create_guest("author", roots=[sc["root"]], start=f"{sc['root']}/{START}", expires=time.time() + sc["hours"] * 3600, sandbox=True)
    name = "Guest " + pseudonym.get(sc["root"], uid)
    with auth.locked():
        d = auth.load(); d["users"][uid]["name"] = name; auth.save(d)
    return uid, token, name


def reset(root_path, review_dir, label):
    """Delete everything guests made: expire all guests, wipe the folder, comments and history, restore the sample."""
    for u in live_guests():
        auth.revoke(u["id"])
    n = cleanup(review_dir)
    import proposals
    errors = []
    try:
        proposals.wipe(review_dir)   # every copy of the practice room goes with the room, and the practice threads (their own store, no Git history)
    except Exception as e:
        errors.append(str(e))
    root_path = Path(root_path)
    if root_path.exists():
        shutil.rmtree(root_path)
    seed(root_path)
    for d in (Path(review_dir) / "threads" / label, proposals.practice_threads(review_dir)):   # (the first is where older versions kept them)
        shutil.rmtree(d, ignore_errors=True)
        if d.exists():
            errors.append(f"could not remove {d.name}")
    if errors:
        raise RuntimeError("sandbox reset incomplete: " + "; ".join(errors))
    return n


def main():
    cfgfile = Path(os.environ.get("OSOS_EDITOR_CONFIG", HERE / "config.json"))
    cfg = json.loads(cfgfile.read_text())
    sc = cfg_of(cfg)
    if not sc or len(sys.argv) < 2:
        sys.exit(__doc__)
    path = next(r["path"] for r in cfg["roots"] if r["label"] == sc["root"])
    review = cfg.get("review_dir") or str(HERE.parent.parent / "osos-review")
    cmd = sys.argv[1]
    if cmd == "reset":
        try:
            print(f"sandbox reset; {reset(path, review, sc['root'])} guests removed; restart is not needed")
        except RuntimeError as e:
            sys.exit(str(e))
    elif cmd == "cleanup":
        print(f"{cleanup(review)} expired guests removed")
    elif cmd == "status":
        print(f"{len(live_guests())} live guests of {sc['max_guests']}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
