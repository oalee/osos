#!/usr/bin/env python3
"""Which Farsi video scripts are behind their English source?

Every Farsi script names the English script it translates and the English commit it was translated from, in its header:
    translates: <path of the English script>
    from_commit: <short sha>
This check compares the English script at from_commit with the English script now (committed state, HEAD) and lists, per Farsi
script, the scenes whose text changed (name, narration, on-screen text), scenes added or removed in English, and scene ids that
differ between the English and the Farsi script (the ids must stay the same). Exit code 1 when a Farsi script is behind or a header
is missing; --list only prints. Used by tools/video_pages.py for the note on the video page ("Translated from the English text of ...").
Usage: tools/check_translations_sync.py [--list]
"""
import glob, os, re, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FA_GLOBS = ["video/scripts-fa/*-fa.md", "site/projects/video-explanations/scripts/*-fa.md"]


def git(*a):
    r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def header(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def scenes_of(text):
    """{scene id: (name, narration, on-screen)} of a script text."""
    out = {}
    for blk in re.split(r"^## Scene ", text, flags=re.M)[1:]:
        h, _, rest = blk.partition("\n")
        n, _, name = h.partition(":")
        f = lambda k: " ".join(((re.search(r"^- \*\*%s:\*\*\s*(.+)$" % k, rest, re.M) or [None, ""])[1]).split())
        try:
            out[int(n)] = (name.strip(), f("Narration"), f("On-screen"))
        except ValueError:
            pass
    return out


def fa_scripts():
    return sorted(p for g in FA_GLOBS for p in glob.glob(os.path.join(ROOT, g)))


def commit_before_last_change(fa_rel, en_rel):
    """Short sha of the last commit of the English script made at or before the Farsi file's last commit."""
    ts = (git("log", "-1", "--format=%ct", "--", fa_rel) or "").strip()
    return (git("log", "-1", "--format=%h", "--until=" + ts, "--", en_rel) or "").strip() if ts else ""


def commit_date(sha):
    return (git("log", "-1", "--format=%ad", "--date=short", sha) or "").strip()


def state(fa_path):
    """Sync state of one Farsi script: dict with rel, translates, from_commit, date, missing (header problem), changed, added, removed, id_mismatch."""
    rel = os.path.relpath(fa_path, ROOT)
    fa_text = open(fa_path, encoding="utf-8").read()
    h = header(fa_text)
    s = {"rel": rel, "translates": h.get("translates"), "from_commit": str(h.get("from_commit") or ""), "date": "", "problem": "",
         "changed": [], "added": [], "removed": [], "id_mismatch": [], "behind": False}
    if not s["translates"] or not s["from_commit"]:
        s["problem"] = "header lacks translates / from_commit"
        return s
    old = git("show", "%s:%s" % (s["from_commit"], s["translates"]))
    new = git("show", "HEAD:" + s["translates"])
    if old is None or new is None:
        s["problem"] = "English script %s not found at %s or HEAD" % (s["translates"], s["from_commit"])
        return s
    s["date"] = commit_date(s["from_commit"])
    a, b = scenes_of(old), scenes_of(new)
    s["changed"] = sorted(n for n in a if n in b and a[n] != b[n])
    s["added"] = sorted(n for n in b if n not in a)
    s["removed"] = sorted(n for n in a if n not in b)
    fa_ids, en_ids = set(scenes_of(fa_text)), set(b)
    s["id_mismatch"] = sorted(fa_ids ^ en_ids)
    s["behind"] = bool(s["changed"] or s["added"] or s["removed"])
    return s


def main():
    bad = 0
    for p in fa_scripts():
        s = state(p)
        if s["problem"]:
            print("%s: PROBLEM: %s" % (s["rel"], s["problem"])); bad += 1; continue
        line = "%s: translated from %s (%s, English text of %s)" % (s["rel"], s["translates"], s["from_commit"], s["date"])
        if s["behind"]:
            bad += 1
            print(line + "\n   BEHIND: scenes changed in English: %s; added: %s; removed: %s" % (s["changed"] or "none", s["added"] or "none", s["removed"] or "none"))
        else:
            print(line + ": in sync")
        if s["id_mismatch"]:
            print("   scene ids differ between English and Farsi (they must stay the same): %s" % s["id_mismatch"])
    return 1 if bad and "--list" not in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
