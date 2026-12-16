#!/usr/bin/env python3
"""Export one paper chapter (MyST Markdown) to LaTeX and PDF, with Persian text set right-to-left (R19).

  tools/paper_export.py CHAPTER.md OUTDIR [--bib references.bib]

Steps: MyST blocks (figure, table, labels, cross-references, numbered equations) are rewritten for Pandoc; Pandoc (docker image
pandoc/core) makes the LaTeX body; runs of Arabic script are wrapped in \\textpersian{}; a small wrapper adds polyglossia with the
Amiri font; XeLaTeX and BibTeX run in the local docker image `osos-tex` (the sharelatex image plus polyglossia, bidi, Amiri;
see docs/REVIEWERS-BUILD-2026-12-16.md for how it was built). Writes OUTDIR/chapter.tex, chapter.pdf and a log. Private files only:
the output stays on this computer.
"""
import re, shutil, subprocess, sys
from pathlib import Path

AR = r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]"
RUN = re.compile(AR + r"(?:[\s\d۰-۹٠-٩.,:;!?\-/()،؛؟‌_]*" + AR + r")*")


def _opts(body):
    o = dict(re.findall(r"^:(\w+):[ \t]*(.*)$", body, flags=re.M))
    return o, re.sub(r"^:\w+:.*\n?", "", body, flags=re.M).strip()


def _plain(c):
    return re.sub(r"[*_`]", "", c).replace("\n", " ").strip()


def _directives(t):
    """Figure, subfigure group and table directives, found by their fences (the inner ones have fewer colons)."""
    L, out, i = t.split("\n"), [], 0
    while i < len(L):
        m = re.match(r"^(:{3,})\{(figure|table)\}[ \t]*(.*)$", L[i])
        if not m:
            out.append(L[i]); i += 1; continue
        n, kind, arg = len(m.group(1)), m.group(2), m.group(3).strip()
        j = i + 1
        while j < len(L) and not re.match(r"^:{%d}[ \t]*$" % n, L[j]): j += 1
        body = "\n".join(L[i + 1:j]); i = j + 1
        if kind == "table":
            o, rest = _opts(body)
            out += [rest, "", ": " + arg + (" {#" + o["label"] + "}" if o.get("label") else ""), ""]
        elif arg:   # figure with a file
            o, cap = _opts(body)
            at = (["#" + o["label"]] if o.get("label") else []) + (["width=" + o["width"]] if o.get("width", "").endswith("%") else [])
            out += [f"![{_plain(cap)}]({arg})" + ("{" + " ".join(at) + "}" if at else ""), ""]
        else:       # a group of subfigures: inner figures, then the caption
            files = re.findall(r"^:{3,}\{figure\}[ \t]*(\S+)", body, flags=re.M)
            rest = re.sub(r"^:{3,}\{figure\}.*?^:{3,}[ \t]*$", "", body, flags=re.M | re.S)
            o, cap = _opts(rest)
            tex = "\\begin{figure}[htbp]\\centering\n" + "\n".join(f"\\includegraphics[width=0.9\\linewidth,height=0.22\\textheight,keepaspectratio]{{{f}}}\\par" for f in files)
            tex += "\n\\caption{" + _plain(cap).replace("&", "\\&").replace("%", "\\%").replace("#", "\\#").replace("_", "\\_") + "}" + ("\\label{" + o["label"] + "}" if o.get("label") else "") + "\n\\end{figure}"
            out += ["```{=latex}", tex, "```", ""]
    return "\n".join(out)


def myst_to_pandoc(t):
    t = re.sub(r"\A---\n.*?\n---[ \t]*\n", "", t, flags=re.S)
    t = re.sub(r"^\([^)\s]+\)=[ \t]*\n", "", t, flags=re.M)
    t = re.sub(r"(\$\$)[ \t]*\([^)\s]+\)[ \t]*$", r"\1", t, flags=re.M)

    t = _directives(t)

    def ref(m):
        k = m.group(1)
        word = "Figure" if k.startswith("fig") else "Table" if k.startswith(("tab", "top")) else "Section"
        return f"`{word}~\\ref{{{k}}}`{{=latex}}"
    t = re.sub(r"\[\]\(#([^)\s]+)\)", ref, t)
    return t


def persian(tex):
    return RUN.sub(lambda m: "\\textpersian{" + m.group(0).strip() + "}" + (" " if m.group(0).endswith(" ") else ""), tex)


WRAP = r"""\documentclass[11pt,a4paper]{report}
\usepackage[a4paper,margin=2.5cm]{geometry}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{english}
\setotherlanguage{persian}
\newfontfamily\persianfont[Script=Arabic,Path=/usr/local/texlive/2026/texmf-dist/fonts/truetype/public/amiri/,Extension=.ttf,UprightFont=Amiri-Regular,BoldFont=Amiri-Bold,ItalicFont=Amiri-Italic,BoldItalicFont=Amiri-BoldItalic]{Amiri}
\usepackage{graphicx,booktabs,longtable,array,caption,natbib,amsmath,xcolor}
% hyperref is left out on purpose: with natbib it ran out of memory on a footnote after a citation (R19)
\usepackage{url}
\providecommand{\hyperref}[2][]{#2}\providecommand{\href}[2]{#2}\providecommand{\hypertarget}[2]{#2}\providecommand{\hyperlink}[2]{#2}
\providecommand{\pandocbounded}[1]{#1}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\setkeys{Gin}{width=\linewidth,height=0.45\textheight,keepaspectratio}
\bibliographystyle{plainnat}
\begin{document}
\setcounter{chapter}{4}
@@BODY@@
\bibliography{references}
\end{document}
"""


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    bib = Path(sys.argv[sys.argv.index("--bib") + 1]) if "--bib" in sys.argv else src.parent / "references.bib"
    out.mkdir(parents=True, exist_ok=True)
    (out / "in.md").write_text(myst_to_pandoc(src.read_text("utf-8")), "utf-8")
    if (src.parent / "figures").is_dir() and not (out / "figures").exists():
        shutil.copytree(src.parent / "figures", out / "figures")
    shutil.copy(bib, out / "references.bib")
    u = f"{__import__('os').getuid()}:{__import__('os').getgid()}"
    r = subprocess.run(["sg", "docker", "-c", f"docker run --rm --user {u} -v {out}:/d -w /d pandoc/core in.md -f markdown+tex_math_dollars+raw_tex+pipe_tables+implicit_figures+link_attributes+multiline_tables -t latex --natbib --top-level-division=chapter --wrap=preserve -o body.tex"], capture_output=True, text=True)
    (out / "pandoc.log").write_text(r.stdout + r.stderr)
    if r.returncode:
        sys.exit("pandoc failed: " + r.stderr[:500])
    body = persian((out / "body.tex").read_text("utf-8"))
    (out / "chapter.tex").write_text(WRAP.replace("@@BODY@@", body), "utf-8")
    cmd = "xelatex -interaction=nonstopmode chapter.tex >x1.log 2>&1; bibtex chapter >b.log 2>&1; xelatex -interaction=nonstopmode chapter.tex >x2.log 2>&1; xelatex -interaction=nonstopmode chapter.tex >x3.log 2>&1"
    subprocess.run(["sg", "docker", "-c", f"docker run --rm --user {u} -e HOME=/tmp -v {out}:/d -w /d --entrypoint sh osos-tex -c '{cmd}'"])
    print("PDF" if (out / "chapter.pdf").exists() else "no PDF", "in", out)


if __name__ == "__main__":
    main()
