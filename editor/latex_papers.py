"""Private, member-owned independent manuscripts with no upstream or publication route."""
from html import escape
import io
import zipfile
from pathlib import Path
import re
import secrets
import shutil
from urllib.parse import parse_qs, quote

import features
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


def register(store, item):
    """Only independent, owner-bound projects may become editor roots."""
    import latex_write
    key, main = item["branch"], item["doc"]
    path = location(store, key)
    label = "Private paper " + key
    if (item.get("kind") != "independent" or item.get("visibility") != "private"
            or not item.get("latex") or not item.get("uid") or item["dir"] != str(path)
            or not latex_write.valid(main, (".tex",)) or "/" in main
            or not latex_write.safe(path, main) or not (path / ".git").is_dir()
            or (path / ".git").is_symlink() or label in store.roots):
        raise ValueError
    store.tex_owners[label] = item
    store.latex[label] = main
    store.roots[label] = path


def restore(store):
    for key, item in papers.projects(store).items():
        if item.get("latex") and item.get("branch") == key and item.get("doc", "").endswith(".tex"):
            try:
                register(store, item)
            except ValueError:
                continue


def native_files(raw, *, exported=False):
    import latex_write
    files = latex_zip.unpack(raw)
    if exported:
        files.pop("paper.md")
    roots = [n for n, b in files.items() if n.endswith(".tex") and rb"\begin{document}" in b]
    mains = [n for n in roots if Path(n).name == "main.tex"] or roots
    if len(mains) != 1:
        raise ValueError
    main = Path(mains[0]).name
    prefix = mains[0][:-len(main)]
    project = {}
    for full, data in files.items():
        name = full.removeprefix(prefix)
        if (not full.startswith(prefix) or proposals.forbidden(full)
                or not latex_write.valid(name, latex_write.PROJECT_FILES)
                or any(p in ("node_modules", "_build") for p in Path(name).parts)
                or len(data) > 5_000_000):
            raise ValueError
        if name.endswith(latex_write.SOURCE):
            text = data.decode("utf-8")
            if "\0" in text or proposals.FORBIDDEN.search(text):
                raise ValueError
        elif not data.startswith(latex_write.ART[Path(name).suffix]):
            raise ValueError
        project[name] = data
    if any(str(p) in project for name in project for p in Path(name).parents):
        raise ValueError
    return main, project


def import_project(store, user, raw, *, exported=False):
    main, files = native_files(raw, exported=exported)
    key = secrets.token_hex(16)
    path = location(store, key)
    contributions.copy_budget(user, store.review_dir)
    title = re.search(r"\\title\s*\{([^{}\n]+)\}", files[main].decode())
    item = dict(kind="independent", branch=key, dir=str(path), uid=user["id"], doc=main,
                visibility="private", latex=True, title=title[1][:120] if title else main)
    path.mkdir(mode=0o700, parents=True)
    try:
        proposals._git(path, "init", "-q", "-b", "main")
        for name, data in files.items():
            (path / name).parent.mkdir(parents=True, exist_ok=True)
            (path / name).write_bytes(data)
        papers.commit(path, user["name"], "Import a private LaTeX project", files)
        papers.save_project(store, item)
    except Exception:
        shutil.rmtree(path)
        raise
    register(store, item)
    return ROUTE + "?draft=" + key


def project_screen(store, item, path, query, t):
    import latex_write
    key, main = item["branch"], item["doc"]
    label = "Private paper " + key
    if store.tex_owners.get(label) != item:
        raise ValueError
    if parse_qs(query).get("download") == ["1"]:
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in latex_write.paths(path, lambda *args: ValueError()):
                archive.writestr(name, (path / name).read_bytes())
        return output.getvalue()
    link = "/edit/?lang=en#" + quote(label + "/" + main, safe="")
    return (escape(item["title"]), '<p>Private LaTeX project · Only you can open this paper.</p>'
            f'<p><a href="{link}">Open project</a></p>'
            f'<p><a href="?draft={key}&amp;download=1">Download saved LaTeX ZIP</a></p>'
            '<p><a href="./">All private papers</a></p>')


def screen(store, user, query, form, t, render, error):
    if not features.enabled(store.cfg, "latex_import") or not contributions.member(user) or not store.proposals:
        raise error(404, t("Paper unavailable."))
    try:
        native = features.enabled(store.cfg, "latex_write")
        if native and form and isinstance(form.get("zip"), bytes):
            with store.lock:
                return import_project(store, user, form["zip"])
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
                if c["doc"].endswith(".tex"):
                    if not native or form is not None or c["branch"] != key:
                        raise error(404, t("Paper unavailable."))
                    return project_screen(store, c, path, query, t)
                if c["dir"] != str(path) or c["doc"] != "paper.md" or c["branch"] != key:
                    raise ValueError
                if native and form and form.get("open_project") == "1":
                    head = papers.revision(c)
                    if head != form.get("revision"):
                        raise ValueError
                    assets = {}
                    for name in ["references.bib", *c["assets"]]:
                        if name != "references.bib" and not re.fullmatch(latex_zip.IMAGE, name):
                            raise ValueError
                        file = path / name
                        if not proposals.canonical(file) or file.stat().st_nlink != 1:
                            raise ValueError
                        assets[name] = file.read_bytes()
                    raw = latex_zip.export(papers.read(c, head), assets.pop("references.bib").decode(), assets)
                    return import_project(store, user, raw, exported=True)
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
            if native:
                body = "<p>Upload a UTF-8 LaTeX ZIP up to 8 MiB. Include one main document, sources, bibliography and figures. The first save keeps the imported files.</p>"
            fields = '<label>' + t("Project ZIP") + '<input required type="file" accept=".zip" name="zip"></label>'
            body += render("latex", fields, t("Import a private project" if native else "Import a private draft")).replace(
                '<form ', '<form enctype="multipart/form-data" ', 1)
            for k, item in mine.items():
                if not native and item["doc"] != "paper.md":
                    continue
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
        if native:
            body += "<p>Create a separate project from the saved LaTeX export. Your original draft stays here.</p>"
            body += render("latex", f'<input type="hidden" name="draft" value="{key}">'
                           f'<input type="hidden" name="revision" value="{head}">'
                           '<input type="hidden" name="open_project" value="1">', "Open as LaTeX project")
        body += f'<p><a href="?draft={key}&amp;download=1">' + t("Download saved LaTeX ZIP") + "</a></p>"
        body += "<p>" + t("The article uses basic math and plain text references. Review paper.md for raw blocks, unsupported math and original Unicode.") + "</p>"
        return escape(c["title"]), body
    except papers.Refused as exc:
        raise error(exc.status, t(exc.en)) from None
    except proposals.Refused as exc:
        raise error(exc.code, t(exc.msg)) from None
    except (ValueError, marks.Conflict):
        raise error(400, t("Check the ZIP limits, one main document, unique references, included files and review marks.")) from None
