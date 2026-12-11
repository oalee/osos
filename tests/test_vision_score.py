"""The vision metric cannot be raised without a real person (tools/vision_score.py). Run: python3 tests/test_vision_score.py"""
import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import vision_score as V

D = V.load("site/map/vision.yml")
TODAY = datetime.date.today()


def rows(_, rs):
    real = V.load
    V.load = lambda rel, default=None: {"rows": rs} if rel == "site/map/usage.yml" else real(rel, default)
    try:
        return V.read_usage(D, {n["id"] for n in D["needs"]}, TODAY)
    finally:
        V.load = real


def test_no_user_no_full_credit():
    r = V.score()
    assert r["overall"] <= r["highest_score_without_any_user"]
    assert all(n["credit"] <= D["credit"]["built"] for n in r["needs"] if not n["people"])


def test_author_agents_and_simulations_do_not_count(monkeypatch=None):
    ev = "docs/VISION.md"   # any committed file
    base = {"need": "N-28", "date": "2026-12-11", "evidence": ev}
    pseud = (V.load("data/profile.yml", {}) or {}).get("pseudonym") or "maintainer"
    used, refused = rows(monkeypatch, [dict(base, person=pseud), dict(base, person="claude-sonnet-5-5"), dict(base, person="test user"),
                                       dict(base, person="Brave Heron", simulated=True), dict(base, person="maintainer")])
    assert not used and len(refused) == 5


def test_evidence_must_be_committed_and_dates_sane(monkeypatch=None):
    used, refused = rows(monkeypatch, [
        {"need": "N-28", "person": "Brave Heron", "date": "2026-12-11", "evidence": "/etc/hostname"},
        {"need": "N-28", "person": "Brave Heron", "date": "2026-12-11", "evidence": "docs/no-such-file.md"},
        {"need": "N-28", "person": "Brave Heron", "date": "2999-01-01", "evidence": "docs/VISION.md"},
        {"need": "N-99", "person": "Brave Heron", "date": "2026-12-11", "evidence": "docs/VISION.md"}])
    assert not used and len(refused) == 4


def test_one_person_counts_once_per_need(monkeypatch=None):
    r = {"need": "N-28", "person": "Brave Heron", "date": "2026-12-11", "evidence": "docs/VISION.md"}
    used, refused = rows(monkeypatch, [r, dict(r), dict(r, person="brave heron")])
    assert used == {"N-28": {"brave heron"}} and len(refused) == 2


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
