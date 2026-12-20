"""Offline login admission, writer contention and revalidation checks."""
from concurrent.futures import ThreadPoolExecutor
import os
import threading
import time
import unittest
from unittest.mock import patch

import load01
import accounts
import identity
import writing


class Admission(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, OSOS_LOGIN_QUEUE="1"))

    def test_fifo_overload(self):
        order = []

        def enter(i):
            with accounts.login_slot():
                order.append(i)

        with ThreadPoolExecutor(15) as pool:
            with accounts.login_slot():
                jobs = []
                for i in range(15):
                    jobs.append(pool.submit(enter, i))
                    end = time.monotonic() + 3
                    while len(accounts._logins) < i + 2:
                        self.assertLess(time.monotonic(), end)
                        time.sleep(.001)
                with self.assertRaises(accounts.LoginBusy):
                    enter(16)
            for future in jobs:
                future.result(timeout=3)
        self.assertEqual(order, list(range(15)))
        self.assertFalse(accounts._logins)

    def test_failed_transaction_releases_ticket(self):
        with self.assertRaises(ValueError), accounts.login_slot():
            raise ValueError
        self.assertFalse(accounts._logins)

    def test_default_admission_runs_in_parallel_and_bounds_wait(self):
        with patch.dict(os.environ, OSOS_LOGIN_QUEUE="0"):
            for _ in range(accounts._LOGIN_WORKERS):
                self.enterContext(accounts.login_slot())
            self.assertGreater(len(accounts._logins), 1)
            with patch.object(accounts._turn, "wait_for", return_value=False) as wait:
                with self.assertRaises(accounts.LoginBusy), accounts.login_slot():
                    self.fail("timeout must not admit another verifier")
                self.assertEqual(wait.call_args.kwargs["timeout"], 5)
            self.assertEqual(len(accounts._logins), accounts._LOGIN_WORKERS)


class Login(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, OSOS_LOGIN_QUEUE="0", OSOS_PRIVACY_LISTS=os.devnull,
                                     OSOS_EDITOR_USERS=os.devnull))
        self.enterContext(patch.object(accounts, "DB", "fixture.db"))
        self.enterContext(load01.memory())
        self.room = writing.room_id("Paper", load01.SPACE, "Draft")
        with accounts.connect(write=True) as db:
            accounts.initialize(db)
            identity.upgrade(db)
            uid = identity.grant(db, "co_writer", ["Paper"])
            db.execute("UPDATE accounts SET handle='reader',login_name='pen',display_name='Pen'")
            db.execute("INSERT INTO credentials VALUES(?, 'original')", (uid,))
            db.execute("INSERT INTO writing_rooms(room,project,title) VALUES(?,'Paper','Draft')", (self.room,))

    def login(self, **fields):
        form = dict(handle="pen", password=load01.PASSWORD)
        return accounts.login({**form, **fields}, "", "192.0.2.1")

    def test_room_save_proceeds_during_verification(self):
        store = load01.fixture_store()
        started, saved = threading.Event(), threading.Event()

        def verify(*_):
            started.set()
            return saved.wait(3)

        with patch.object(identity, "matches", verify), ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.login, remember="yes")
            self.assertTrue(started.wait(3))
            try:
                reply = store.collab_write(self.room, "edit", "0", "", [])
                self.assertEqual(reply, dict(text="edit", version="1"))
            finally:
                saved.set()
            session, codes = pending.result(timeout=3)
        self.assertFalse(codes)
        self.assertEqual(store.collab_load(self.room), reply)
        with accounts.connect() as db:
            self.assertEqual(db.execute("SELECT digest,persistent FROM sessions").fetchone(),
                             (identity.digest(session), 1))

    def test_changed_state_denies_stale_login(self):
        for sql in ("UPDATE credentials SET password='changed'",
                    "UPDATE accounts SET disabled=1",
                    "UPDATE accounts SET deleted=1",
                    "UPDATE accounts SET pending=1",
                    "UPDATE accounts SET login_name='other'",
                    "UPDATE grants SET profile=json_set(profile,'$.revoked',1)",
                    "UPDATE grants SET profile=json_set(profile,'$.expires',1)",
                    "UPDATE attempts SET count=999 WHERE key='login:all'",
                    "UPDATE attempts SET blocked=9999999999",
                    "DELETE FROM attempts"):
            def change(*_):
                with accounts.connect(write=True) as db:
                    db.execute(sql)
                return True

            with self.subTest(sql=sql), patch.object(identity, "matches", side_effect=change) as check:
                self.assertIsNone(self.login())
                check.assert_called_once()
                with accounts.connect(write=True) as db:
                    self.assertFalse(db.execute("SELECT 1 FROM sessions").fetchone())
                    db.execute("UPDATE credentials SET password=?", ("original",))
                    db.execute("UPDATE accounts SET disabled=0,deleted=0,pending=0,login_name='pen'")
                    db.execute("UPDATE grants SET profile=json_set(profile,'$.revoked',0,'$.expires',NULL)")
                    db.execute("DELETE FROM attempts")

    def test_alias_failures_charged_before_work(self):
        with patch.object(identity, "SUBJECT_TRIES", 2), patch.object(identity, "matches", return_value=False) as verify:
            for handle in ("pen", "reader", "reader"):
                self.assertIsNone(self.login(handle=handle))
            self.assertEqual(verify.call_count, 2)
        with patch.object(identity, "encode") as dummy:
            self.assertIsNone(self.login(handle="unknown"))
            dummy.assert_called_once_with(load01.PASSWORD)

    def test_success_cannot_erase_later_failure(self):
        def verify(password, _stored):
            if password == "wrong":
                return False
            self.assertIsNone(self.login(password="wrong"))
            return True

        with patch.object(identity, "matches", verify):
            self.assertTrue(self.login())
        with accounts.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM attempts WHERE count=2").fetchone()[0], 4)

    def test_pending_login_rotates_codes_and_preserves_confirmation_gate(self):
        with accounts.connect(write=True) as db:
            db.execute("UPDATE accounts SET pending=1")
        with patch.object(identity, "matches", return_value=True), patch.object(identity, "encode", return_value="new"):
            session, codes = self.login()
        self.assertEqual(len(codes), 8)
        self.assertIsNone(accounts.session(identity.digest(session)))
        with accounts.connect(write=True) as db:
            self.assertEqual(db.execute("SELECT password FROM credentials").fetchone()[0], "new")
            self.assertTrue(identity.submit(db, "confirm", dict(saved="yes"), session, "192.0.2.1"))


if __name__ == "__main__":
    unittest.main()
