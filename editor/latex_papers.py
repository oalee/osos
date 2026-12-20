"""Private, member-owned independent manuscripts with no upstream or publication route."""
from html import escape
from pathlib import Path
import re
import secrets
import shutil
from urllib.parse import parse_qs

import contributions
import copy_publication as papers
import latex_zip
import marks
import proposals

ROUTE = "/account/latex/"


def upload(headers, raw):
    boundary = headers.get_boundary() or ""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,70}", boundary):
        raise ValueError
    parts = raw.split(b"--" + boundary.encode(), 4)
    if len(parts) != 4 or parts[0] or parts[-1] not in (b"--\r\n", b"--"):
        raise ValueError
    values = {}
    for part in parts[1:3]:
        head, sep, body = part.partition(b"\r\n\r\n")
        m = re.match(rb'\r\nContent-Disposition: form-data; name="(csrf|zip)"', head, re.I)
        if not m or not sep or len(head) > 2048 or not body.endswith(b"\r\n"):
            raise ValueError
        values[m[1].decode()] = [body[:-2]]
    if set(values) != {"zip", "csrf"}:
        raise ValueError
    values["csrf"][0] = values["csrf"][0].decode()
    return values


def location(store, key):
    if not re.fullmatch("[0-9a-f]{32}", key):
        raise ValueError
    path = Path(store.proposals["dir"]) / "_papers" / key
    if proposals.forbidden(path) or not proposals.canonical(path):
        raise ValueError
    return path


def create(store, user, converted):
    text, bib, assets, notes = converted
    contributions.check_size(text)
    if marks.clean(text) != text:
        raise ValueError
    key = secrets.token_hex(16)
    path = location(store, key)
    contributions.copy_budget(user, store.review_dir)
    files = {"paper.md": text.encode(), "references.bib": bib.encode(), **assets}
    path.mkdir(mode=0o700, parents=True)
    try:
        proposals._git(path, "init", "-q", "-b", "main")
        for name, data in files.items():
            (path / name).parent.mkdir(exist_ok=True)
            (path / name).write_bytes(data)
        papers.commit(path, user["name"], "Import a private manuscript", files)
        title = re.search(r"^# (.+)", text, re.M)
        papers.save_project(store, dict(kind="independent", branch=key, dir=str(path), uid=user["id"],
                            doc="paper.md", visibility="private", latex=True, assets=list(assets),
                            report=notes, title=title[1][:120] if title else "Imported paper"))
    except Exception:
        shutil.rmtree(path)
        raise
    return key


def screen(store, user, query, form, t, render, error):
    if not contributions.member(user) or not store.proposals:
        raise error(404, t("Paper unavailable."))
    try:
        converted = latex_zip.convert(form["zip"]) if form and isinstance(form.get("zip"), bytes) else None
        with store.lock:
            if converted:
                return ROUTE + "?draft=" + create(store, user, converted)
            mine = {k: c for k, c in papers.projects(store).items()
                    if c.get("latex") and c.get("visibility") == "private" and c["uid"] == user["id"]}
            key = form.get("draft") if form is not None else parse_qs(query).get("draft", [None])[0]
            if key is not None or form is not None:
                if key not in mine:
                    raise error(404, t("Paper unavailable."))
                c = mine[key]
                path = location(store, key)
                if c["dir"] != str(path) or c["doc"] != "paper.md" or c["branch"] != key:
                    raise ValueError
                if form is not None:
                    text = form.get("text", "").replace("\r\n", "\n")
                    if "\0" in text:
                        raise ValueError
                    papers.save_body(c, user, text, form.get("revision"))
                    return ROUTE + "?draft=" + key
                head = papers.revision(c)
                text = papers.read(c, head)
        if not key:
            label = t("Private LaTeX papers")
            body = "<p>" + t("Upload a UTF-8 project ZIP up to 8 MiB. Keep your original. Review raw blocks and add image descriptions before sharing.") + "</p>"
            fields = '<label>' + t("Project ZIP") + '<input required type="file" accept=".zip" name="zip"></label>'
            body += render("latex", fields, t("Import a private draft")).replace(
                '<form ', '<form enctype="multipart/form-data" ', 1)
            for k, item in mine.items():
                body += f'<p><a href="?draft={k}">{escape(item["title"])}</a></p>'
            return label, body
        if parse_qs(query).get("download") == ["1"]:
            def read(name):
                file = path / name
                if not proposals.canonical(file) or not file.is_file() or file.stat().st_nlink != 1:
                    raise ValueError
                return file.read_bytes()
            assets = {n: read(n) for n in c["assets"] if re.fullmatch(latex_zip.IMAGE, n)}
            return latex_zip.export(text, read("references.bib").decode(), assets)
        body = '<p><a href="./">' + t("All private papers") + '</a></p><h2>' + t("Import report") + '</h2>'
        body += "<ul>" + "".join("<li>" + escape(t(note)) + "</li>" for note in
                                  (c["report"] or ["No unsupported blocks detected."])) + "</ul>"
        fields = (f'<input type="hidden" name="draft" value="{key}"><input type="hidden" name="revision" value="{head}">'
                  '<label>' + t("Paper in Markdown") + f'<textarea name="text" rows="24" dir="auto" required>{escape(text)}</textarea></label>')
        body += render("latex", fields, t("Save private draft"))
        body += f'<p><a href="?draft={key}&amp;download=1">' + t("Download saved LaTeX ZIP") + "</a></p>"
        body += "<p>" + t("The article uses basic math and plain text references. Review paper.md for raw blocks, unsupported math and original Unicode.") + "</p>"
        return escape(c["title"]), body
    except papers.Refused as exc:
        raise error(exc.status, t(exc.en)) from None
    except proposals.Refused as exc:
        raise error(exc.code, t(exc.msg)) from None
    except (ValueError, marks.Conflict):
        raise error(400, t("Check the ZIP limits, one main document, unique references, included files and review marks.")) from None
