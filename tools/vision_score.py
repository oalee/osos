#!/usr/bin/env python3
"""How close is OSOS to its vision? A computed score, defined in docs/CRITIQUE-2026-12-11-B.md section 4.

  tools/vision_score.py                 print the score (reads only files of this repository)
  tools/vision_score.py build DIST      also check `where` paths against the built site and write DIST/api/vision.json
  tools/vision_score.py --json FILE     also write the result to FILE

Data: site/map/vision.yml (needs, foundations, weights: the definition), site/map/usage.yml (real use by real people),
site/map/infrastructures.yml (titles), site/map/features.yml (statuses, when it exists), site/projects/*/deliverables.yml
(approvals), site/people/, deploy/backup/status.yml (written by deploy/backup.sh), data/profile.yml (the author's pseudonym).

Score of an infrastructure = 100 * (weights.foundations * share of its foundations that hold + weights.needs * mean credit of its needs).
Credit of a need comes from its stage; only rows of usage.yml that pass every rule lift it above "built". Overall = mean of the
infrastructures. A school's score = mean credit of the needs tagged with it. Nothing here is typed in as a number.
No project, person or page is named in this file: all of it is data.
"""
import datetime, glob, hashlib, json, os, re, subprocess, sys
import yaml
try:
    import credit_labels
except ImportError:
    from tools import credit_labels

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["idea", "planned", "partial", "preview", "built"]
FEATURE_WORDS = {"built": "built", "done": "built", "live": "built", "partial": "partial", "preview": "preview",
                 "planned": "planned", "plan": "planned", "idea": "idea"}


def load(rel, default=None):
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p):
        return default
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or default


def tracked(rel):
    """True when the file exists and is committed or staged in Git (an untracked file is not evidence)."""
    if not rel or os.path.isabs(rel) or ".." in rel.split("/") or not os.path.isfile(os.path.join(ROOT, rel)):
        return False
    r = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", rel], capture_output=True)
    return r.returncode == 0


def as_date(v):
    try:
        return datetime.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def not_a_person(name, D):
    n = str(name or "").strip().lower()
    if not n:
        return "no person named"
    banned = {str(x).lower() for x in D.get("not_people") or []}
    pseud = (load("data/profile.yml", {}) or {}).get("pseudonym")
    if pseud:
        banned.add(str(pseud).lower())
    for f in glob.glob(os.path.join(ROOT, "site/people/*.yml")):
        profile = load(f, {}) or {}
        if credit_labels.is_test(profile) and n in (os.path.basename(f)[:-4].lower(), str(profile.get("display_name")).lower()):
            return "a test account does not count"
        if profile.get("author"):
            banned.add(os.path.basename(f)[:-4].lower())
    if n in banned:
        return "the author does not count"
    if any(n.startswith(str(p).lower()) for p in D.get("not_people_prefixes") or []):
        return "an agent, a test or a simulation does not count"
    return None


def read_usage(D, need_ids, today):
    """-> ({need id: set of people}, [refused rows with reason])"""
    used, refused, seen = {}, [], set()
    for i, r in enumerate((load("site/map/usage.yml", {}) or {}).get("rows") or []):
        why = None
        if not isinstance(r, dict):
            why = "not a row"
        elif r.get("simulated"):
            why = "simulated"
        elif r.get("need") not in need_ids:
            why = "unknown need"
        elif not_a_person(r.get("person"), D):
            why = not_a_person(r.get("person"), D)
        elif not as_date(r.get("date")) or as_date(r.get("date")) > today:
            why = "date missing or in the future"
        elif not tracked(str(r.get("evidence") or "")):
            why = "evidence is not a committed file of this repository"
        elif (r["need"], str(r["person"]).lower()) in seen:
            why = "same person, same need: counted once"
        if why:
            refused.append({"row": i + 1, "need": (r or {}).get("need") if isinstance(r, dict) else None, "why": why})
            continue
        seen.add((r["need"], str(r["person"]).lower()))
        used.setdefault(r["need"], set()).add(str(r["person"]).lower())
    return used, refused


def feature_stages():
    """id -> stage from site/map/features.yml, whatever list it uses; {} when the file is not there yet"""
    d = load("site/map/features.yml")
    if not d:
        return {}
    rows = d if isinstance(d, list) else d.get("features") if isinstance(d.get("features"), list) else []
    out = {}
    for r in rows:
        st = FEATURE_WORDS.get(str(r.get("status") or "").strip().lower())
        for k in (r.get("id"), r.get("was")):                    # F-008 and its old name F8 both work
            if k and st:
                out[str(k)] = st
    return out


def flow_steps():
    """how the steps of the user flows in site/map/stories.yml stand today (yes | part | no | untested), when the file exists"""
    c = {}
    for fl in (load("site/map/stories.yml", {}) or {}).get("flows") or []:
        for st in fl.get("steps") or []:
            w = {True: "yes", False: "no"}.get(st.get("works"), str(st.get("works")))
            c[w] = c.get(w, 0) + 1
    return c


def backup_status():
    return load("deploy/backup/status.yml", {}) or {}


def check_foundation(f, infra, D, used_by_infra, today):
    """-> (holds, why)"""
    parts = str(f.get("check") or "").split()
    kind, args = (parts[0], parts[1:]) if parts else ("", [])
    B = backup_status()
    if kind == "real_people":
        n = len(used_by_infra.get(infra, set()))
        return n >= int(args[0]), f"{n} real people so far"
    if kind == "backup_offmachine":
        d = as_date(B.get("last_run"))
        if not d:
            return False, "no backup has run"
        if (today - d).days > 3:
            return False, f"last backup {d}, older than 3 days"
        return bool(B.get("offmachine")), "leaves the machine" if B.get("offmachine") else f"last backup {d}, on the same machine only"
    if kind == "restore_tested":
        t = B.get("restore_test") or {}
        d = as_date(t.get("at"))
        if not (t.get("ok") and d):
            return False, "no restore test recorded"
        return (today - d).days <= 35, f"restore test passed on {d}"
    if kind == "forge_supported":
        v = str(B.get("forge_version") or "")
        m = re.match(r"(\d+)\.", v)
        ok = bool(m) and int(m.group(1)) in ((D.get("forge") or {}).get("supported_majors") or [])
        return ok, (f"runs {v}; supported: " + ", ".join(str(x) for x in (D.get("forge") or {}).get("supported_majors") or [])) if v else "version not recorded"
    if kind == "signed":
        p = os.path.join(ROOT, args[0])
        if not os.path.isfile(p):
            return False, f"{args[0]} does not exist"
        m = re.search(r"^Signed off by a person:\s*(\S[^,\n]*),\s*(\d{4}-\d\d-\d\d)\s*$", open(p, encoding="utf-8").read(), re.M)
        if not m or not_a_person(m.group(1), {**D, "not_people": [], "not_people_prefixes": D.get("not_people_prefixes")}) == "an agent, a test or a simulation does not count":
            return False, f"{args[0]} exists and is not signed off by a person"
        return True, f"signed off on {m.group(2)}"
    if kind == "yaml_true":
        v = (load(args[0], {}) or {}).get(args[1])
        return v is True, f"{args[0]}: {args[1]} is {str(v).lower()}"
    if kind == "people":
        n = sum(not credit_labels.is_test(load(path, {}) or {})
                for path in glob.glob(os.path.join(ROOT, "site/people/*.yml")))
        return n >= int(args[0]), f"{n} public profile(s)"
    if kind == "approved":
        n = 0
        for p in glob.glob(os.path.join(ROOT, "site/projects/*/deliverables.yml")):
            for it in yaml.safe_load(open(p, encoding="utf-8")) or []:
                a = it.get("approved") or {} if isinstance(it, dict) else {}
                by = a.get("by")
                if it.get("status") == "approved" and by and by not in (it.get("delivered_by") or []) and not not_a_person(by, D):
                    n += 1
        return n >= int(args[0]), f"{n} deliverable(s) approved by a person who did not deliver them"
    if kind == "provenance_all":
        dirs = [d for d in glob.glob(os.path.join(ROOT, "site/projects/*/")) if glob.glob(d + "*.md")]
        have = [d for d in dirs if os.path.isfile(d + "provenance.yml")]
        return bool(dirs) and len(have) == len(dirs), f"{len(have)} of {len(dirs)} project folders have provenance.yml"
    if kind == "reviewed":
        n = 0
        for r in (load("site/map/reviews.yml", {}) or {}).get("rows") or []:
            by = str(r.get("by") or "").strip().lower()
            agent = any(by.startswith(str(p).lower()) for p in D.get("not_people_prefixes") or [])
            if by and not agent and as_date(r.get("date")) and tracked(str(r.get("page") or "")):
                n += 1
        return n >= int(args[0]), f"{n} page(s) recorded as checked by a person"
    if kind == "file":
        ok = os.path.isfile(os.path.join(ROOT, args[0]))
        return ok, args[0] + (" exists" if ok else " does not exist")
    return False, f"unknown check: {f.get('check')}"


def score(dist=None, today=None):
    today = today or datetime.date.today()
    D = load("site/map/vision.yml")
    C, W = D["credit"], D["weights"]
    needs = D["needs"]
    infra_rows = (load("site/map/infrastructures.yml", {}) or {}).get("infrastructures") or []
    titles = {i["id"]: i.get("title", i["id"]) for i in infra_rows}
    infra_ids = [i["id"] for i in infra_rows] or sorted({n["infrastructure"] for n in needs})
    for n in needs:
        if n["infrastructure"] not in infra_ids:
            infra_ids.append(n["infrastructure"])
    used, refused = read_usage(D, {n["id"] for n in needs}, today)
    fstage = feature_stages()
    used_by_infra = {}
    out_needs = []
    for n in needs:
        stage, src = n["stage"], "vision.yml"
        found = [fstage[f] for f in n.get("feature") or [] if f in fstage]
        if found:                                                # two keys: the lower of vision.yml and features.yml counts
            best = max(found, key=ORDER.index)                   # (several features are alternatives: the best of them)
            if ORDER.index(best) < ORDER.index(stage):
                stage, src = best, "features.yml"
            else:
                src = "vision.yml and features.yml"
        note = None
        if dist and n.get("where") and stage in ("built", "preview") and not os.path.exists(os.path.join(dist, n["where"])):
            stage, note = "partial", f"{n['where']} is missing from the build"
        people = used.get(n["id"], set())
        credit = C[stage]
        if people:
            used_by_infra.setdefault(n["infrastructure"], set()).update(people)
            if stage in ("built", "preview"):
                credit = C["used_three"] if len(people) >= 3 else C["used_once"]
            elif stage == "partial":
                credit = C["used_unfinished"]
        out_needs.append({"id": n["id"], "text": n["text"], "infrastructure": n["infrastructure"], "schools": n.get("schools") or [],
                          "stage": stage, "stage_from": src, "people": len(people), "credit": credit, **({"note": note} if note else {})})
    infras, gaps = [], {}
    for iid in infra_ids:
        mine = [n for n in out_needs if n["infrastructure"] == iid]
        fs = []
        for f in D["foundations"]:
            if iid in (f.get("for") or []):
                ok, why = check_foundation(f, iid, D, used_by_infra, today)
                fs.append({"id": f["id"], "text": f["text"], "holds": ok, "why": why})
        fshare = sum(1 for f in fs if f["holds"]) / len(fs) if fs else 0.0
        nshare = sum(n["credit"] for n in mine) / len(mine) if mine else 0.0
        infras.append({"id": iid, "title": titles.get(iid, iid), "score": round(100 * (W["foundations"] * fshare + W["needs"] * nshare), 1),
                       "foundations_hold": f"{sum(1 for f in fs if f['holds'])} of {len(fs)}", "needs_credit": round(100 * nshare, 1),
                       "needs_used_by_a_person": sum(1 for n in mine if n["people"]), "needs_total": len(mine), "foundations": fs,
                       "needs": [n["id"] for n in mine]})
        for f in fs:                                             # what closing this gap adds to the overall score
            if not f["holds"]:
                g = gaps.setdefault(f["id"], {"id": f["id"], "text": f["text"], "why": f["why"], "infrastructures": [], "adds": 0.0})
                g["infrastructures"].append(iid)
                g["adds"] += 100 * W["foundations"] / len(fs) / len(infra_ids)
    schools = {}
    for n in out_needs:
        for s in n["schools"]:
            schools.setdefault(s, []).append(n)
    out_schools = [{"id": s, "score": round(100 * sum(n["credit"] for n in ns) / len(ns), 1), "needs": len(ns),
                    "needs_used_by_a_person": sum(1 for n in ns if n["people"])} for s, ns in sorted(schools.items())]
    overall = round(sum(i["score"] for i in infras) / len(infras), 1)
    ceiling = round(100 * (W["needs"] * C["built"] + W["foundations"]), 1)
    commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    definition = hashlib.sha256(open(os.path.join(ROOT, "site/map/vision.yml"), "rb").read()).hexdigest()[:12]
    stages = {s: sum(1 for n in out_needs if n["stage"] == s) for s in ORDER}
    return {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": commit, "definition": definition,
        "note": "Computed by tools/vision_score.py from site/map/vision.yml and site/map/usage.yml. A need counts fully only when three real "
                "people other than the author used it; built and unused counts 0.4. AI draft of the definition, not reviewed by a person.",
        "overall": overall, "real_people": len(set().union(*used.values())) if used else 0,
        "needs_total": len(out_needs), "needs_used_by_a_person": sum(1 for n in out_needs if n["people"]), "needs_by_stage": stages,
        "highest_score_without_any_user": ceiling, "build_checked": bool(dist),
        "flow_steps": flow_steps(),
        "infrastructures": infras, "schools": out_schools, "needs": out_needs,
        "gaps": [dict(g, adds=round(g["adds"], 1)) for g in sorted(gaps.values(), key=lambda g: -g["adds"])],
        "usage_rows_refused": refused,
        "limits": ["The list of needs is a judgement written by an AI; another list gives another number.",
                   "A stage (built, partial ...) is declared in a file, not measured; only `where` paths are checked against the build.",
                   "Use is taken from a ledger kept by hand. Git shows who added a row; the script cannot know that the person exists.",
                   "It counts that a person used a thing, not that it helped her. The phone test measures that.",
                   "All needs weigh the same, and all infrastructures weigh the same."],
    }


def main(argv):
    dist = argv[argv.index("build") + 1] if "build" in argv else None
    r = score(dist)
    print(f"Vision score: {r['overall']} of 100  (definition {r['definition']}, commit {r['commit']}; real people so far: {r['real_people']}; "
          f"highest possible with no user: {r['highest_score_without_any_user']})")
    for i in r["infrastructures"]:
        print(f"  {i['score']:5.1f}  {i['title']:<48} foundations {i['foundations_hold']}, needs {i['needs_credit']:.0f}%, used by a person {i['needs_used_by_a_person']} of {i['needs_total']}")
    print("  schools: " + ", ".join(f"{s['id']} {s['score']}" for s in r["schools"]))
    print("  gaps, by what closing each adds: " + "; ".join(f"{g['id']} +{g['adds']}" for g in r["gaps"]))
    for x in r["usage_rows_refused"]:
        print(f"  usage row {x['row']} refused: {x['why']}")
    targets = ([os.path.join(dist, "api", "vision.json")] if dist else []) + ([argv[argv.index("--json") + 1]] if "--json" in argv else [])
    for t in targets:
        os.makedirs(os.path.dirname(os.path.abspath(t)), exist_ok=True)
        with open(t, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        print("wrote", t)


if __name__ == "__main__":
    main(sys.argv[1:])
