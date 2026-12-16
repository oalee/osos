#!/usr/bin/env python3
"""Records of OSOS: one loader over today's files, one check. AI draft, not reviewed by a person.

  python3 tools/records.py check [--all] [--json]   load every data file into records of schema/record.schema.json, validate them against
                                                    schema/record.schema.json and schema/rules.yml, print a summary: counts per kind and
                                                    every disagreement with file and line. --all lists every one (default: the first 6 of a type).
                                                    Exit 0 always unless --strict is given (then 1 when a disagreement is found): it runs
                                                    beside the old checks and does not stop a build.
  python3 tools/records.py check --review DIR       also read the editor's thread files (one YAML record per thread) in the review folder DIR
  python3 tools/records.py dump [ID]                print the loaded record (or all ids)

Changing records (ticket C1; tools/osos_records/core.py). Each is a DRY RUN that prints the diff, unless --write is given; --write writes
the files and makes one commit of those files only, with trailers Record:, Change:, Made-by:. Nothing is written if the edit would add a
disagreement with schema/record.schema.json or schema/rules.yml.
  new <kind> --title T [--scope osos] [--audience general|feature|technical] [--text T] [--sentence S] [--field Label=text]
      [--link type=to ...] [--area A] [--infrastructure I ...] [--tag T ...]      kind: question problem idea decision
  set <id> field=value [...]       title, audience, plain_title, sentence, area, infrastructures, tags, outside_platform, came_from
  link <from> <type> <to>
  status <id> <status> --note "reason"
  common: --write  --no-commit  --made-by ai[:model]  --root DIR  (a person is named only by OSOS_MADE_BY=person in the person's shell;
  an AI cannot set accepted or planned)

Check and dump read files and print; they write nothing. Docs/DESIGN-2026-12-16-DATA-AND-API.md tickets A1 and A2.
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


def change(argv):
    import argparse
    from osos_records import core
    ap = argparse.ArgumentParser(prog="records.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--write", action="store_true", help="write and commit (default: dry run, print the diff)")
    common.add_argument("--dry-run", action="store_true")
    common.add_argument("--no-commit", action="store_true")
    common.add_argument("--made-by")
    common.add_argument("--root", default=loader.ROOT)
    common.add_argument("--note")
    n = sub.add_parser("new", parents=[common])
    n.add_argument("kind"); n.add_argument("--title", required=True); n.add_argument("--scope", default="osos")
    n.add_argument("--audience", default="general"); n.add_argument("--text"); n.add_argument("--sentence")
    n.add_argument("--field", action="append", default=[]); n.add_argument("--link", action="append", default=[])
    n.add_argument("--area"); n.add_argument("--infrastructure", action="append", default=[]); n.add_argument("--tag", action="append", default=[])
    n.add_argument("--plain-title")
    st = sub.add_parser("set", parents=[common]); st.add_argument("id"); st.add_argument("assign", nargs="+")
    lk = sub.add_parser("link", parents=[common]); lk.add_argument("frm"); lk.add_argument("type"); lk.add_argument("to")
    ss = sub.add_parser("status", parents=[common]); ss.add_argument("id"); ss.add_argument("status")
    a = ap.parse_args(argv)
    try:
        c = core.Core(a.root, core.made_by(a.made_by))
        if a.cmd == "new":
            links = []
            for l in a.link:
                t, _, to = l.partition("=")
                links.append((t, to))
            plan = c.new(a.kind, a.scope, a.title, a.audience, a.text, a.sentence, a.field, links, a.area, a.infrastructure, a.tag, a.plain_title, a.note)
        elif a.cmd == "set":
            plan = c.set(a.id, a.assign, a.note)
        elif a.cmd == "link":
            plan = c.link(a.frm, a.type, a.to, a.note)
        else:
            plan = c.status(a.id, a.status, a.note)
        print(plan.diff())
        print("\n--- commit message ---\n" + plan.message())
        if a.write and not a.dry_run:
            sha = core.apply(plan, commit=not a.no_commit)
            print("\nwritten: %s%s" % (", ".join(plan.files), ("; commit " + sha) if sha else " (not committed)"))
        else:
            print("\ndry run: nothing written (add --write)")
        return 0
    except core.RecordError as e:
        print("records.py: %s" % e, file=sys.stderr)
        return 2


def main(argv):
    cmd = argv[0] if argv else "check"
    if cmd in ("new", "set", "link", "status"):
        return change(argv)
    store = loader.load_all()
    if "--review" in argv:   # the editor's thread files (G6) are read as records of kind comment
        from osos_records import threads
        threads.add(store, argv[argv.index("--review") + 1])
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
