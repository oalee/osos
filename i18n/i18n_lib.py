"""MyST page <-> gettext PO helpers around po4a (text/markdown module).

po4a understands Markdown and MyST fenced directives (:::{name}) but leaves
directive arguments (tab-item titles, admonition titles) and directive options
(:alt:) untranslatable, and treats a table as one segment. So pages are
*lifted* before extraction and *restored* after translation:

  pre()   directive title/alt  -> own paragraph after an HTML-comment marker
          directive options    -> stashed, header gets an @@n@@ id
          table rows           -> one paragraph each between <!--tbl:n--> markers
  post()  puts it all back exactly as it was, with translated text.
"""
import re

LIFT_TITLE = {"tab-item", "card", "dropdown", "admonition", "note", "tip", "warning", "important",
              "caution", "seealso", "attention", "danger", "error", "hint"}
DIR = re.compile(r"^(:{3,}|`{3,})\s*\{([\w:-]+)\}[ \t]*(.*?)[ \t]*$")
CODE_DIRS = {"code-cell", "code-block", "code", "sourcecode", "math", "raw", "mermaid", "embed"}  # bodies are not prose
OPT = re.compile(r"^:([\w-]+):(?:[ \t]+(.*))?$")
CODE = re.compile(r"^\s*(`{3,}|~{3,})")


def split_frontmatter(text):
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[: end + 5], text[end + 5:]
    return "", text


def pre(text):
    fm, body = split_frontmatter(text)
    lines = body.split("\n")
    out, stash, tables, stack = [], {}, {}, []
    n = 0
    code = None
    i = 0
    while i < len(lines):
        l = lines[i]
        if code is None:
            m = re.match(r"^(:{3,}|`{3,})\s*$", l)
            if m and stack and stack[-1][1][0] == m.group(1)[0]:
                k, fence = stack.pop()
                if len(m.group(1)) != len(fence):
                    raise ValueError("fence length mismatch at line %d: %r closes %r" % (i + 1, l, fence))
                out += ["", "<!--/dir-->", ""]
                i += 1
                continue
        m = CODE.match(l)
        dm = DIR.match(l)
        if m and dm and dm.group(1)[0] == "`" and dm.group(2) not in CODE_DIRS and code is None:
            m = None                      # prose directive written with backticks: handled below like :::
        if m:
            if code is None:
                code = m.group(1)[0] * 3
            elif l.strip().startswith(code):
                code = None
            out.append(l); i += 1; continue
        if code:
            out.append(l); i += 1; continue
        m = DIR.match(l)
        if m and not (m.group(1)[0] == "`" and m.group(2) in CODE_DIRS):
            fence, name, arg = m.groups()
            opts, j = [], i + 1
            while j < len(lines) and OPT.match(lines[j]):
                opts.append(lines[j]); j += 1
            lift_title = name in LIFT_TITLE and arg
            alt, keep = None, []
            for o in opts:
                k, v = OPT.match(o).groups()
                if k == "alt" and v:
                    alt = v
                else:
                    keep.append(o)
            n += 1
            stash[n] = dict(fence=fence, name=name, arg="" if lift_title else arg, opts=keep)
            stack.append((n, fence))
            out += ["", "<!--dir-->", ""]
            if lift_title:
                out += ["<!--lift:title-->", "", arg, ""]
            if alt:
                out += ["<!--lift:alt-->", "", alt, ""]
            i = j
            continue
        if l.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = lines[i:j]
            if len(rows) >= 2 and re.match(r"^\|[\s:|-]+\|?\s*$", rows[1]):
                n += 1
                tables[n] = rows[1]
                out += ["<!--tbl-->", ""]
                for r in rows[:1] + rows[2:]:
                    out += [r, ""]
                out += ["<!--/tbl-->"]
            else:
                out += rows
            i = j
            continue
        out.append(l); i += 1
    if stack:
        raise ValueError("unclosed directive fence(s): %s" % [f for _, f in stack])
    return fm + re.sub(r"\n{3,}", "\n\n", "\n".join(out)), stash, tables


def post(text, stash, tables):
    """Markers are identical in every segment, so they match by order; the stash holds the originals."""
    opened, tbl_i, stack = iter(sorted(stash)), iter(sorted(tables)), []

    def sub(m):
        if m.group("close"):
            return "\n" + stash[stack.pop()]["fence"] + "\n\n"
        n = next(opened)
        s = stash[n]
        stack.append(n)
        arg = (m.group("title") or "").strip() or s["arg"]
        head = "%s{%s}%s" % (s["fence"], s["name"], (" " + arg) if arg else "")
        extra = list(s["opts"])
        if m.group("alt"):
            extra.insert(0, ":alt: " + m.group("alt").strip())
        return "\n\n" + "\n".join([head] + extra) + "\n"
    text = re.sub(r"\n*(?:(?P<close><!--/dir-->)|<!--dir-->)\n*"
                  r"(?:<!--lift:title-->\n+(?P<title>.+?)\n+)?(?:<!--lift:alt-->\n+(?P<alt>.+?)\n+)?", sub, text)

    def tbl(m):
        rows = [r.strip() for r in re.split(r"\n\s*\n", m.group(1).strip())]
        rows.insert(1, tables[next(tbl_i)])
        return "\n".join(rows)
    text = re.sub(r"<!--tbl-->\s*\n(.*?)\n\s*<!--/tbl-->", tbl, text, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text)


def link_targets(s):
    """Sorted list of things that must survive translation unchanged."""
    items = re.findall(r"\]\(([^)\s]+)", s)
    items += re.findall(r"\[@[^\]]+\]", s) + re.findall(r"\{[a-z:]+\}`[^`]*`", s)
    items += re.findall(r"(?<!\\)\$[^$\n]+(?<!\\)\$", s) + re.findall(r"https?://[^\s)>\]]+", s)
    return sorted(items)


def is_trivial(msgid):
    """True when a segment has no translatable words (markup, URLs, comments only)."""
    s = re.sub(r"<!--.*?-->", "", msgid, flags=re.S)
    s = re.sub(r"\]\([^)]*\)", "]", s)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"(?<!\\)\$[^$]*(?<!\\)\$", "", s)
    s = re.sub(r"`[^`]*`", "", s)
    return not re.search(r"[^\W\d_]{2}", s)
