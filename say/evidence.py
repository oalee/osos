"""Public question matching stays in the browser. Evidence is verified on POST."""
from functools import lru_cache
from html import escape
import http.client
import json
import re
from urllib.parse import quote, urlencode
import yaml

if __package__:
    from . import notes, status_page
else:
    import notes, status_page


@lru_cache(maxsize=256)
def doi_title(doi):
    if not re.fullmatch(r"10\.\d{4,9}/[A-Za-z0-9._();:/-]{1,180}", doi):
        raise ValueError
    connection = http.client.HTTPSConnection("api.crossref.org", timeout=4)
    try:
        connection.request("GET", "/works/" + quote(doi, safe=""))
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError
        title = json.loads(response.read(1000000))["message"]["title"][0]
        if not isinstance(title, str) or not title.strip() or len(title) > 1000:
            raise ValueError
        return title
    except http.client.HTTPException as exc:
        raise ValueError from exc
    finally:
        connection.close()


def catalog():
    from tools import brand
    for path in sorted((notes.ROOT / "site/qa/qa").glob("*.yml")):
        data = brand.expand(yaml.safe_load(path.read_text()))
        yield path.stem, data


def matches():
    links = []
    for slug, data in catalog():
        if title := data.get("fa", {}).get("title"):
            links.append(f'<a hidden href="/fa/questions/{slug}/">{escape(title)}</a>')
    return '<aside id="matches" aria-live="polite">آیا پرسش شما این است؟' + "".join(links) + '</aside>'


def claims():
    for slug, data in catalog():
        for i, claim in enumerate(data["answers"][0].get("claims", []), 1):
            if (claim.get("quote") and claim.get("statement")
                    and re.fullmatch(r"https?://[^\s]+", claim.get("source_url") or "")):
                yield f"/en/questions/{slug}/#p-claim-{i}", claim


def choices():
    links = ""
    for place, claim in claims():
        url = urlencode(dict(lang="en", do="check", on=place))
        links += f'<li><a href="/say?note&amp;{escape(url)}">{escape(claim["statement"])}</a></li>'
    return status_page.document("en", words()["choose"], "<ul>" + links + "</ul>")


def words(lang="en"):
    forms = status_page.words()
    return forms[lang]["forms"]["note"].get("evidence", forms["en"]["forms"]["note"]["evidence"])


VERDICTS = ("yes", "partly", "no", "unavailable")
RELATIONS = ("supports", "contradicts", "detail")


def check_page(place, claim):
    labels = words()
    buttons = "".join(f'<button name="verdict" value="{v}">{escape(label)}</button>'
                      for v, label in zip(VERDICTS, labels["verdicts"]))
    return status_page.document("en", labels["question"], f'''
<style>.pair{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:1rem}}</style>
<div class="pair"><article>{escape(claim["statement"])}</article>
<article>{escape(claim["quote"])}<p><a rel="noreferrer" href="{escape(claim["source_url"])}">
{escape(claim.get("source_title") or claim["source_url"])}</a></p></article></div>
<form method="post" action="/say?note" autocomplete="off">
<input type="hidden" name="lang" value="en"><input type="hidden" name="do" value="check">
<input type="hidden" name="on" value="{escape(place)}">
<label>{labels["explanation"]}<textarea name="text" dir="auto" maxlength="1500"></textarea></label>
{buttons}
</form>''')


def validate(kind, data, sentence):
    extra = {}
    if kind == "check":
        verdict = data.pop("verdict")
        if verdict not in VERDICTS or set(data) != {"text"} or len(data["text"]) > 1500:
            raise ValueError
        if verdict in ("partly", "no"):
            if not data["text"].strip():
                raise ValueError
            kind = "error"
        data["text"] = verdict + " · " + data["text"]
        extra.update(verdict=verdict, sentence=sentence)
    elif kind == "source":
        location = notes.join_requests.field(data.pop("location"), 160)
        selected = data.pop("sentence", "").strip() or sentence
        relation = data.pop("relation")
        if (not location or not data["source"].strip() or sentence.count(selected) != 1
                or not data["text"].strip() or relation not in RELATIONS):
            raise ValueError
        extra.update(quote=data["text"].strip(), sentence=selected, location=location, relation=relation)
        if relation == "contradicts":
            kind = "error"
    elif kind == "wording" and "old" in data:
        old = data.pop("old").strip()
        if not old or len(old) > 500 or sentence.count(old) != 1 or old == data["text"]:
            raise ValueError
        extra.update(old=old, new=data["text"])
    elif kind == "ask":
        kind = "question"
    return kind, dict(notes.validate(data), **extra)
