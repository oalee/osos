"""The discussion trails hold public words only (tools/discussions.py). Run: python3 tests/test_discussions.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import discussions as D

DATA = D.Trail().build()


def test_pending_steps_carry_no_words():
    for d in DATA["discussions"]:
        for s in d["steps"]:
            if s["consent"] != "public":
                assert not any(k in s for k in ("quote", "text", "said_in_full")), (d["id"], s["n"])
                assert s["source"]["kind"] == "private-chat"


def test_check_catches_private_words_and_unknown_quotes():
    assert D.check(DATA) == []
    bad = {"discussions": [{"id": "x/I-000", "steps": [
        {"n": 1, "consent": "pending", "quote": "words from a private conversation"},
        {"n": 2, "consent": "public", "quote": "zxqv words that are in no public file of this repository qvxz"}]}]}
    assert len(D.check(bad)) == 2


def test_quote_match():
    said = "like i can imagine cscientific progress, and u can see when humanity has new arguments and critisim"
    assert D.match("u can see when humanity has new arguments", said) == "exact"
    assert D.match("you can see when humanity has new arguments and criticism", said) == "edited"
    assert D.match("a public ledger of every payment made by the fiscal host", said) == "differs"


def test_steps_are_in_time_order_and_staged():
    for d in DATA["discussions"]:
        days = [s["at"][:10] for s in d["steps"]]
        assert days == sorted(days), d["id"]
        assert all(s["stage"] in D.STAGES for s in d["steps"])
        assert sum(d["stages"].values()) == len(d["steps"])


def test_hidden_records_are_left_out():
    hidden = set(D.load("site/map/ideas.yml").get("hidden") or [])
    text = D.dump(DATA)
    assert not any(h in text for h in hidden)


def test_file_is_up_to_date():
    assert D.read(D.OUT) == D.dump(DATA), "run tools/discussions.py"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
