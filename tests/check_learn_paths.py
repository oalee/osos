"""Run after Learn and Papers with python3 tests/check_learn_paths.py DIST."""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup


def check(dist):
    keys = None
    checked = 0
    for lang, other in (("en", "fa"), ("fa", "en")):
        def page(sub):
            path = dist / lang / sub / "index.html"
            html = BeautifulSoup(path.read_text(), "html.parser")
            assert html.html["dir"] == ("rtl" if lang == "fa" else "ltr"), path
            twin = html.select_one(f'link[hreflang="{other}"]')
            assert twin and urlsplit(twin["href"]).path == f"/{other}/{sub}/", path
            return html

        index = page("video")
        assert index.select_one(f'.vp-item h2 a[href="/{lang}/video/osos-pilot-layman/"]')
        page("video/osos-pilot-layman")
        home = page("learn")
        panels = home.select("[data-topic]")
        ids = [p["data-topic"] for p in panels]
        assert keys is None or keys == ids
        keys = ids
        assert ids[0] == "what-open-science-is" and len(set(ids)) == len(ids)
        orders = json.loads(home.select_one(".lg-guide")["data-orders"])
        assert [orders[k][0] for k in ("new", "background", "expert")] == ["plain", "wiki", "paper"]
        for panel in panels:
            key = panel["data-topic"]
            target = key if key.startswith("wiki-") else "learn/" + key
            topic = page(target)
            assert len(topic.select(".lg-guide")) == 1, target
            own = topic.select_one("[data-topic]")
            assert own["data-topic"] == key
            assert len(own.select("li")) == 5 and not own.select(".lg-missing a")
            assert [a["href"] for a in own.select("ol a")] == [a["href"] for a in panel.select("ol a")]
            for a in panel.select("a"):
                url = urlsplit(a["href"])
                file = dist / url.path.strip("/") / "index.html"
                assert file.is_file(), file
                if url.fragment:
                    assert f'id="{url.fragment}"' in file.read_text(), a
                checked += 1
        for sub in ("wiki-open-science", "wiki-science", "wiki-propaganda", "wiki-computational-propaganda"):
            assert len(page(sub).select(".lg-guide li")) == 5
        assert page("wiki-open-science").select_one(f'a[href="/{lang}/papers/open-science-civic-tech/"]')
    print(f"{len(keys)} topics per language, {checked} links checked")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
