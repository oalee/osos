#!/usr/bin/env python3
"""Copy the author's pick for O-017 (dev/options.yml, current.option) into video/fa-voice.yml `pick`. 'none' or an unknown option changes nothing."""
import re, sys, yaml, pathlib
R = pathlib.Path(__file__).resolve().parent
items = yaml.safe_load((R.parent / "dev/options.yml").read_text(encoding="utf-8")) or []
cur = next(((i.get("current") or {}).get("option") for i in items if i.get("id") == "O-017"), None)
cfg = yaml.safe_load((R / "fa-voice.yml").read_text(encoding="utf-8"))
if cur in cfg["voices"] and cur != cfg["pick"]:
    t = (R / "fa-voice.yml").read_text(encoding="utf-8")
    (R / "fa-voice.yml").write_text(re.sub(r"^pick:.*$", "pick: " + cur, t, count=1, flags=re.M), encoding="utf-8"); print("fa-voice.yml: pick =", cur)
