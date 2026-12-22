"""Small public projection of the contribution queue. No message or identity fields."""
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
from statistics import median

KINDS = ("idea", "problem", "answer", "wording", "error", "source", "unclear", "fault",
         "ask", "check", "support", "data", "resources", "mediated", "code", "comment", "feature", "topic", "offer", "challenge",
         "edit", "solution", "reason", "metoo", "proposal")
FIELDS = ("total", "waiting", "done", "ads", "names", "median")
ANSWERS = {"answered", "published", "accepted", "not-published", "returned"}


def today():
    return datetime.now(timezone.utc).date()


def measure(rows, outcomes, day):
    """Count pending contributions and dated answers, in whole calendar days."""
    waiting = sum(1 for row in rows
                  if (row.get("project") == "open" or
                      row.get("project") == "note" and row.get("private") is True)
                  and not row.get("test_account") and not row.get("returned")
                  and row.get("status", "sent") in ("sent", "seen", "review"))
    durations = []
    done = ads = names = answered = 0
    for row in outcomes:
        if row.get("state") not in ANSWERS or row.get("test_account"):
            continue
        end = date.fromisoformat(row["date"])
        if end > day:
            continue
        answered += 1
        if row.get("sent"):
            delay = (end - date.fromisoformat(row["sent"][:10])).days
            if delay >= 0:
                durations.append((end, delay))
        if (day - end).days < 30:
            done += 1
            if row["state"] == "not-published":
                ads += row.get("code") == "advertisement"
                names += row.get("code") == "names-a-person"
    durations.sort(key=lambda pair: pair[0])  # preserve ledger order within a day
    usual = median([n for _, n in durations[-20:]]) if durations else 0
    return dict(total=waiting + answered, waiting=waiting, done=done, ads=ads, names=names,
                median=int(usual) if usual == int(usual) else usual)


def numbers(counts):
    values = {k: counts[k] for k in FIELDS}
    for key, n in values.items():
        if type(n) is int and n >= 0:
            continue
        if key == "median" and type(n) is float and n >= 0 and n % 1 == 0.5:
            continue
        raise ValueError("Expected counts only")
    return values


def promise(config):
    days = config.get("answer_days", 0)
    if type(days) is not int or days <= 0:
        return 0
    counts = config.get("contribution_counts")
    return max(7, days, numbers(counts)["median"] if counts else 0)


def pauses(config, day=None):
    if config.get("contribution_meter") is not True:
        return {}
    day = day or today()
    result = {}
    for kind, raw in config.get("kind_pauses", {}).items():
        if kind not in KINDS:
            raise ValueError("Unknown contribution kind")
        until = date.fromisoformat(str(raw))
        if until > day:
            result[kind] = until.isoformat()
    return result


def snapshot(config):
    """Builders and forms consume only the same reviewed aggregate and dates."""
    path = os.environ.get("OSOS_CONTRIBUTION_METER")
    if config.get("contribution_meter") is True and path:
        data = json.loads(Path(path).read_text())
        if not isinstance(data, dict) or set(data) != {"counts", "pauses"}:
            raise ValueError("Invalid contribution snapshot")
        config = dict(config, contribution_counts=numbers(data["counts"]), kind_pauses=data["pauses"])
        pauses(config)
    return config
