"""Public aggregate recipes and private receipt intake."""
from html import escape
import re

if __package__:
    from . import journeys, notes, paper_reports as reports, receipts, status_page as view
else:
    import journeys, notes, paper_reports as reports, receipts, status_page as view


def instructions(item, t):
    return (f'<p dir="auto">{escape(item["statement"])}</p>'
            f'<p><a href="{item["code"]}">{t["code"]}</a> · {t["tier"]}</p><dl>'
            + "".join(f'<dt>{t[k]}</dt><dd><code>{escape(item[k])}</code></dd>'
                      for k in ("command", "expected", "duration")) + "</dl>")


def respond(handler, pending, place, settings, data):
    match = re.fullmatch(r"/en/papers/([a-z0-9-]+)/results/#p-([a-z-]+)", place)
    if not match:
        raise ValueError
    slug, key = match.groups()
    item = reports.recipe(slug, key)
    t = reports.words()
    if data is not None:
        with journeys.ledger(pending) as db:
            reports.schema(db)
            code = reports.reproduce(db, slug, key, data)
            row = reports.status(db, receipts.digest(code))
        return view.send(handler, view.page("en", notes.promise(settings), row, code=code,
                                          issued=True, different=data["verdict"] == "different"), 201)
    choices = "".join(f'<label><input type="radio" name="verdict" required value="{key}"> {label}</label>'
                      for key, label in t["verdicts"].items())
    fields = "".join(f'<label>{t[k]}<input name="{k}" dir="auto" maxlength="{limit}"'
                     + (' required' if k == 'environment' else '') + '></label>'
                     for k, limit in (("environment", 120), ("output", 64), ("difference", 320), ("pen", 48)))
    body = instructions(item, t) + f'''<p>{t["warning"]}</p>
<form action="/say?note" method="post" autocomplete="off">
<input type="hidden" name="do" value="reproduce"><input type="hidden" name="on" value="{escape(place)}">
{choices}{fields}<button>{t["submit"]}</button></form>'''
    return view.send(handler, view.document("en", t["reproduce"], body))
