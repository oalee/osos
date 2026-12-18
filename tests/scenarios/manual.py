"""Run an ephemeral editor for two people on this computer. Print no links."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pw_collab_journey as journey


def issue(f, origin, path):
    import invite
    invite.BASE = origin
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
        for name, role in [("Mira Halloway", "reviewer"), ("Linden Dunmore", "reviewer"),
                           ("Ola Owner", "author"), ("Ari Writer", "author")]:
            _, key = invite.auth.create(name, role, ["Open science paper"], f.fid)
            invite.write_link(out, name + " (" + role + ")", key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(journey.ROOT):
        parser.error("Use a new private file outside this checkout.")
    with tempfile.TemporaryDirectory() as work:
        slug = "open-science-civic-tech"
        f = journey.Fixture(Path(work), label="Open science paper", slug=slug, doc=slug + "-paper.md")

        def wait(origin):
            issue(f, origin, args.out)
            input("Scratch editor ready. Open the private file. Press Enter here to finish.\n")

        journey.serve(f, wait)


if __name__ == "__main__":
    main()
