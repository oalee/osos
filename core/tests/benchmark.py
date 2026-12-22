"""Measure the static path alone, or add --postgres for the isolated end-to-end run."""
import argparse
import http.client
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "core"
QUERIES = {
    "kind": dict(kind="idea"),
    "level": dict(kind="problem", level="world"),
    "part": dict(kind="idea", level="world", part="study-29000"),
    "late": dict(kind="question", after="study-25000"),
}


def measure(query, rounds, expected=None):
    answers = {}
    for name, args in QUERIES.items():
        answers[name] = query(args)
        assert answers[name]["rows"]
        if expected is not None:
            assert answers[name] == expected[name], name
        samples = []
        for _ in range(rounds):
            start = time.perf_counter_ns()
            answer = query(args)
            samples.append((time.perf_counter_ns() - start) / 1e6)
            assert answer == answers[name]
        print(f"{name} median {statistics.median(samples):.3f} ms "
              f"p95 {sorted(samples)[(95*rounds-1)//100]:.3f} ms", file=sys.stderr)
    return answers


def static(rounds):
    # Fresh interpreter. Exclude fixture generation and pipe transfer from timing.
    payload = sys.stdin.buffer.read()
    start = time.perf_counter_ns()
    rows = json.loads(payload)
    rows.sort(key=lambda r: r["id"])
    print(f"static {len(payload)} bytes, parse + sort {(time.perf_counter_ns()-start)/1e6:.2f} ms",
          file=sys.stderr)
    del payload

    def query(args):
        page = []
        for r in rows:
            if r["kind"] != args["kind"] or r["id"] <= args.get("after", ""):
                continue
            if (("level" in args and r["level"] != args["level"])
                    or ("part" in args and r["part"] != args["part"])):
                continue
            page.append({k: r[k] for k in ("id", "kind", "status", "level", "title", "summary")})
            if len(page) == 51:
                break
        return dict(rows=page[:50], next=page[49]["id"] if len(page) > 50 else None)

    print(json.dumps(measure(query, rounds)))
    print("static peak RSS", peak_rss("self"), file=sys.stderr)


def peak_rss(pid):
    # ru_maxrss may include the parent process before exec on Linux.
    return Path(f"/proc/{pid}/status").read_text().split("VmHWM:")[1].splitlines()[0].strip()


def dataset():
    sys.path.insert(0, str(ROOT / "tests"))
    from benchmark_scale_live import fixture
    for i, row in enumerate(fixture(30_000)):
        # Fixture lacks placement. Add deterministic levels and one direct parent per non-root.
        yield dict(row, id=f"study-{i:05}", status=row["state"],
                   level=("world", "open-science", "project")[i % 3],
                   part=f"study-{29000 + i % 1000}" if i < 29000 else None)


def convert(rows):
    items, links = [], []
    for r in rows:
        items.append(dict(id=r["id"], kind=r["kind"], status=r["status"], level=r["level"],
                          texts=[dict(lang="en", title=r["title"], summary=r["summary"])]))
        if r["part"]:
            links.append(dict(source=r["id"], target=r["part"], relation="part-of", state="recorded"))
    return dict(items=items, links=links, people=[], versions=[])


def postgres(rows, expected, rounds):
    from io import StringIO
    import secrets
    from v2_import import emit, snapshot

    def command(*args, **kw):
        return subprocess.check_output(args, text=True, **kw).strip()

    def sql(script):
        return command("docker", "exec", "-i", container, "psql", "-XqAt", "-U", "postgres",
                       "-v", "ON_ERROR_STOP=1", input=script)

    def load(data):
        out = StringIO()
        emit(data, out)
        sql(out.getvalue())

    env = dict(os.environ, SQLX_OFFLINE="true")
    for args in (["test"], ["build", "--release"]):
        subprocess.run(["cargo", *args], cwd=CORE, env=env, check=True)
    metadata = json.loads(command("cargo", "metadata", "--no-deps", "--format-version=1", cwd=CORE))
    binary = Path(metadata["target_directory"]) / "release/osos-core"
    password = secrets.token_hex(18)
    container = command("docker", "run", "--rm", "-d", "-e", "POSTGRES_PASSWORD",
                        "-p", "127.0.0.1::5432", "postgres:17",
                        env=dict(os.environ, POSTGRES_PASSWORD=secrets.token_hex(24)))
    try:
        for _ in range(120):
            if subprocess.run(["docker", "exec", container, "pg_isready", "-q",
                               "-h", "127.0.0.1", "-U", "postgres"]).returncode == 0:
                break
            time.sleep(.5)
        else:
            raise TimeoutError("Postgres startup")
        port = command("docker", "port", container, "5432/tcp").split(":")[-1]
        sql((CORE / "migrations/0001_core.sql").read_text())
        sql(f"CREATE ROLE preview LOGIN PASSWORD '{password}' IN ROLE osos_v2_reader;")
        data = snapshot()
        load(data)
        load(data)
        n = len(data["items"])
        assert sql("SELECT (SELECT count(*) FROM v2.revision),count(*) FROM v2.event;") == f"{n}|{n}"
        # A change and a revert each produce one new revision, even on retry.
        card = next(row for row in data["items"] if row["id"] == "osos/I-003")
        title = card["texts"][0]["title"]
        for delta, new_title in enumerate((title + " (test)", title), 1):
            card["texts"][0]["title"] = new_title
            load(data)
            load(data)
            assert sql("SELECT (SELECT count(*) FROM v2.revision),count(*) FROM v2.event;") == (
                f"{n+delta}|{n+delta}")
        sql((CORE / "tests/invariants.sql").read_text())
        url = f"postgres://preview:{password}@127.0.0.1:{port}/postgres"
        server = subprocess.Popen([binary], stdout=subprocess.PIPE, text=True,
                                  env=dict(env, V2_DATABASE_URL=url, V2_PORT="0"))
        try:
            address = server.stdout.readline().strip()
            assert address.startswith("127.0.0.1:")
            client = http.client.HTTPConnection(address, timeout=10)

            def get(path, status=200):
                client.request("GET", "/v2/" + path)
                res = client.getresponse()
                body = res.read()
                assert res.status == status, (path, res.status)
                return json.loads(body) if body else None

            assert get("people/maintainer")["kind"] == "human"
            detail = get("items/osos%2FI-003")
            assert len(detail["revisions"]) == 3 and detail["revisions"][0]["current"]
            assert detail["texts"]["en"]["title"] == title and detail["links"]
            assert all(link["target"] != "private" for link in detail["links"])
            assert len(get("items/paper/open-science-civic-tech")["versions"]) == len(
                [r for r in data["versions"] if r["paper_id"] == "paper/open-science-civic-tech"])
            get("people/hidden", 404)
            get("items/private", 404)
            load(convert(rows))
            sql("ANALYZE;")
            get("items/osos/I-003", 404)
            assert sql("SELECT count(*) FROM v2.item WHERE visibility='public'") == "30000"
            print("v2 loopback HTTP", file=sys.stderr)
            measure(lambda q: get("items?" + urlencode(q)), rounds, expected)
            print("Rust peak RSS", peak_rss(server.pid), file=sys.stderr)
            print("Postgres container current bytes", command("docker", "exec", container,
                  "cat", "/sys/fs/cgroup/memory.current"), file=sys.stderr)
            client.close()
        finally:
            server.terminate()
            server.wait(timeout=10)
    finally:
        subprocess.run(["docker", "stop", "-t", "2", container], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", default=100, type=int)
    parser.add_argument("--static-child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--postgres", action="store_true")
    args = parser.parse_args()
    if not __debug__ or args.rounds < 1:
        parser.error("checks require Python assertions and at least one round")
    if args.static_child:
        static(args.rounds)
    else:
        rows = list(dataset())
        from items_index import dump
        expected = json.loads(subprocess.check_output(
            [sys.executable, "-B", __file__, "--static-child", "--rounds", str(args.rounds)],
            input=dump(rows).encode()))
        if args.postgres:
            postgres(rows, expected, args.rounds)
