#!/usr/bin/env python3
"""Check that the explainer tab labels and the Learn level labels match site/levels.yml.
Exit 1 on any mismatch. Uses PyYAML if available, else a small parser for the levels.yml layout."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path):
    text = open(path, encoding="utf-8").read()
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:
        pass
    levels, cur, in_variant = [], None, False
    for line in text.splitlines():
        m = re.match(r"\s*- id: (\S+)", line)
        if m and not in_variant:
            cur = {"id": m.group(1)}; levels.append(cur); in_variant = False; continue
        if re.match(r"\s{4}variant:", line):
            cur["variant"] = {}; in_variant = True; continue
        m = re.match(r"\s+(id|label|label_fa|anchor|rules): \"?(.*?)\"?$", line)
        if m and cur is not None:
            (cur["variant"] if in_variant else cur)[m.group(1)] = m.group(2)
    return {"levels": levels}


def main():
    cfg = load(os.path.join(ROOT, "site", "levels.yml"))["levels"]
    en, fa = {}, {}
    for l in cfg:
        if l["id"] != "research":
            en[l["id"]], fa[l["id"]] = l["label"], l["label_fa"]
        if l.get("variant"):
            v = l["variant"]; en[v["id"]], fa[v["id"]] = v["label"], v["label_fa"]
    problems = []
    md = open(os.path.join(ROOT, "site/projects/osos/osos-explainer.md"), encoding="utf-8").read()
    tabs = re.findall(r"^:{3,}\{tab-item\} (.+)$", md, flags=re.M)
    want = [en["easy"], en["children"], en["standard"], en["informed"], en["expert"]]
    if tabs != want:
        problems.append("explainer tabs %r != levels.yml %r" % (tabs, want))
    for lang, labels in (("en", en), ("fa", fa)):
        ui = json.load(open(os.path.join(ROOT, "learn/content/osos.%s.json" % lang), encoding="utf-8"))["ui"]["levels"]
        exp = {"simple": labels["easy"], "kids": labels["children"], "teen": labels["standard"],
               "adult": labels["informed"], "expert": labels["expert"]}
        for k, v in exp.items():
            if ui.get(k) != v:
                problems.append("learn %s level %s: %r != %r" % (lang, k, ui.get(k), v))
    if problems:
        print("LEVEL LABEL MISMATCH:\n" + "\n".join(problems)); sys.exit(1)
    print("levels OK: explainer tabs and Learn labels (en, fa) match site/levels.yml")


main()
