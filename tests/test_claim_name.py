"""Offline profile claims with synthetic grants and in-memory stores."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
sys.path.append(str(ROOT / "tools"))
import accounts
import identity as ids
import account_names as names

spec = importlib.util.spec_from_file_location("admin", ROOT/"tools/accounts.py")
admin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(admin)


class Claims(unittest.TestCase):
    def setUp(self):
        self.db = db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        for uid in ("first", "second"):
            accounts.insert(db, dict(id=uid, name="Linden Dunmore", role="reviewer",
                            roots=["Open science paper"], revoked=False, token_hash=ids.digest(uid),
                            profile_id="linden-dunmore" if uid == "first" else None))
        ids.upgrade(db)
        self.enterContext(patch.object(ids, "encode", return_value="fixture"))

    def signup(self, uid, name="Linden Dunmore", handle="linden-dunmore"):
        return ids.submit(self.db, "signup", dict(invite=uid, name=name, handle=handle,
                          password="a long test phrase"), "", "fixture")

    def test_owner_only(self):
        self.assertIsNone(self.signup("second"))
        self.assertIsNone(self.signup("second", handle="other-reader"))
        self.assertIsNone(self.signup("second", name="Other Reader"))
        self.assertTrue(self.signup("first"))
        self.assertEqual(ids.person(self.db, "first")["account"], "linden-dunmore")

    def test_export_preserves_profile(self):
        self.assertTrue(self.signup("first"))
        self.db.execute("UPDATE accounts SET pending=0")
        with patch.object(admin.subprocess, "check_output", side_effect=[str(ROOT), "", "", ""]), \
                patch.object(Path, "write_text") as write:
            admin.export(self.db, ROOT)
        page = admin.yaml.safe_load(write.call_args.args[0])
        self.assertEqual(page["display_name"], "Linden Dunmore")
        self.assertTrue(page["about"] and page["about_fa"] and page["show"]["projects"])
        self.assertNotIn("first", page.values())
        self.assertNotIn("profile_id", page)

    def test_confusables(self):
        imitation = "Lіnden Dunmore"  # Cyrillic i
        self.assertEqual(names.skeleton(imitation), names.skeleton("Linden Dunmore"))
        for uid in ("first", "second"):
            self.assertIsNone(self.signup(uid, imitation))
        self.assertIsNone(self.signup("first", handle="lindendunmore"))
        self.assertIsNone(self.signup("first", name="аdmin"))
        self.assertTrue(self.signup("first"))

    def prepare_tester(self):
        self.assertTrue(self.signup("second", "Mira Tester", "mira-tester"))
        self.db.execute("UPDATE accounts SET pending=0")
        self.db.commit()

    def test_rename(self):
        self.prepare_tester()
        db = self.db
        with self.assertRaises(ids.Refused):
            admin.rename(db, "mira-tester", "linden-dunmore")
        with self.assertRaises(ids.Refused):
            admin.rename(db, "mira-tester", "mira-halloway")
        ids.bind_profile(db, "second", "mira-halloway")
        db.commit()
        before = db.serialize()
        connect = sqlite3.connect
        def copy_source(path, **kwargs):
            result = connect(":memory:")
            if kwargs.get("uri"):
                self.assertTrue(path.endswith("?mode=ro"))
                result.deserialize(before)
            return result
        args = ["accounts.py", "rename", "--db", "fixture.db", "--account", "mira-tester",
                "--to-profile", "mira-halloway"]
        with patch.object(sys, "argv", args), patch.object(sqlite3, "connect", copy_source), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            admin.main()
        self.assertIn("Dry run", out.getvalue())
        self.assertEqual(db.serialize(), before)
        with patch.object(sys, "argv", args + ["--apply"]), \
                patch.object(accounts, "connect", return_value=db), contextlib.redirect_stdout(io.StringIO()):
            admin.main()
        self.assertEqual(db.execute("SELECT handle,display_name,login_name,test FROM accounts WHERE id='second'").fetchone(),
                         ("mira-halloway", "Mira Halloway", "mira halloway", 1))
        grant = accounts.snapshot(db)["users"]["second"]
        self.assertEqual((grant["name"], grant["account"]), ("Mira Halloway", "mira-halloway"))
        self.assertFalse(names.reserve(db, "first", "Mira Tester"))
        self.assertFalse(names.reserve(db, "first", "Mira Halloway"))

    def test_collision_rolls_back_binding(self):
        self.prepare_tester()
        db = self.db
        db.execute("INSERT INTO reservations VALUES(?,?)", (names.skeleton("Mira Halloway"), "first"))
        db.commit()
        owners = Mock()
        owners.read_text.return_value = '{"mira-halloway":"second"}'
        with self.assertRaises(ids.Refused), db:
            db.execute("BEGIN IMMEDIATE")
            admin.rename(db, "mira-tester", "mira-halloway", owners)
        self.assertFalse(names.owns(db, "second", "mira-halloway"))
        self.assertEqual(ids.person(db, "second")["account"], "mira-tester")

    def test_backfill(self):
        self.prepare_tester()
        with patch.object(Path, "read_text", return_value='{"mira-halloway":"first"}'):
            with self.assertRaises(ids.Refused):
                admin.rename(self.db, "mira-tester", "mira-halloway", Path("owners"))
        owners = Mock()
        owners.read_text.return_value = '{"mira-halloway":"second"}'
        admin.rename(self.db, "mira-tester", "mira-halloway", owners)
        self.assertTrue(names.owns(self.db, "second", "mira-halloway"))


if __name__ == "__main__":
    unittest.main()
