"""Explicit grants in private editor configuration. Never infer one from a pen name."""
import features
import proposals


def active(store):
    return features.enabled(store.cfg, "journeys")


def grant(store, user):
    if not active(store) or not user or not user.get("account") or features.identity(user).ai:
        return None
    return store.cfg.get("journey_grants", {}).get(user["id"])


def scopes(store, row):
    part = row.get("target") or row.get("part", "")
    tags = set(store.cfg.get("journey_targets", {}).get(part, {}).get("scopes", []))
    if row.get("lang") in ("en", "fa"):
        tags.add("language:" + row["lang"])
    if "/papers/" in part:
        tags.add("paper:" + part.split("/papers/")[1].split("/")[0])
    return tags


def scope(store, user, row, lane):
    g = grant(store, user)
    if (not g or lane in ("Safety", "Private") or row.get("first") == user["id"]
            or proposals.forbidden(row.get("target"), row.get("part"), row.get("slug"))
            or row.get("original_kind", row["kind"]) not in g.get("kinds", ())):
        return None
    return next(iter(sorted(scopes(store, row) & set(g.get("scopes", ())))), None)


def own(user, row):
    return (user["id"] in (row.get("uid"), row.get("owner"))
            or bool(user.get("name") and user["name"] in (row.get("credit"), row.get("pseudonym"))))


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS recommendations(
        actor TEXT, member TEXT, name TEXT, action TEXT, reason TEXT, note TEXT,
        PRIMARY KEY(actor,member))""")
    db.execute("CREATE TABLE IF NOT EXISTS assignments(member TEXT PRIMARY KEY, assignee TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS extended(operation TEXT PRIMARY KEY)")


def training(db, user):
    return db.execute("SELECT count(*) FROM recommendations WHERE actor=?", (user["id"],)).fetchone()[0] < 20


def recommend_only(db, user, entry):
    return bool(entry.get("scope") and (training(db, user) or entry["claim"]))


def may_batch(entry):
    return (entry["source"] in ("note", "open") and entry["lane"] not in
            ("Private", "Safety", "Changes", "Reviews", "Code") and entry["kind"] not in
            ("proposal", "reproduction", "solution", "answer", "patch", "review", "change", "suggestion"))


def batch_actions(entry):
    if not may_batch(entry):
        return []
    row = entry["raw"]
    actions = ["return", "decline"]
    if (entry["kind"] in ("wording", "typo", "translation", "edit") and entry["lane"] == "Quick" and not entry["claim"]
            or entry["kind"] == "check" and row.get("verdict") == "yes" or row.get("metoo")):
        actions.append("accept")
    if row["kind"] == "metoo":
        actions.append("publish")
    if row["kind"] in ("problem", "idea"):
        actions.append("merge")
    if row["kind"] == "question":
        actions.append("answer")
    return [a for a in actions if a in entry["actions"]]


def decorate(store, user, entries, db, admin):
    assignments = dict(db.execute("SELECT member,assignee FROM assignments"))
    advice = dict()
    if admin or not grant(store, user):
        for record in db.execute("SELECT * FROM recommendations"):
            advice.setdefault(record["member"], []).append(
                {k: record[k] for k in ("name", "action", "reason", "note")})
    for key, entry in list(entries.items()):
        assigned = assignments.get(key)
        if assigned:
            if not admin and assigned not in (user.get("account"), entry.get("scope")):
                del entries[key]
                continue
            if admin:
                entry["detail"]["assigned"] = assigned
        if key in advice:
            entry["detail"]["recommended"] = advice[key]
        if entry.get("scope"):
            entry["recommend"] = recommend_only(db, user, entry)


def digest_rows(db, today):
    return [dict(row) for row in db.execute("""
        SELECT d.delegated AND NOT d.reopened AND julianday(?)-julianday(d.day) BETWEEN 0 AND 7 AS reopen, d.key AS ticket,d.day,d.action,d.scope,d.reopened,
            json_extract(original, '$.kind') AS kind,
            c.uid IS NOT NULL AND action IN ('accept','publish','merge','answer') AS claimed
        FROM decisions d LEFT JOIN claims c USING(key)
        WHERE d.delegated OR c.uid IS NOT NULL ORDER BY d.day DESC""", (today,))]


def command(db, user, data, today):
    from say import journeys
    if set(data) == {"ask", "text"}:
        journeys.ask(db, data["ask"], user["id"], data["text"])
    elif set(data) == {"reopen"}:
        if not db.execute("""UPDATE decisions SET reopened=1 WHERE key=? AND delegated=1
            AND reopened=0 AND julianday(?)-julianday(day) BETWEEN 0 AND 7""",
                          (data["reopen"], today)).rowcount:
            raise ValueError
    else:
        raise ValueError
