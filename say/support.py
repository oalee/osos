"""Private resource offers. Only the receipt reply leaves the author inbox."""
from datetime import date
from html import escape

if __package__:
    from . import join_requests, journeys, notes, receipts, status_page
else:
    import join_requests, journeys, notes, receipts, status_page

RESOURCES = ("time", "skills", "equipment", "hosting", "compute", "access")
ACTIONS = ("accept", "decline", "question")


def form(lang, days):
    words = status_page.words()[lang]["forms"]["support"]
    options = "".join(f'<option value="{key}">{escape(words[key])}</option>' for key in RESOURCES)
    credit = "".join(f'<option value="{key}">{escape(words[key])}</option>'
                     for key in ("none", "anonymous", "named"))
    return status_page.document(lang, words["title"], f"""
<style>
form label {{margin:1rem 0}}
form select,form textarea,form input,form button {{display:block;width:100%}}
form input[hidden] {{display:none}}
</style>
<p><strong>{words["rule"]}</strong> {words["privacy"]}</p>
<p>{words["receipt"].format(days=status_page.num(days, lang))}</p>
<form action="/say?note" method="post" autocomplete="off" spellcheck="false">
<input type="hidden" name="lang" value="{lang}"><input type="hidden" name="do" value="support">
<input hidden name="website">
<label>{words["resource"]}<select name="resource" required>
<option value="">{words["choose"]}</option>{options}</select></label>
<label>{words["text"]}<textarea name="text" rows="3" dir="auto" required maxlength="500"></textarea></label>
<label>{words["contact"]}<input name="contact" dir="auto" maxlength="160"></label>
<label>{words["credit"]}<select name="credit">{credit}</select></label>
<label>{words["name"]}<input name="name" dir="auto" maxlength="48"></label>
<button>{words["send"]}</button></form>""")


def submit(pending, data):
    if (set(data) - {"resource", "text", "contact", "credit", "name", "website"}
            or data.get("website") or data["resource"] not in RESOURCES):
        raise ValueError
    text = join_requests.field(data["text"].replace("\r\n", "\n"), 500, True)
    contact = join_requests.field(data.get("contact", ""), 160)
    credit = data.get("credit", "none")
    name = join_requests.field(data.get("name", ""), 48)
    if (not text or credit not in ("none", "anonymous", "named")
            or bool(name) != (credit == "named")):
        raise ValueError
    # Contact may contain an address. Never copy it to a title, credit or receipt.
    notes.scan(dict(text=text, credit=name))
    code = receipts.issue()
    with journeys.ledger(pending) as db:
        if db.execute("SELECT count(*) FROM support WHERE action IS NULL").fetchone()[0] >= 500:
            raise OverflowError
        db.execute("""INSERT INTO support(key,sent,resource,text,contact,credit,name)
                      VALUES(?,?,?,?,?,?,?)""", (receipts.digest(code), date.today().isoformat(),
                      data["resource"], text, contact, credit, name))
    return code


def answer(db, key, action, note, day):
    if action not in ACTIONS or not status_page.public_text(note):
        raise ValueError
    if not db.execute("""UPDATE support SET action=?, reply=?, answered=?
                         WHERE key=? AND action IS NULL""", (action, note, day, key)).rowcount:
        raise LookupError


def status(db, key, withdraw, can_withdraw):
    row = db.execute("SELECT sent,action,reply,answered FROM support WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    if row["action"]:
        return dict(kind="support", state="answered", sent=row["sent"],
                    outcome=dict(date=row["answered"], note=row["reply"], decision=row["action"]))
    if withdraw and can_withdraw:
        db.execute("DELETE FROM support WHERE key=? AND action IS NULL", (key,))
        return dict(state="withdrawn")
    return dict(kind="support", state="sent", sent=row["sent"], withdraw=can_withdraw)
