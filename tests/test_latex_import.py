"""Offline ZIP and account fixtures, with a memory-only repository boundary."""
import base64
import io
from email.message import Message
from pathlib import Path
import stat
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlparse
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import account_ui as ui
import latex_papers as papers
import latex_zip as latex


def archive(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            z.writestr(name, value)
    return out.getvalue()


PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
PROJECT = archive({
    "src/main.tex": r"""\documentclass{article}
\title{Energy \& mass}
\newcommand{\speed}{c}
\begin{document}
\maketitle
% \input{missing}
\input{intro}
\include{results.tex}
\bibliography{papers}
\end{document}""",
    "src/intro.tex": r"""\section{Intro}
See \cite{a,b} for $E=mc^2$.
\[\frac{x}{y}\]""",
    "src/results.tex": r"""\subsection{Plots}
\begin{figure}[h]
\includegraphics[width=2cm]{plot}
\caption{Measurements}
\end{figure}
\begin{table}X & Y\end{table}
\begin{tikzpicture}\draw (0,0);\end{tikzpicture}
\speed{} and \cite{missing}""",
    "src/papers.bib": '@article{a,title={One},year=2020}\n@book{b,title="Two"}',
    "src/plot.png": PNG,
})


class Api(Exception):
    pass


class Conversion(unittest.TestCase):
    def test_project(self):
        text, bib, assets, notes = latex.convert(PROJECT)
        for part in ["## Intro", "### Plots", "[@a; @b]", "$E=mc^2$", "$$\n\\frac{x}{y}\n$$",
                     "![Add alt text](figures/f1.png)", "Measurements", r"\newcommand{\speed}{c}",
                     r"\begin{table}X & Y\end{table}", r"\cite{missing}"]:
            self.assertIn(part, text)
        self.assertIn("tikzpicture", " ".join(notes))
        self.assertIn("Describe figure", " ".join(notes))
        files = latex.unpack(latex.export(text, bib, assets))
        self.assertEqual(files["figures/f1.png"], PNG)
        self.assertEqual(files["paper.md"].decode(), text)
        tex = files["main.tex"].decode()
        for part in [r"\documentclass{article}", r"\section{Intro}", r"\cite{r1,r2}",
                     r"\bibitem{r1} One. 2020", r"\bibitem{r2} Two", r"\includegraphics",
                     r"\[\frac{x}{y}\]", r"\end{document}"]:
            self.assertIn(part, tex)
        self.assertEqual(tex.count("{"), tex.count("}"))
        self.assertNotIn(r"\draw", tex)

    def test_no_active_source(self):
        text = r"""# Example
\write18{bad} & 50%
$\input{secret}$ $^^5cinput$ $\csname foo\endcsname$
![x](../../secret)
[@a]"""
        tex = latex.unpack(latex.export(text, r"@book{a,title={\input bad}}", {"../bad": b"x"}))["main.tex"]
        for bad in [b"\\write", b"\\input", b"^^", b"\\csname", b"\\includegraphics"]:
            self.assertNotIn(bad, tex)
        self.assertIn(b"50\\%", tex)

    def test_bad_archives(self):
        link = zipfile.ZipInfo("link")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for path in ["../bad", "/file", "dir/../x", "C:/bad", "a\\b", link]:
            with self.assertRaises(ValueError):
                latex.unpack(archive({path: "bad"}))
        for data in [b"invalid", archive({"A": "", "a": ""}), archive({"big": b"x"*(latex.LIMIT+1)}),
                     archive({str(k): "" for k in range(257)})]:
            with self.assertRaises(ValueError):
                latex.unpack(data)

    def test_preflight_before_decompression(self):
        for files in ({"first": "ok", "large": b"x" * (256 << 10)},
                      {"first": "ok", "second": "../", "../last": ""}):
            data = archive(files)
            with patch.object(zipfile.ZipFile, "open", side_effect=AssertionError) as opened:
                with self.assertRaises(ValueError):
                    latex.unpack(data)
                opened.assert_not_called()

    def test_source_bytes_and_conversion_budget(self):
        for body in ("é" * 256000, r"\unknown{}" * 2001):
            with self.assertRaises(ValueError):
                latex.convert(archive({"main.tex": r"\begin{document}" + body + r"\end{document}"}))

    def test_loop(self):
        with self.assertRaises(ValueError):
            latex.convert(archive({"main.tex": r"\begin{document}\input{main}\end{document}"}))


class Account(unittest.TestCase):
    def setUp(self):
        self.user = dict(id="fixture", name="Test", account=True, roles={})
        self.store = SimpleNamespace(cfg={"features": {"latex_import": True}}, lock=threading.Lock(),
                                     proposals={"dir": "/fixture"}, review_dir=Path("/fixture"))
        self.req = SimpleNamespace(command="GET", headers=Message(), member_budget=Mock(),
                                   send=Mock(side_effect=lambda *args, **kw: args), path=papers.ROUTE)
        self.req.headers["Cookie"] = ui.CSRF + "=" + "n"*43 + "; " + ui.SESSION + "=fixture"
        self.enterContext(patch.object(ui.accounts, "enabled", return_value=True))
        self.enterContext(patch.object(ui.auth, "user_for_cookie", return_value=self.user))
        self.registry = {}
        self.enterContext(patch.object(papers.papers, "projects", return_value=self.registry))

    def page(self):
        ui.page(self.req, urlparse(self.req.path), self.store, Api)
        return self.req.send.call_args.args

    def test_switch(self):
        self.store.cfg = {}
        self.assertEqual(self.page()[0], 404)
        self.store.cfg = {"features": {"latex_import": True}}
        status, html, *_ = self.page()
        self.assertEqual(status, 200)
        self.assertIn(b'multipart/form-data', html)

    def import_project(self):
        self.req.command = "POST"
        self.req.headers["Content-Type"] = "multipart/form-data; boundary=example"
        self.req.headers["Host"] = "fixture.invalid"
        self.req.headers["Origin"] = "https://fixture.invalid"
        csrf = ui.csrf("n"*43, "fixture", "latex").encode()
        raw = (b'--example\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n' + csrf +
               b'\r\n--example\r\nContent-Disposition: form-data; name="zip"; filename="paper.zip"\r\n\r\n' +
               PROJECT + b'\r\n--example--\r\n')
        self.req.headers["Content-Length"] = str(len(raw))
        self.req.rfile = io.BytesIO(raw.replace(csrf, b"x"*64))
        self.assertEqual(self.page()[0], 403)
        self.req.rfile = io.BytesIO(raw)
        saved = {}
        with patch.object(papers.contributions, "copy_budget"), patch.object(Path, "mkdir"), \
                patch.object(Path, "write_bytes", lambda p, b: saved.update({p.name: b})), \
                patch.object(papers.proposals, "_git"), patch.object(papers.papers, "commit"), \
                patch.object(papers.papers, "save_project", side_effect=lambda _, c: self.registry.update({c["branch"]: c})):
            status, _, _, headers = self.page()
        self.assertEqual(status, 303)
        self.assertIn("paper.md", saved)
        self.req.path = dict(headers)["Location"]
        self.req.command = "GET"
        return saved

    def test_post_and_owner(self):
        self.import_project()
        with patch.object(papers.papers, "revision", return_value="abc"), \
                patch.object(papers.papers, "read", return_value="</textarea><script>"):
            html = self.page()[1]
            self.assertIn(b"&lt;script&gt;", html)
            self.assertIn(b"Import report", html)
        self.user["id"] = "other"
        with self.assertRaises(Api) as exc:
            self.page()
        self.assertEqual(exc.exception.args[0], 404)


if __name__ == "__main__":
    unittest.main()
