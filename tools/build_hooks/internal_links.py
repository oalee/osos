"""Check static language routes in the finished build, including alternate links."""
from html.parser import HTMLParser
import posixpath
from urllib.parse import unquote, urlsplit

from versions_lib import SITE_URL


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "href" and value:
                self.hrefs.add(value.strip())


def missing_links(root):
    host = urlsplit(SITE_URL).netloc.lower()
    checked = set()
    missing = {}
    for page in root.rglob("*"):
        if page.suffix.lower() not in (".html", ".htm") or not page.is_file():
            continue
        source = "/" + page.relative_to(root).as_posix()
        links = Links()
        links.feed(page.read_text(encoding="utf-8"))
        links.close()
        for href in links.hrefs:
            link = urlsplit(href)
            if link.scheme not in ("", "http", "https") or (link.netloc and link.netloc.lower() != host):
                continue
            if not link.path:
                continue
            raw = unquote(link.path)
            path = posixpath.normpath(posixpath.join(posixpath.dirname(source), raw))
            if raw.endswith("/"):
                path += "/"
            # Editor endpoints /edit/ and /account/ are outside both static
            # language trees. No exceptions within either language.
            if not path.startswith(("/en/", "/fa/")) or path in checked:
                continue
            checked.add(path)
            target = root / path.lstrip("/")
            if path.endswith("/") or target.is_dir():
                target /= "index.html"
            if not target.is_file():
                missing[path] = source
    return missing


def check_build(root):
    missing = missing_links(root)
    print(f"Internal links: {len(missing)} missing targets")
    for path, source in sorted(missing.items()):
        print(f"{path} <- {source}")
    return int(bool(missing))
