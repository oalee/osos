"""Existing English writing switches and the handoff to private record proposals."""
from datetime import date
import json

import yaml

if __package__:
    from . import notes
else:
    import notes

LABELS = {"problem": "Raise a problem", "idea": "Suggest an idea", "question": "Ask a question"}
QUESTIONS = notes.ROOT / "site/reader-questions.yml"


def address(kind):
    return "/account/records/?raise=" + kind


def kinds(cfg, say):
    """The FAQ switch is the English question gate. The 'ask' note is Farsi only."""
    if cfg.get("features", {}).get("record_proposals") is not True:
        return set()
    try:
        settings = notes.settings(say.CHIPIN)
        until = settings.get("paused_until")
        if until and date.fromisoformat(str(until)) > date.today():
            return set()
        pauses = notes.meter.pauses(settings)
        allowed = say.open_kinds() & {"idea", "problem"}
        if "ask" not in pauses and yaml.safe_load(QUESTIONS.read_text()).get("ask_enabled") is True:
            allowed.add("question")
        return allowed
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError):
        return set()


def handoff(handler, kind):
    """Do not enqueue an unplaced record through the old JSON writer."""
    try:
        cfg = json.loads(notes.EDITOR.read_text())
        if cfg["features"].get("record_proposals") is not True:
            return False
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        handler.send(503, {"error": "Please keep your draft."})
        return True
    handler.send(409, {"error": "Choose where this belongs before sending.", "url": address(kind)})
    return True
