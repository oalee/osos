"""Private resource offers. Only the receipt reply leaves the author inbox."""
from datetime import date
from html import escape
import json
from urllib.parse import urlsplit

if __package__:
    from . import join_requests, journeys, notes, receipts, status_page
else:
    import join_requests, journeys, notes, receipts, status_page

RESOURCES = ("time", "skills", "equipment", "hosting", "compute", "access")
ACTIONS = ("accept", "decline", "question")


RESEARCH = ("data", "resources", "mediated")
FIELDS = {"data": {"claim": 300, "source": 500, "license": 120},
          "resources": {}, "mediated": {"helper": 48}}


def research_form(lang, days, kind):
    forms = status_page.words()[lang]["forms"]
    w, common = forms["research"], forms["support"]
    fields = ""
    if kind == "data":
        fields += f'<p><a href="{notes.PAPER}results/">{escape(w["civic"])}</a></p>'
    else:
        fields += (f'<label>{w["project"]}<select name="project" required>'
                   f'<option value="">{common["choose"]}</option>'
                   f'<option value="civic">{w["civic"]}</option>'
                   f'<option value="platform">{w["platform"]}</option></select></label>')
    if kind == "resources":
        options = "".join(f'<option value="{key}">{common[key]}</option>' for key in RESOURCES)
        fields += (f'<label>{common["resource"]}<select name="resource" required>'
                   f'<option value="">{common["choose"]}</option>{options}</select></label>')
    for key, limit in FIELDS[kind].items():
        typ = "url" if key == "source" else "text"
        fields += f'<label>{w[key]}<input type="{typ}" dir="auto" name="{key}" required maxlength="{limit}"></label>'
    fields += f'<label>{w[kind + "_text"]}<textarea name="text" rows="5" dir="auto" required maxlength="1500"></textarea></label>'
    if kind == "resources":
        fields += f'<label>{common["contact"]}<input name="contact" dir="auto" maxlength="160"></label>'
    credit = "".join(f'<option value="{key}">{w[key]}</option>' for key in ("none", "anonymous", "named"))
    consent = (f'<label><input type="checkbox" name="consent" value="yes" required> {w["consent"]}</label>'
               if kind == "mediated" else "")
    return status_page.document(lang, w[kind], f"""
<style>
form label {{display:block;margin-block:1rem}}
form select,form textarea,form input:not([type=checkbox]),form button {{width:100%}}
form input[type=checkbox] {{vertical-align:middle;min-height:1.5rem;width:1.5rem}}
main :focus-visible {{outline:3px solid #175d99;outline-offset:3px}}
@media (prefers-color-scheme:dark) {{
  body {{color-scheme:dark;background:#14171a;color:#e8e6e1}}
  main a,main small {{color:#98ded5}}
  form input,form textarea,form select,form button {{border-color:#98ded5}}
  main :focus-visible {{outline-color:#98ded5}}
}}
</style>
<p>{w["intro"]} {common["receipt"].format(days=status_page.num(days, lang))}</p>
<form action="/say?note" method="post" autocomplete="off" spellcheck="false">
<input type="hidden" name="lang" value="{lang}"><input type="hidden" name="do" value="{kind}">
<input hidden name="website">{fields}
<label>{w["credit"]}<select name="credit" required><option value="">{common["choose"]}</option>{credit}</select></label>
<label>{w["name"]}<input name="name" dir="auto" maxlength="48"></label>{consent}
<button>{common["send"]}</button></form>""")


def form(lang, days, kind="support"):
    if kind in RESEARCH:
        return research_form(lang, days, kind)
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


def proposal(kind, data, text):
    # Store structured details in the existing private ledger, never in the open queue.
    project = "civic" if kind == "data" else data.pop("project")
    if project not in ("civic", "platform"):
        raise ValueError
    details = dict(project=project, text=text)
    for key, limit in FIELDS[kind].items():
        value = join_requests.field(data.pop(key), limit)
        if not value:
            raise ValueError
        if key == "source":
            url = urlsplit(value)
            if (not value.startswith("https://") or not url.hostname or "." not in url.hostname
                    or url.username or url.query or url.fragment or "\\" in value):
                raise ValueError
        notes.scan({"source" if key == "source" else "text": value})
        details[key] = value
    if kind == "resources":
        details["offer"] = data.pop("resource")
        if details["offer"] not in RESOURCES:
            raise ValueError
    if kind == "mediated":
        if data.pop("consent") != "yes":
            raise ValueError
        details["helper_confirmed_wording_and_credit"] = "yes"
    return json.dumps(details, ensure_ascii=False)


def submit(pending, data, kind="support"):
    data = data.copy()
    text = join_requests.field(data.pop("text").replace("\r\n", "\n"), 500 if kind == "support" else 1500, True)
    contact = join_requests.field(data.pop("contact", ""), 160) if kind in ("support", "resources") else ""
    credit = data.pop("credit", "none" if kind == "support" else "")
    name = join_requests.field(data.pop("name", ""), 48)
    if (not text or credit not in ("none", "anonymous", "named") or data.pop("website", "")
            or bool(name) != (credit == "named") or (kind in RESEARCH and name and not status_page.public_text(name))):
        raise ValueError
    notes.scan(dict(text=text, credit=name))
    resource = kind
    if kind == "support":
        resource = data.pop("resource")
        if resource not in RESOURCES:
            raise ValueError
    else:
        text = proposal(kind, data, text)
    if data:
        raise ValueError
    code = receipts.issue()
    with journeys.ledger(pending) as db:
        if db.execute("SELECT count(*) FROM support WHERE action IS NULL").fetchone()[0] >= 500:
            raise OverflowError
        db.execute("""INSERT INTO support(key,sent,resource,text,contact,credit,name)
                      VALUES(?,?,?,?,?,?,?)""", (receipts.digest(code), date.today().isoformat(),
                      resource, text, contact, credit, name))
    return code


def actions(resource):
    # The helper's checkbox is only an assertion. A separate author decision
    # covers the independently verified wording and attribution of this row.
    return ("verified_accept", "decline", "question") if resource == "mediated" else ACTIONS


def answer(db, key, action, note, day):
    row = db.execute("SELECT resource FROM support WHERE key=?", (key,)).fetchone()
    if not row:
        raise LookupError
    if action not in actions(row[0]) or not status_page.public_text(note):
        raise ValueError
    if not db.execute("""UPDATE support SET action=?, reply=?, answered=?
                         WHERE key=? AND action IS NULL""", (action, note, day, key)).rowcount:
        raise LookupError


def status(db, key, withdraw, can_withdraw):
    row = db.execute("SELECT sent,action,reply,answered,resource,credit,name FROM support WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    if row["action"]:
        verified = row["resource"] == "mediated" and row["action"] == "verified_accept"
        accepted = verified or (row["resource"] in ("data", "resources") and row["action"] == "accept")
        return dict(kind="support", state="answered", sent=row["sent"],
                    research=row["resource"] in RESEARCH,
                    credit=row["name"] if accepted and row["credit"] == "named" else "",
                    anonymous=accepted and row["credit"] == "anonymous",
                    outcome=dict(date=row["answered"], note=row["reply"], decision="accept" if verified else row["action"]))
    if withdraw and can_withdraw:
        db.execute("DELETE FROM support WHERE key=? AND action IS NULL", (key,))
        return dict(state="withdrawn")
    return dict(kind="support", state="sent", sent=row["sent"], withdraw=can_withdraw)
