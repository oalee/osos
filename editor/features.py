"""Minimal fallback until the C2 switch registry is integrated."""
def enabled(config, name):
    return config.get("features", {}).get(name) is True


def identity(user):
    """Same surface as P0A, which replaces this fallback."""
    from types import SimpleNamespace
    roles = user.get("roles", dict.fromkeys(user.get("roots", []), user.get("role")))
    flags = user.get("flags") or {}
    return SimpleNamespace(id=user.get("id"), display_name=user.get("display_name") or user.get("name"),
                           role=lambda label: roles.get(label, roles.get("*")),
                           ai=user.get("ai") or flags.get("ai") or user.get("role") in ("ai", "agent"))
