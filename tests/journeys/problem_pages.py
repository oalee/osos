"""Generate public HTML separately. The build and editor each import a different proposals.py."""
from collections import defaultdict
import json
from pathlib import Path
import sys
from unittest.mock import patch

INDEX = "/en/problems/"
TOPIC = INDEX + "science-hard-to-check/"
DETAIL = INDEX + "results-that-do-not-replicate/"


def build():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import test_browse_previews as browse
    problems, items = browse.problems, browse.items_index
    collect = items.collect
    details = {}

    def capture(*args):
        rows, data = collect(*args)
        details.update(data)
        return rows, data

    with patch.object(items, "collect", capture), patch.object(items, "dates", return_value=defaultdict(list)):
        outputs, _, files = browse.fixture()
    docs = [d for _, d in problems.problems()]
    projects = browse.project_pages.build_rows()[0]
    tree = problems.Tree(docs, projects)
    graph = problems.graph()

    def source(url):
        record = tree.by_id[url.split("/")[-2]]
        return problems.page(record, *graph, projects, docs, "en", tree, organized=True)

    row = next(r for r in files["items"] if r["url"] == DETAIL)
    assert all(r["url"] != TOPIC for r in files["items"])
    with patch.object(items, "write"):
        detail = items.item_page(Path("/fixture"), row, details[DETAIL], "en", source(DETAIL))
    return {INDEX: outputs[INDEX], TOPIC: source(TOPIC), DETAIL: detail}, row


if __name__ == "__main__":
    print(json.dumps(build(), default=str))
