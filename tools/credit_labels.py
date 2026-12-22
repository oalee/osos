"""Public bylines. Labels come from the trusted profile, never from AI assistance on a text."""


from functools import lru_cache
from pathlib import Path
import re

import yaml


def is_test(profile):
    """Recognize exported platform flags and legacy role-only profiles."""
    return bool(profile.get("test") or profile.get("test_account")
                or "test account" in (profile.get("role") or "").casefold())


def byline(profile, name=None, *, plain=False):
    name = name or profile.get("display_name")
    if not name:
        return name
    if profile.get("ai"):
        return "AI agent · " + name
    if profile.get("listed") is False and not is_test(profile):
        return "a contributor"
    if is_test(profile):
        return ("TEST " if plain else "Test account · ") + name
    return name


def human_readable(credit, label="Test account"):
    return label + " · " + credit[5:] if credit.startswith("TEST ") else credit


@lru_cache(maxsize=1)
def test_identities():
    """Build-time lookup for legacy credits that lack a profile flag."""
    values = set()
    for path in (Path(__file__).resolve().parents[1] / "site/people").rglob("*.yml"):
        profile = yaml.safe_load(path.read_text())
        if is_test(profile):
            values.update([path.stem.casefold(), profile["display_name"].casefold()])
    return frozenset(values)


def public_subject(subject):
    for value in test_identities():
        subject = re.sub(r"(?<!\w)" + re.escape(value) + r"(?!\w)", "…", subject, flags=re.I)
    return subject


def test_credit(row):
    return is_test(row) or any((row.get(field) or "").casefold() in test_identities()
                               for field in ("pen", "profile"))
