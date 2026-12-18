"""Offline account, sign-out, review isolation and cleanup checks in throwaway storage."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
from unittest.mock import patch

import pw_collab_journey as journey


def check(work):
    f = journey.Fixture(work, label="Open science paper", slug="open-science-civic-tech",
                        doc="open-science-civic-tech-paper.md", reports=True)
    import auth, accounts, testusers as users, comments, server, proposals
    import yaml
    users.PEOPLE = work / "people"
    users.PEOPLE.mkdir()
    template = "linden-dunmore.yml"
    (users.PEOPLE / template).write_bytes((journey.ROOT / "site/people" / template).read_bytes())
    users.create(2)
    assert len(users.reviewers()) == 2
    for p in users.PEOPLE.glob("*.yml"):
        profile = yaml.safe_load(p.read_text())
        assert profile["id"] == p.stem and "test account" in profile["role"]
    s, fid = f.store, f.fid

    def sign(name):
        uid, key = auth.create(name, "reviewer", [users.LABEL], fid)
        return auth.redeem(key)

    rev, session = sign("Mira Halloway")
    other, keep = sign("Other Reviewer")
    assert auth.test_account(rev) and not auth.test_account(other)
    assert not auth.test_account(dict(rev, role="author"))
    assert not auth.test_account(dict(rev, roots=["*"]))
    output = work / "private"
    log = io.StringIO()
    with redirect_stdout(log):
        users.links(output)
    assert not log.getvalue() and output.stat().st_mode & 0o777 == 0o600
    assert not auth.user_for_cookie(session) and auth.user_for_cookie(keep)
    try:
        users.links(output)
        assert False
    except FileExistsError:
        pass
    auth.sign_out(keep)
    assert not auth.user_for_cookie(keep)
    for user in [rev, other]:
        comments.request(s, user, dict(id=fid, action="create", kind="error", text="Check width",
                         paragraph=comments.paragraphs(journey.TEXT)[0]["id"]), True, server.Api)
        s.reports.submit(user["name"], slug=users.SLUG, lang="en", anchor="p-abstract-1",
                         version=1, problem="Check depth", test_account=auth.test_account(user))
    marked = journey.TEXT.replace("bridge", "{==bridge==}{>>c12345<<}")
    s.save(fid, marked, s.read(fid, user=rev)["version"], journey.TEXT, rev)
    s.thread_action(fid, rev, dict(action="new", type="error", quote="bridge",
                                  tid="c12345", text="Check bridge."))
    copy = s.copy_start(rev)
    doc = s.read(copy["start"], user=rev)
    s.save(copy["start"], doc["text"].replace("Water", "{++Here ++}Water"), doc["version"], None, rev)
    status = s.copy_status(rev, copy["copy"])
    s.send_change(rev, dict(copy=copy["copy"], fingerprint=status["fingerprint"],
                            summary="Where", claims=[dict(statement="Water flows here", evidence="source",
                            source="Field notes", paragraphs=status["outstanding"])], ai=False))
    assert all(t["test_account"] for t in s.thread_list(fid))
    users.cleanup(s.cfg)
    assert len(s.reports.waiting()) == 2 and proposals.load(s.review_dir)
    assert all(t["status"] == "open" for t in s.thread_list(fid))
    users.cleanup(s.cfg, True)
    assert not proposals.load(s.review_dir) and len(s.reports.waiting()) == 1
    assert all(t["status"] != "open" for t in s.thread_list(fid))
    assert s.read(fid, user=rev)["text"] == f.path.read_text() == journey.TEXT
    rows = comments.request(s, other, dict(id=fid), False, server.Api)["threads"]
    assert {t["author"]: t["state"] for t in rows} == {rev["name"]: "resolved", other["name"]: "open"}
    with redirect_stdout(io.StringIO()) as log:
        users.cleanup(s.cfg, True)
    assert not log.getvalue()
    target = work / "accounts.db"
    accounts.migrate(auth.USERS, target)
    with patch.object(accounts, "DB", str(target)):
        _, cookie = sign("Linden Dunmore")
        assert auth.user_for_cookie(cookie)
        users.links(work / "replacement")
        assert not auth.user_for_cookie(cookie)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
    print("PASS test users")
