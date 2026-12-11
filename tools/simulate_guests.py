#!/usr/bin/env python3
"""DEV ONLY. Simulate several guest readers on a problem page, for the author's review (decision A-018: "simulate user
creation with guest users for now, random name"). The public /say is NOT switched on; this writes into the LOCAL queue only
(the same file and lock as say/server.py), every entry marked "simulated": true.

    python3 tools/simulate_guests.py [--problem truth-about-iran-online] [--guests 6] [--seed 7]
    python3 tools/simulate_guests.py --clear         remove every simulated entry from the queue

Each guest gets a random pseudonym (Adjective-Animal-NNN) that is not tied to a person. Messages are generic test text, not
claims. In the dashboard they show a SIMULATED pill; approved ones go to site/messages/problems/*.sim.yml, which the build
shows only with OSOS_SIMULATED=1 (never in a published build) and labels "simulated".
"""
import argparse, json, os, random, sys
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from say import server as say   # noqa: E402  (say/ is a plain folder; the module is say/server.py)

ADJ = ["Quiet", "Amber", "Swift", "Gentle", "Brave", "Silver", "Curious", "Calm", "Bright", "Patient"]
ANI = ["Heron", "Fox", "Lynx", "Otter", "Falcon", "Panda", "Wren", "Ibex", "Gecko", "Finch"]
VIEWS = [
    "[test] I also could not tell which accounts were real. A short list of how to check one would help me.",
    "[test] The labels matter more to me than the groups. Who would the labellers be, and how are they protected?",
    "[test] I would read the answer if it came with plain reasons, not only one of the four words.",
    "[test] Please say how people in Iran can take part without giving their name.",
    "[test] I do not think labelling alone fixes it, but it is a first step I can check.",
]
BUILD = ["[test] I can read Persian and could label a few tweets a week.", "[test] I can check the agreement numbers once they exist."]
RAISE = [("[test] I cannot tell if a video is old", "[test] Videos from earlier protests are shared as if they were new, and I cannot check the date.")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--problem", default="truth-about-iran-online")
    ap.add_argument("--guests", type=int, default=6)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--pending", default=say.PENDING)
    ap.add_argument("--clear", action="store_true")
    a = ap.parse_args()
    say.PENDING = a.pending
    if a.clear:
        lock = open(a.pending + ".lock", "a"); say.fcntl.flock(lock, say.fcntl.LOCK_EX)
        rows = [json.loads(l) for l in open(a.pending, encoding="utf-8") if l.strip()]
        keep = [r for r in rows if not r.get("simulated")]
        with open(a.pending, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep))
        print("removed %d simulated entries" % (len(rows) - len(keep)))
        return
    r = random.Random(a.seed)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    n = 0
    def put(**k):
        nonlocal n
        m = {"id": os.urandom(6).hex(), "time": now, "project": "problems", "simulated": True, **k}
        if say.store(m): n += 1
    for g in range(a.guests):
        who = "%s-%s-%03d (simulated guest)" % (r.choice(ADJ), r.choice(ANI), r.randrange(1000))
        put(part=a.problem, kind="metoo", text="", name=who)
        if g % 2 == 0:
            put(part=a.problem, kind="view", text=r.choice(VIEWS), name=who)
        if g % 3 == 1:
            put(part=a.problem, kind="buildon", target="wlf-labelling", text=r.choice(BUILD), name=who)
    t, x = RAISE[0]
    put(part="new", kind="newproblem", title=t, text=x, name="%s-%s-%03d (simulated guest)" % (r.choice(ADJ), r.choice(ANI), r.randrange(1000)))
    print("queued %d simulated messages in %s" % (n, a.pending))


if __name__ == "__main__":
    main()
