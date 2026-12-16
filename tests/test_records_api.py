"""tools/osos_records/api.py against a scratch copy of the repo on a scratch port. AI draft, not reviewed by a person.
Run: python3 -m unittest tests.test_records_api"""
import glob, hashlib, json, os, shutil, subprocess, sys, tempfile, threading, unittest, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from osos_records import api  # noqa: E402

PATTERNS = ["site/map/*.yml", "site/decisions.md", "site/explorations.md", "site/personas.yml", "site/people/*.yml", "site/problems/*.yml",
            "site/projects/*/deliverables.yml", "site/projects/*/videos.yml", "site/projects/osos/research/*.yml", "site/qa/qa/*.yml",
            "projects/repos.yml"]
SECRET = "Zedxq Hiddenname"


def sh(root, *a):
    return subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@t"] + list(a), capture_output=True, text=True, check=True).stdout


def req(url, method="GET", body=None, token=None):
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None)
    if token:
        r.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(r) as f:
            return f.status, f.read().decode(), dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), dict(e.headers)


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        for pat in PATTERNS:
            for p in glob.glob(os.path.join(ROOT, pat)):
                dst = os.path.join(cls.tmp, os.path.relpath(p, ROOT))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(p, dst)
        g = os.path.join(cls.tmp, "site/map/graph.yml")
        t = open(g, encoding="utf-8").read()
        assert "{slug: wlf-propaganda," in t
        open(g, "w", encoding="utf-8").write(t.replace("{slug: wlf-propaganda,", "{slug: wlf-propaganda, blind: true,"))
        open(os.path.join(cls.tmp, "site/people/zed.yml"), "w", encoding="utf-8").write(
            'id: zedxq\ndisplay_name: "%s"\npseudonym: true\nrole: "reviewer"\nabout: "%s wrote a review."\nprojects: [wlf-propaganda]\nshow: {role: true}\n' % (SECRET, SECRET))
        sh(cls.tmp, "init", "-q"); sh(cls.tmp, "add", "-A"); sh(cls.tmp, "commit", "-q", "-m", "base")
        cls.token = "tok-test-123"
        cls.users = os.path.join(tempfile.mkdtemp(), "users.json")
        json.dump({"users": {"u1": {"id": "u1", "role": "author", "revoked": False, "token_hash": hashlib.sha256(cls.token.encode()).hexdigest()},
                             "u2": {"id": "u2", "role": "reviewer", "revoked": False, "token_hash": hashlib.sha256(b"rev").hexdigest()}}, "sessions": {}},
                  open(cls.users, "w"))
        cls.srv = api.serve(cls.tmp, 0, users_file=cls.users, per_minute=100000)
        cls.base = "http://127.0.0.1:%d/api/v1" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); shutil.rmtree(cls.tmp)

    def get(self, path):
        c, b, h = req(self.base + path)
        return c, json.loads(b), h

    def test_health_kinds_list_get(self):
        c, h, _ = self.get("/health")
        self.assertEqual(c, 200); self.assertGreater(h["records"], 100)
        self.assertEqual(len(h["commit"]), 40)
        c, k, _ = self.get("/kinds")
        self.assertIn("idea", [x["kind"] for x in k["kinds"]]); self.assertTrue(k["link_types"])
        c, l, hd = self.get("/records?kind=idea&limit=3")
        self.assertEqual(len(l["records"]), 3); self.assertTrue(all(r["kind"] == "idea" for r in l["records"]))
        self.assertNotIn("Access-Control-Allow-Origin", hd)
        rid = l["records"][0]["id"]
        c, r, _ = self.get("/records/" + rid)
        self.assertEqual(r["record"]["id"], rid); self.assertIn("links_out", r)
        c, s, _ = self.get("/records?q=history&limit=5"); self.assertGreater(s["total"], 0)
        self.assertEqual(self.get("/records/osos/NOPE-1")[0], 404)
        self.assertEqual(self.get("/records?limit=x")[0], 400)

    def test_subject_filter(self):
        c, r, _ = self.get("/records/project/osos")
        out = r["links_out"][0]
        c, l, _ = self.get("/records?subject=" + out["to"])
        self.assertIn("project/osos", [x["id"] for x in l["records"]])

    def test_blind_names_never_appear(self):
        everything = []
        c, l, _ = self.get("/records?limit=200")
        total = l["total"]
        for off in range(0, total, 200):
            c, l, _ = self.get("/records?limit=200&offset=%d" % off)
            everything.append(json.dumps(l))
            for r in l["records"]:
                everything.append(json.dumps(self.get("/records/" + r["id"])[1]))
        everything += [json.dumps(self.get("/records?q=Hiddenname")[1]), json.dumps(self.get("/kinds")[1]), json.dumps(self.get("/records?q=zedxq")[1])]
        blob = "\n".join(everything)
        for word in ("Hiddenname", "Zedxq", "zedxq"):
            self.assertNotIn(word, blob)
        self.assertEqual(self.get("/records/person/zedxq")[0], 404)
        c, m, _ = self.get("/records/person/maintainer")      # attached to a blind and a public project: stays, loses the blind one
        self.assertEqual(c, 200); self.assertNotIn("wlf-propaganda", json.dumps(m["record"]["extra"].get("projects")))

    def test_write_is_dry_run_and_authed(self):
        url = self.base + "/records"
        body = {"kind": "idea", "title": "API test idea", "sentence": "A short test sentence.", "area": "platform",
                "infrastructures": ["software"], "links": [["serves", "way/w-1"]]}
        self.assertEqual(req(url, "POST", body)[0], 401)
        self.assertEqual(req(url, "POST", body, token="rev")[0], 401)       # a reviewer's token is not enough
        before = sh(self.tmp, "rev-parse", "HEAD")
        c, b, _ = req(url, "POST", body, token=self.token)
        self.assertEqual(c, 200, b); d = json.loads(b)
        self.assertTrue(d["dry_run"]); self.assertFalse(d["written"]); self.assertIn("API test idea", d["diff"])
        self.assertEqual(req(url, "POST", dict(body, dry_run=False), token=self.token)[0], 403)
        self.assertEqual(sh(self.tmp, "rev-parse", "HEAD"), before)
        self.assertEqual(sh(self.tmp, "status", "--porcelain"), "")
        self.assertEqual(req(url, "POST", {"kind": "idea"}, token=self.token)[0], 422)
        self.assertEqual(req(url + "/osos/I-002/status", "POST", {"status": "proposed", "note": "n"}, token=self.token)[0], 200)

    def test_global_limit(self):
        lim = api.Limiter(3)
        self.assertEqual([lim.allow() for _ in range(5)], [True, True, True, False, False])

    def test_rebuild_on_head_change(self):
        c, h1, _ = self.get("/health")
        sh(self.tmp, "commit", "-q", "--allow-empty", "-m", "x")
        import time; time.sleep(1.1)
        c, h2, _ = self.get("/health")
        self.assertNotEqual(h1["commit"], h2["commit"])


if __name__ == "__main__":
    unittest.main()
