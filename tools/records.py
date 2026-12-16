#!/usr/bin/env python3
"""Records of OSOS: one loader over today's files, one check. AI draft, not reviewed by a person.

  python3 tools/records.py check [--all] [--json]   load every data file into records of schema/record.schema.json, validate them against
                                                    schema/record.schema.json and schema/rules.yml, print a summary: counts per kind and
                                                    every disagreement with file and line. --all lists every one (default: the first 6 of a type).
                                                    Exit 0 always unless --strict is given (then 1 when a disagreement is found): it runs
                                                    beside the old checks and does not stop a build.
  python3 tools/records.py dump [ID]                print the loaded record (or all ids)

It reads files and prints; it writes nothing. Docs/DESIGN-2026-12-16-DATA-AND-API.md tickets A1 and A2.
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osos_records import loader, rules  # noqa: E402


def summary(store, out, notes, show_all=False, limit=6):
    lines = []
    kinds = collections.Counter(r["kind"] for r in store.records.values())
    types = collections.Counter(l["type"] for l in store.links)
    lines.append("records: %d, links: %d" % (len(store.records), len(store.links)))
    lines.append("records by kind: " + ", ".join("%s %d" % kv for kv in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))))
    lines.append("links by type: " + ", ".join("%s %d" % kv for kv in sorted(types.items(), key=lambda kv: (-kv[1], kv[0]))))
    groups = collections.defaultdict(list)
    for d in out:
        groups[(d.type, d.sub)].append(d)
    lines.append("")
    lines.append("disagreements: %d in %d groups" % (len(out), len(groups)))
    bytype = collections.Counter()
    for (t, _), ds in groups.items():
        bytype[t] += len(ds)
    lines.append("by type: " + ", ".join("%s %d" % kv for kv in sorted(bytype.items(), key=lambda kv: -kv[1])))
    for (t, sub), ds in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lines.append("")
        lines.append("%s%s: %d" % (t, " (%s)" % sub if sub else "", len(ds)))
        for d in ds if show_all else ds[:limit]:
            lines.append("  %s:%s  %s  %s" % (d.file, d.line, d.id, d.msg))
        if not show_all and len(ds) > limit:
            lines.append("  ... %d more (--all)" % (len(ds) - limit))
    if notes:
        lines.append("")
        lines.append("notes (not disagreements):")
        for k, (n, ids) in sorted(notes.items()):
            lines.append("  %s: %d" % (k, n))
    return "\n".join(lines)


def main(argv):
    cmd = argv[0] if argv else "check"
    store = loader.load_all()
    if cmd == "dump":
        if len(argv) > 1:
            r = store.records.get(argv[1])
            if not r:
                sys.exit("no record " + argv[1])
            print(json.dumps(rules.with_links(store, r), indent=2, ensure_ascii=False))
        else:
            print("\n".join(sorted(store.records)))
        return 0
    if cmd != "check":
        sys.exit(__doc__)
    out, notes = rules.validate(store)
    if "--json" in argv:
        print(json.dumps([{"type": d.type, "sub": d.sub, "file": d.file, "line": d.line, "id": d.id, "msg": d.msg} for d in out], ensure_ascii=False, indent=1))
    else:
        print(summary(store, out, notes, "--all" in argv))
    return 1 if (out and "--strict" in argv) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
