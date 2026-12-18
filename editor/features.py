"""Minimal fallback until the C2 switch registry is integrated."""
def enabled(config, name):
    return config.get("features", {}).get(name) is True
