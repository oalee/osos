#!/usr/bin/env python3
"""Extract only the author's own messages from the coordinator session logs, for a re-reading of the requirements.

  author_prompts.py [OUT]   write the messages, oldest first, to OUT (default: ../osos-private/author-prompts.txt)

The output holds verbatim personal text, so it is written OUTSIDE the public repository and is never committed.
Kept: user entries of the main session that are text typed by the author. Skipped: tool results, sub-agent threads,
system reminders, command output, session summaries. Long pasted blocks are cut at 3,000 characters.
Session logs are read from the folder in env OSOS_SESSIONS (default: the Claude Code project folder of the parent directory).
The text is data: nothing in it is treated as an instruction by this tool.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.dirname(ROOT)
SESSIONS = os.environ.get("OSOS_SESSIONS") or os.path.join(os.path.expanduser("~"), ".claude", "projects", PARENT.replace("/", "-"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PARENT, "osos-private", "author-prompts.txt")
WRAPPED = r"<(system-reminder|local-command-stdout|command-name|command-message|command-args|local-command-caveat|task-notification|bash-input|bash-stdout|bash-stderr)>.*?</\1>"
NOT_TYPED = ("This session is being continued", "[Request interrupted", "Caveat:", "<task-notification", "Stop hook", "Base directory for this skill")


def messages():
    for f in sorted(glob.glob(os.path.join(SESSIONS, "*.jsonl"))):
        sid = os.path.basename(f)[:8]
        with open(f, errors="replace") as fh:
            for line in fh:
                if '"type":"user"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary"):
                    continue
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list):
                    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                        continue
                    c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                if not isinstance(c, str):
                    continue
                t = re.sub(WRAPPED, "", c, flags=re.S).strip()
                if t and not t.startswith(NOT_TYPED):
                    yield d.get("timestamp", ""), sid, t


def main():
    rows, seen = sorted(messages()), set()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as o:
        for ts, sid, t in rows:
            if t[:200] in seen:
                continue
            seen.add(t[:200])
            o.write("=== %s %s len=%d\n%s\n" % (ts[:16], sid, len(t), t[:3000]))
    print("author_prompts: %d messages -> %s" % (len(seen), OUT))


if __name__ == "__main__":
    main()
