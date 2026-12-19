"""Public bylines. Labels come from the trusted profile, never from AI assistance on a text."""


def byline(profile, name=None, *, plain=False):
    name = name or profile.get("display_name")
    if not name:
        return name
    if profile.get("ai"):
        return "AI agent · " + name
    if profile.get("test") or "test account" in (profile.get("role") or "").lower():
        return ("TEST " if plain else "Test account · ") + name
    return name


def human_readable(credit, label="Test account"):
    return label + " · " + credit[5:] if credit.startswith("TEST ") else credit
