#!/usr/bin/env python3
"""Check the dev workbench data files against dashboard/schemas/*.schema.json.

Usage: tools/check_workbench.py [--config dashboard/config.json] [--data-dir DIR] [--schemas DIR]
  default: file paths come from the config (relative to its repo_root); --data-dir instead looks for
  questions.yml options.yml activity.json architecture.yml results.yml plan.csv inside DIR.
Prints one line per problem as  file:line: path: message . Exit 0 when no errors (warnings are allowed), 1 otherwise.
Needs PyYAML. Uses a small built-in JSON Schema subset (type, enum, required, properties, items,
additionalProperties, pattern, minLength, minItems, maxItems); no network."""
import argparse, csv, json, re, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
FILES = {  # key: (config key, default name in --data-dir, kind)
    "questions": ("questions", "questions.yml", "yaml"),
    "options": ("options", "options.yml", "yaml"),
    "activity": ("activity", "activity.json", "json"),
    "architecture": ("architecture", "architecture.yml", "yaml"),
    "results": ("results", "results.yml", "yaml"),
    "plan": ("plan", "plan.csv", "csv"),
}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float), "integer": int}


class Loader(yaml.SafeLoader):
    pass


Loader.yaml_implicit_resolvers = {k: [(t, r) for t, r in v if t != "tag:yaml.org,2002:timestamp"]
                                  for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}


def validate(v, sch, path, out):
    t = sch.get("type")
    if t and not (isinstance(v, TYPES[t]) and not (t != "boolean" and isinstance(v, bool))):
        out.append((path, f"expected {t}, got {type(v).__name__}")); return
    if "enum" in sch and v not in sch["enum"]:
        out.append((path, f"{v!r} not one of {sch['enum']}"))
    if isinstance(v, str):
        if sch.get("minLength") and len(v) < sch["minLength"]: out.append((path, "must not be empty"))
        if "pattern" in sch and not re.search(sch["pattern"], v): out.append((path, f"{v!r} does not match {sch['pattern']}"))
    if isinstance(v, dict):
        for k in sch.get("required", []):
            if k not in v or v[k] is None: out.append((path, f"missing required '{k}'"))
        props = sch.get("properties", {})
        for k, x in v.items():
            if x is None and k not in sch.get("required", []): continue  # empty optional value = absent
            if k in props: validate(x, props[k], path + [k], out)
            elif isinstance(sch.get("additionalProperties"), dict): validate(x, sch["additionalProperties"], path + [k], out)
    if isinstance(v, list):
        if "minItems" in sch and len(v) < sch["minItems"]: out.append((path, f"needs at least {sch['minItems']} items"))
        if "maxItems" in sch and len(v) > sch["maxItems"]: out.append((path, f"needs at most {sch['maxItems']} items"))
        if "items" in sch:
            for i, x in enumerate(v): validate(x, sch["items"], path + [i], out)


def yaml_line(node, path):
    for p in path:
        try:
            if isinstance(node, yaml.MappingNode):
                node = next(v for k, v in node.value if k.value == p)
            elif isinstance(node, yaml.SequenceNode):
                node = node.value[p]
            else: break
        except (StopIteration, IndexError, TypeError): break
    return node.start_mark.line + 1


def json_line(text, path):
    """line of top-level list item path[0] (items start at 2-space or 1-space indent '{')"""
    if path and isinstance(path[0], int):
        n = -1
        for i, ln in enumerate(text.splitlines(), 1):
            if re.match(r"^ {1,2}[\{\[]", ln):
                n += 1
                if n == path[0]: return i
    return 1


def fmt(p): return "/".join(str(x) for x in p) or "(file)"


def cross(key, data, err, warn):
    """reference checks: (path, message) appended to err or warn"""
    def ids(items, label):
        seen = set()
        for i, x in enumerate(items):
            if isinstance(x, dict) and x.get("id") in seen: err.append(([i, "id"], f"duplicate {label} id {x['id']!r}"))
            if isinstance(x, dict): seen.add(x.get("id"))
        return seen
    if key == "questions" and isinstance(data, list):
        ids(data, "question")
        for i, q in enumerate(data):
            if not isinstance(q, dict): continue
            labels = {o.get("label") for o in q.get("options") or [] if isinstance(o, dict)}
            for src in ("answer", "decision"):
                c = q.get(src)
                if isinstance(c, dict) and isinstance(c.get("choice"), list):
                    for lab in c["choice"]:
                        if lab not in labels: warn.append(([i, src, "choice"], f"{lab!r} is not one of the listed option labels"))
            if q.get("status") == "answered" and not q.get("answer"): err.append(([i, "status"], "status answered but no answer"))
            if q.get("status") == "decided" and not q.get("decision"): err.append(([i, "status"], "status decided but no decision"))
    if key == "options" and isinstance(data, list):
        ids(data, "item")
        for i, it in enumerate(data):
            if not isinstance(it, dict): continue
            oids = ids([o for o in it.get("options") or []], "option")
            cur = (it.get("current") or {}).get("option") if isinstance(it.get("current"), dict) else None
            if cur and cur not in oids: err.append(([i, "current", "option"], f"current option {cur!r} not in this item's options"))
            for j, f in enumerate(it.get("feedback") or []):
                if isinstance(f, dict) and f.get("option") and f["option"] not in oids:
                    warn.append(([i, "feedback", j, "option"], f"feedback option {f['option']!r} not in this item's options"))
    if key == "architecture" and isinstance(data, dict):
        layers = {l.get("id") for l in data.get("layers") or [] if isinstance(l, dict)}
        nodes = data.get("nodes") or []
        nids = ids(nodes, "node")
        for i, n in enumerate(nodes):
            if not isinstance(n, dict): continue
            if n.get("layer") not in layers: err.append((["nodes", i, "layer"], f"unknown layer {n.get('layer')!r}"))
            for j, u in enumerate(n.get("uses") or []):
                if u not in nids: err.append((["nodes", i, "uses", j], f"unknown node {u!r}"))
        for j, f in enumerate(data.get("flows") or []):
            if isinstance(f, list):
                for k in (0, 1):
                    if len(f) > k and f[k] not in nids: err.append((["flows", j, k], f"unknown node {f[k]!r}"))


def check_file(key, path, schema):
    """returns (errors, warnings) as lists of 'file:line: path: message'"""
    errs, warns = [], []
    name = str(path)
    if not path.exists():
        return [f"{name}:1: (file): file not found"], []
    text = path.read_text(encoding="utf-8")
    kind = FILES[key][2]
    node = None
    try:
        if kind == "yaml":
            node = yaml.compose(text, Loader=Loader)
            data = yaml.load(text, Loader=Loader) if node is not None else None
            if data is None: data = {} if key in ("architecture", "results") else []
        elif kind == "json":
            data = json.loads(text) if text.strip() else []
        else:
            rows = list(csv.reader(text.splitlines()))
            if not rows: return [f"{name}:1: (file): empty file"], []
            head = rows[0]
            if head[:4] != ["id", "phase", "step", "status"]: errs.append(f"{name}:1: header: expected id,phase,step,status[,note], got {','.join(head)}")
            data = []
            for n, r in enumerate(rows[1:], 2):
                if len(r) != len(head): errs.append(f"{name}:{n}: row: {len(r)} fields, header has {len(head)}"); continue
                data.append(dict(zip(head, r)))
    except (yaml.YAMLError, ValueError) as e:
        line = getattr(getattr(e, "problem_mark", None), "line", None)
        line = line + 1 if line is not None else getattr(e, "lineno", 1)
        return [f"{name}:{line}: (file): cannot parse: {str(e).splitlines()[0]}"], []
    out, cw = [], []
    if kind == "csv":
        for i, row in enumerate(data):
            o = []
            validate(row, schema, [], o)
            out += [([i] + p, m) for p, m in o]
        seen = set()
        for i, row in enumerate(data):
            if row["id"] in seen: out.append(([i, "id"], f"duplicate ticket id {row['id']!r}"))
            seen.add(row["id"])
    else:
        validate(data, schema, [], out)
        if not out: cross(key, data, out, cw)
        else:
            cross(key, data, [], [])  # still try; ignore failures from malformed shapes
    def line(p):
        if kind == "yaml": return yaml_line(node, p) if node is not None else 1
        if kind == "csv": return p[0] + 2 if p else 1
        return json_line(text, p)
    for p, m in out: errs.append(f"{name}:{line(p)}: {fmt(p)}: {m}")
    for p, m in cw: warns.append(f"warning {name}:{line(p)}: {fmt(p)}: {m}")
    return errs, warns


def resolve(args):
    paths = {}
    if args.data_dir:
        d = Path(args.data_dir)
        for k, (_, fn, _) in FILES.items(): paths[k] = d / fn
    else:
        cfgp = Path(args.config)
        cfg = json.loads(cfgp.read_text())
        root = (cfgp.resolve().parent / cfg.get("repo_root", ".")).resolve()
        for k, (ck, fn, _) in FILES.items():
            if cfg.get(ck): paths[k] = root / cfg[ck]
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(ROOT / "dashboard/config.json"))
    ap.add_argument("--data-dir")
    ap.add_argument("--schemas", default=str(ROOT / "dashboard/schemas"))
    a = ap.parse_args(argv)
    errs, warns, n = [], [], 0
    for key, path in resolve(a).items():
        schema = json.loads((Path(a.schemas) / f"{key}.schema.json").read_text())
        e, w = check_file(key, path, schema)
        errs += e; warns += w; n += 1
    for line in warns + errs: print(line)
    print(f"checked {n} files: {len(errs)} error(s), {len(warns)} warning(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
