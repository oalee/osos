"""Thread files of the editor (ticket G6), read as records of kind `comment`. AI draft, not reviewed by a person.

The editor keeps one YAML file per thread in the shape of schema/record.schema.json. `records.py check --review DIR` calls add(store, DIR) so
the same schema and rules read them. Only the shape is checked here; nothing of a thread's text is printed by the check.
"""
import os


def files(review_dir):
    tops = [os.path.join(review_dir, "threads")] + [os.path.join(review_dir, d, "threads") for d in sorted(os.listdir(review_dir)) if d.endswith(".review")]
    for top in tops:
        for dp, dn, fn in os.walk(top):
            dn[:] = [d for d in dn if d != ".git"]
            for f in sorted(fn):
                if f.endswith(".yml"):
                    yield os.path.join(dp, f)


def add(store, review_dir):
    import yaml
    n = 0
    for f in files(review_dir):
        try:
            rec = yaml.safe_load(open(f, encoding="utf-8").read())
        except Exception as e:
            store.problem("thread-file", f, 1, "?", "does not load: %s" % e); continue
        if not isinstance(rec, dict) or rec.get("kind") != "comment":
            store.problem("thread-file", f, 1, str((rec or {}).get("id") if isinstance(rec, dict) else "?"), "is not a record of kind comment"); continue
        if rec["id"] in store.records:
            store.problem("duplicate-id", f, 1, rec["id"], "id is already used"); continue
        store.records[rec["id"]] = rec
        store.where[rec["id"]] = (f, 1)
        n += 1
    return n
