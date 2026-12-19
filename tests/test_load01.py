"""Offline checks for sign-in admission. No real files or listeners."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import os
import time
import unittest
from unittest.mock import patch

import load01
import accounts


class Admission(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, OSOS_LOGIN_QUEUE="1"))
        self.enterContext(patch.object(accounts, "connect", side_effect=lambda **kw: nullcontext(True)))

    def test_fifo_overload_and_bypass(self):
        order = []

        def enter(i):
            with accounts.account_write("login") as db:
                self.assertTrue(db)
                order.append(i)

        with ThreadPoolExecutor(15) as pool:
            with accounts.account_write("login"):
                jobs = []
                for i in range(15):
                    jobs.append(pool.submit(enter, i))
                    end = time.monotonic() + 3
                    while len(accounts._logins) < i + 2:
                        self.assertLess(time.monotonic(), end)
                        time.sleep(.001)
                with accounts.account_write("login") as db:
                    self.assertIsNone(db)
                with accounts.account_write("logout") as db:
                    self.assertTrue(db)
                with patch.dict(os.environ, OSOS_LOGIN_QUEUE="0"):
                    enter(-1)
            for future in jobs:
                future.result(timeout=3)
        self.assertEqual(order, list(range(-1, 15)))
        self.assertFalse(accounts._logins)

    def test_failed_transaction_releases_ticket(self):
        with self.assertRaises(ValueError), accounts.account_write("login"):
            raise ValueError
        self.assertFalse(accounts._logins)


if __name__ == "__main__":
    unittest.main()
