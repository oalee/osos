"""Small, non-expanding LaTeX subset. No extraction, template loading or TeX process."""
import io
import posixpath
import re
import stat
import struct
import zipfile
import zlib

LIMIT = 8 << 20
KEY = r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,79}"
IMAGE = r"figures/f[0-9]{1,3}\.(?:png|jpg|pdf)"


def unpack(data):
    files, seen, size = {}, set(), 0
    if len(data) > LIMIT:
        raise ValueError
    try:
        # Bound central directory allocation before ZipFile constructs its entries.
        if data.count(b"PK\x01\x02") > 256:
            raise ValueError
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 256:
                raise ValueError
            # Validate the entire inventory before opening even the first stream.
            for item in entries:
                name = item.orig_filename
                size += item.file_size
                if (size > 16 << 20 or item.file_size > LIMIT or len(name) > 240
                        or item.file_size > max(128 << 10, 200 * item.compress_size)
                        or item.is_dir() and item.file_size
                        or re.search(r"[\\:\x00-\x1f]", name)
                        or any(p in ("", ".", "..") for p in name.removesuffix("/").split("/"))
                        or name.casefold() in seen or item.flag_bits & 1
                        or item.compress_type not in (0, 8)
                        or stat.S_IFMT(item.external_attr >> 16) not in
                        (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG)):
                    raise ValueError
                seen.add(name.casefold())
            for item in entries:
                if not item.is_dir():
                    name = item.orig_filename
                    with archive.open(item) as src:
                        files[name] = src.read(item.file_size + 1)
                    if len(files[name]) != item.file_size:
                        raise ValueError
    except (zipfile.BadZipFile, RuntimeError, EOFError, zlib.error, struct.error, OSError) as exc:
        raise ValueError from exc
    return files


def references(bib):
    entries = {}
    for entry in re.split(r"(?m)(?=^\s{0,32}@\w+\s*[{(])", bib):
        m = re.match(r"\s*@\w+\s*[{(]\s*(" + KEY + r")\s*,", entry)
        if m:
            if m[1] in entries:
                raise ValueError
            fields = re.findall(r'(?i)\b(author|title|year|journal|doi)\s*=\s*(?:\{([^{}]*)\}|"([^"]*)"|(\d+))', entry)
            entries[m[1]] = ". ".join(a or b or c for _, a, b, c in fields) or entry.strip()
    return entries


COMMAND = re.compile(
    r"\\(?:newcommand|renewcommand|providecommand|def|DeclareMathOperator)\b[^\n]*|"
    r"\\begin\{([\w*.-]+)\}|"
    r"\\(?:includegraphics|cite[pt]?|title|author|(?:sub){0,2}section|caption|bibliography|"
    r"bibliographystyle|addbibresource|documentclass|usepackage)\*?(?:\[[^\]\n]*\])?\s*\{[^{}]*\}|"
    r"\\(?:maketitle|printbibliography)\b|\\\[|\\\(|\$\$?|\\[%&#_$]|"
    r"\\[A-Za-z@]+(?:\{[^{}\n]*\})*|\\.")


def convert(data):
    files = unpack(data)
    if sum(len(v) for k, v in files.items() if k.lower().endswith((".tex", ".bib"))) > 512000:
        raise ValueError
    sources = {k: v.decode("utf-8-sig").replace("\r\n", "\n") for k, v in files.items()
               if k.lower().endswith((".tex", ".bib"))}
    if any("\0" in v for v in sources.values()):
        raise ValueError
    roots = [k for k in sources if k.endswith(".tex") and r"\begin{document}" in sources[k]]
    main = [k for k in roots if posixpath.basename(k) == "main.tex"] or roots
    if len(main) != 1:
        raise ValueError
    base = posixpath.dirname(main[0])
    visited, assets, notes = set(), {}, []
    bib = "\n".join(v for k, v in sources.items() if k.endswith(".bib"))
    refs = references(bib)
    if bib and not refs:
        notes.append("Unrecognized bibliography. Review references.bib.")

    def expand(name, depth=0):
        if depth > 16 or name in visited:
            raise ValueError
        visited.add(name)
        def include(m):
            rel = m[1].removeprefix("./")
            if not rel.endswith(".tex"):
                rel += ".tex"
            for parent in (base, posixpath.dirname(name)):
                child = posixpath.join(parent, rel)
                if child in sources:
                    return "\n" + expand(child, depth + 1) + "\n"
            return m[0]
        source = re.sub(r"(?<!\\)%[^\n]*", "", sources[name])
        return re.sub(r"\\(?:input|include)\s*\{([^{}]+)\}", include, source)

    def raw(token, reason):
        if len(notes) >= 2000:
            raise ValueError
        notes.append(reason + " kept as raw LaTeX.")
        fence = "`" * max([3] + [len(s)+1 for s in re.findall(r"`+", token)])
        return f"\n\n{fence}latex\n{token}\n{fence}\n\n"

    def figure(m):
        rel = m[0].split("{", 1)[1][:-1].removeprefix("./")
        for suffix in ("", ".png", ".jpg", ".jpeg", ".pdf"):
            path = posixpath.join(base, rel + suffix)
            if path in files:
                ext = path.split(".")[-1].lower().replace("jpeg", "jpg")
                signature = {"png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8", "pdf": b"%PDF-"}.get(ext)
                if signature and files[path].startswith(signature):
                    dest = f"figures/f{len(assets)+1}.{ext}"
                    if len(assets) >= 128 or sum(map(len, assets.values())) + len(files[path]) > 16 << 20:
                        raise ValueError
                    assets[dest] = files[path]
                    notes.append(f"Describe figure {len(assets)} in the image brackets.")
                    return f"\n\n![Add alt text]({dest})\n\n"
        return raw(m[0], "Missing or unsupported figure")

    def scan(s, nested=False):
        out, i = [], 0
        while m := COMMAND.search(s, i):
            token = m[0]
            out.append(s[i:m.start()])
            i = m.end()
            cmd, _, arg = token.partition("{")
            cmd, arg = cmd.strip().split("[")[0].rstrip("*"), arg[:-1]
            if m[1] or token in (r"\[", r"\(", "$", "$$"):
                env = m[1]
                end = r"\end{" + env + "}" if env else {r"\[": r"\]", r"\(": r"\)"}.get(token, token)
                j = s.find(end, i)
                if j < 0:
                    out.append(raw(s[m.start():], "Unclosed block"))
                    break
                body, i = s[i:j], j + len(end)
                if not nested and env in ("figure", "figure*", "abstract"):
                    out.append(("\n\n## Abstract\n\n" if env == "abstract" else "\n\n")
                               + scan(re.sub(r"^\[[a-zA-Z!]+\]", "", body), True) + "\n\n")
                elif not env or env in ("equation", "equation*", "displaymath", "math", "align", "align*"):
                    if env in ("align", "align*"):
                        body = r"\begin{aligned}" + body + r"\end{aligned}"
                    if not safe_math(body):
                        out.append(raw(s[m.start():i], "Math outside the supported subset"))
                        continue
                    out.append("$" + body + "$" if token in ("$", r"\(") or env == "math"
                               else "\n\n$$\n" + body.strip() + "\n$$\n\n")
                else:
                    out.append(raw(s[m.start():i], env))
            elif "{" not in token and cmd not in (r"\maketitle", r"\printbibliography") and len(token) != 2:
                out.append(raw(token, "Unsupported command " + cmd[:40]))
            elif cmd in (r"\title", r"\section", r"\subsection", r"\subsubsection"):
                out.append("\n\n" + "#" * (1 if cmd == r"\title" else 2 + cmd.count("sub")) + " " + arg + "\n\n")
            elif cmd in (r"\author", r"\caption"):
                out.append("\n\n" + arg + "\n\n")
            elif cmd.startswith(r"\cite") and arg:
                keys = [x.strip() for x in arg.split(",")]
                if all(k in refs for k in keys) and "[" not in token:
                    out.append("[" + "; ".join("@"+k for k in keys) + "]")
                else:
                    out.append(raw(token, "Unresolved or annotated citation"))
            elif cmd == r"\includegraphics":
                out.append(figure(m))
            elif cmd in (r"\documentclass", r"\usepackage", r"\maketitle", r"\bibliographystyle",
                         r"\printbibliography") or (refs and cmd in (r"\bibliography", r"\addbibresource")):
                continue
            elif len(token) == 2 and token[1] in "%&#_":
                out.append(token[1])
            else:
                out.append(raw(token, "Unsupported command " + token.split("{")[0][:40]))
        return "".join(out) + s[i:]

    pre, _, rest = expand(main[0]).partition(r"\begin{document}")
    body, close, tail = rest.partition(r"\end{document}")
    if not close:
        raise ValueError
    text = scan(pre + "\n" + body).strip() + "\n"
    if tail.strip():
        text += raw(tail, "Text after document")
    if not text.strip():
        raise ValueError
    if any(k not in visited and not k.endswith(".bib") and v not in assets.values() for k, v in files.items()):
        notes.append("Only linked PNG, JPEG and PDF figures are copied. Check the original ZIP for other files.")
    return text, bib, assets, list(dict.fromkeys(notes))


def escape(s):
    special = {"\\": r"\textbackslash{}", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}"}
    return "".join(special.get(c, "\\" + c if c in "#%&_{}$" else c if " " <= c <= "~" or c == "\n"
                               else f"[U+{ord(c):04X}]") for c in s)


MATH = set("""alpha beta gamma delta epsilon theta lambda mu nu pi xi rho sigma tau phi chi psi omega
Gamma Delta Theta Lambda Pi Sigma Phi Psi Omega frac sqrt sum prod int infty lim sin cos tan log exp
cdot times pm le leq ge geq neq approx to rightarrow partial nabla sim in subset forall exists
mathbb mathrm mathbf mathcal text hat bar vec overline quad qquad dots ldots cdots""".split())


def safe_math(s):
    aligned = s.startswith(r"\begin{aligned}") and s.endswith(r"\end{aligned}")
    if aligned:
        s = s[15:-13].replace(r"\\", " ").replace("&", " ")
    if "^^" in s or re.search(r"[^a-zA-Z0-9 \n{}+*/=.,:()\[\]^_<>|!'\\-]", s):
        return False
    depth = 0
    for c in s:
        depth += (c == "{") - (c == "}")
        if not 0 <= depth <= 48:
            return False
    return depth == 0 and all(k in MATH for k in re.findall(r"\\([A-Za-z]*)", s))


def export(text, bib="", assets=None):
    """Emit only generated commands, escaped prose and restricted math."""
    assets = assets or {}
    refs = references(bib)
    lines = [r"\documentclass{article}", r"\usepackage{amsmath,amssymb,graphicx}", r"\begin{document}"]
    cited = {}
    title = False
    fence = None
    display = None

    def inline(m):
        if m[1]:
            return m[0] if safe_math(m[1]) else escape(m[0])
        keys = re.findall("@(" + KEY + ")", m[0])
        if not all(k in refs for k in keys):
            return escape(m[0])
        return r"\cite{" + ",".join(cited.setdefault(k, f"r{len(cited)+1}") for k in keys) + "}"

    def prose(s):
        i, result = 0, []
        for m in re.finditer(r"\$([^$\n]+)\$|\[@" + KEY + r"(?:;\s*@" + KEY + r")*\]", s):
            result.extend((escape(s[i:m.start()]), inline(m)))
            i = m.end()
        return "".join(result) + escape(s[i:])

    for line in text.splitlines():
        if fence:
            if line.strip() == fence:
                fence = None
        elif display is not None:
            if line.strip() == "$$":
                value = "\n".join(display).strip()
                lines.append(r"\[" + value + r"\]" if safe_math(value) else escape(value))
                display = None
            else:
                display.append(line)
        elif line.strip() == "$$":
            display = []
        elif m := re.match(r"^(`{3,}|~{3,})", line):
            fence = m[1]
            lines.append(r"\par\emph{Source block preserved in paper.md.}\par")
        elif m := re.fullmatch(r"!(?:\[([^\]]*)\])\((" + IMAGE + r")\)", line):
            if m[2] in assets:
                lines.append(r"\par\includegraphics[width=.8\linewidth,height=.7\textheight,keepaspectratio]{" + m[2] + r"}\par")
            lines.append(escape(m[1]))
        elif m := re.match(r"^(#{1,4}) (.*)", line):
            command = ("title", "section", "subsection", "subsubsection")[len(m[1])-1]
            if command == "title" and title:
                command = "section"
            lines.append("\\" + command + "{" + prose(m[2]) + "}")
            if command == "title":
                title = True
                lines.append(r"\author{}\date{}\maketitle")
        else:
            lines.append(prose(line))
    if display is not None:
        lines.append(escape("\n".join(display)))
    if cited:
        lines.append(r"\begin{thebibliography}{99}")
        for key, label in cited.items():
            lines.append(r"\bibitem{" + label + "} " + escape(refs[key]))
        lines.append(r"\end{thebibliography}")
    lines.append(r"\end{document}")
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("main.tex", "\n".join(lines))
        z.writestr("paper.md", text)
        z.writestr("references.bib", bib)
        for name, value in assets.items():
            if re.fullmatch(IMAGE, name):
                z.writestr(name, value)
    return result.getvalue()
