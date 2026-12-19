"""Offline copy, form and local time checks. See linden_browser.py for the touch journey."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

editor = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(editor))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.environ.update(OSOS_EDITOR_USERS=str(root / "users.json"), OSOS_PRIVACY_LISTS=os.devnull)
    import server
    import proposals

    repo = root / "paper"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "a.md").write_text("One paragraph.\n")
    subprocess.run(["git", "add", "a.md"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=Author", "-c", "user.email=a@example.org",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Example"], cwd=repo, check=True)
    store = server.Store({"roots": [{"label": "Paper", "path": str(repo)}], "review_dir": str(root / "review")})
    space = dict(kind="paper", label="Paper", main=repo, path=repo, slug="example", docs=["a.md"], doc="a.md")
    store.proposals = dict(spaces={"Paper": space}, dir=root / "copies")
    user = dict(role="reviewer", guest=False, id="reader", name="Dana Reviewer", roots=["Paper"])
    with patch.object(proposals, "mirror_sync"), patch.object(server.pseudonym, "get", side_effect=AssertionError):
        result = store.copy_start(user)
        assert result["copy"] == "Copy by Dana Reviewer"
        assert store.read(result["start"], user=user)["me_name"] == user["name"]
        assert store.copy_start(user)["copy"] == result["copy"]
    form = proposals.check_form(dict(summary="Typo", wording_only=True, affects=["wording"], claims=[]),
                                ["a"], lambda _: False)
    assert form["wording_only"] and form["affects"] == ["wording"]

for paper in ("docs/drafts/paper-open-science-civic-tech.md",
              "site/projects/open-science-civic-tech/open-science-civic-tech-paper.md"):
    assert "<n> invited reviewers" not in (editor.parent / paper).read_text()

js = (editor / "src/main.js").read_text()
clock = js[js.index("const localTime ="):js.index("const initials =")]
subprocess.run([os.environ.get("NODE", "node"), "-e", "const lang = 'en';\n" + clock + """
const assert = require('node:assert/strict');
const t = fmtDate('2026-12-18T20:12:00+01:00');
assert.match(t, /2:12 PM EST/);
assert.equal(t, fmtDate('2026-12-18T19:12:00+0000'));
assert.equal(t, fmtDate(Date.parse('2026-12-18T19:12:00Z')));
assert.match(fmtShort('2026-07-18T19:12:00Z'), /3:12 PM EDT/);
"""], env=dict(os.environ, TZ="America/New_York", LANG="en_US.UTF-8"), check=True)
print("LINDEN-FIX passed")
