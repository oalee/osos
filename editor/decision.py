"""One ordered decision specification for account forms and the paper editor."""
from html import escape
import json
from pathlib import Path

SPEC = json.loads(Path(__file__).with_suffix(".json").read_text())


def statuses(t):
    return {key: t(word) for key, word in SPEC["status"].items()}


def reason(t, limit=600):
    return (f'<label>{t(SPEC["reason"])}'
            f'<textarea name="reason" dir="auto" maxlength="{limit}" required></textarea></label>')


def form(t, render, fields="", *, context="", limit=600, name="op", values=None):
    """The caller supplies scoped hidden fields, CSRF wrapper and permitted operations."""
    values = SPEC["choices"].keys() if values is None else values
    options = ""
    for key, word in SPEC["choices"].items():
        if key in values:
            value = values[key] if isinstance(values, dict) else key
            options += f'<option value="{escape(value)}">{t(word)}</option>'
    label = t(SPEC["label"])
    if context:
        label += ' · <bdi>' + escape(context) + '</bdi>'
    controls = (f'<label>{label}<select name="{name}" required>'
                f'<option value="">{t(SPEC["prompt"])}</option>{options}</select></label>')
    return render(fields + controls + reason(t, limit), t(SPEC["save"]))
