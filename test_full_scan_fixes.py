"""Fixes from the full scan of 26 Dec 2026."""
import json
import os
import re
import unittest

os.environ.pop("DATABASE_URL", None)

import numisvault_backend as b
from coin_identity_resolver import resolve_coin_identity


class MalformedRequests(unittest.TestCase):
    def setUp(self):
        self.c = b.app.test_client()
        with b._RATE_LOCK:
            b._RATE_BUCKET.clear()

    def test_bad_input_is_400_not_500(self):
        cases = [("/api/resolve-coin", "x"), ("/api/resolve-coin", {"text": 5}),
                 ("/api/coin-lookup", {"coin": "abc"}), ("/api/coin-search", {"raw_query": ["a"]}),
                 ("/api/coin-search", {"raw_query": "Greece 2 euro 2022", "limit": "abc"}),
                 ("/api/auction/valuation", {"comparables": [1]}), ("/api/premium-waitlist", 5)]
        for path, body in cases:
            with self.subTest(path=path, body=body):
                r = self.c.post(path, data=json.dumps(body), content_type="application/json")
                self.assertEqual(r.status_code, 400)
                self.assertIn("error", r.get_json())

    def test_oversized_body(self):
        r = self.c.post("/api/resolve-coin", data=b" " * (b._MAX_API_BODY + 1), content_type="application/json")
        self.assertEqual(r.status_code, 413)

    def test_normal_request_unaffected(self):
        r = self.c.post("/api/resolve-coin", json={"text": "Greece 2 euro 2022"})
        self.assertEqual((r.status_code, r.get_json()["status"]), (200, "resolved"))


class EuroCents(unittest.TestCase):
    def test_one_word_eurocent_is_not_a_euro(self):
        cases = {"Germany 50 Eurocent 2002": 0.5, "Greece 1 eurocent 2008": 0.01,
                 "Ελλάδα 10 λεπτά ευρώ 2005": 0.1, "Ελλάδα 2 ευρώ 2005": 2.0}
        for q, value in cases.items():
            with self.subTest(q=q):
                d = resolve_coin_identity(q)
                self.assertEqual((d["status"], d["best"]["denomination_value"]), ("resolved", value))

    def test_euro_coins_dated_before_2002(self):
        for q, status in (("France 2 euro 1999", "resolved"), ("Belgium 1 euro 2000", "resolved"),
                          ("Germany 2 euro 2001", "review")):
            with self.subTest(q=q):
                self.assertEqual(resolve_coin_identity(q)["status"], status)


class HtmlEscaping(unittest.TestCase):
    def test_no_raw_id_in_event_handlers(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(b.__file__)), "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertEqual(re.findall(r"onclick=\"\w+\('\$\{", html), [])
        self.assertNotIn('value="${c.id}"', html)


if __name__ == "__main__":
    unittest.main()
