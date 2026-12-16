"""Premium waitlist API and anonymous page counting (database mocked)."""
import unittest
from unittest.mock import patch

import numisvault_backend as b


class Waitlist(unittest.TestCase):
    def setUp(self):
        self.c = b.app.test_client()

    def post(self, url, data):
        r = self.c.post(url, json=data)
        return r.status_code, r.json

    def test_validation(self):
        with patch.object(b, "_pg_exec") as db:
            self.assertEqual(self.post("/api/premium-waitlist", {"email": "bad", "consent": True})[0], 400)
            self.assertEqual(self.post("/api/premium-waitlist", {"email": "a@b.gr", "consent": False})[0], 400)
            self.assertEqual(self.post("/api/premium-waitlist", {"email": "a@b.gr", "consent": "yes"})[0], 400)
            db.assert_not_called()

    def test_honeypot_never_stores(self):
        with patch.object(b, "_pg_exec") as db:
            s, j = self.post("/api/premium-waitlist", {"email": "x@y.gr", "consent": True, "website": "spam"})
        self.assertEqual((s, j["ok"]), (200, True))
        db.assert_not_called()

    def test_join_returns_removal_link_and_filters_inputs(self):
        with patch.object(b, "_pg_exec", return_value=(("tok123tok123tok123tok123",), None)) as db:
            s, j = self.post("/api/premium-waitlist", {"email": "A@B.gr", "consent": True, "role": "admin",
                                                       "price": "999", "features": ["price_alerts", "x"]})
        self.assertEqual(s, 200)
        self.assertEqual(j["removal_url"], "/premium?remove=tok123tok123tok123tok123")
        params = db.call_args[0][1]
        self.assertEqual(params[:5], ("A@B.gr", "a@b.gr", None, None, ["price_alerts"]))

    def test_existing_email_never_reveals_removal_link(self):
        with patch.object(b, "_pg_exec", return_value=(None, None)):
            s, j = self.post("/api/premium-waitlist", {"email": "a@b.gr", "consent": True})
        self.assertEqual((s, j.get("already"), "removal_url" in j), (200, True, False))

    def test_db_down(self):
        with patch.object(b, "_pg_exec", return_value=(None, "database_unavailable")):
            self.assertEqual(self.post("/api/premium-waitlist", {"email": "a@b.gr", "consent": True})[0], 503)

    def test_remove_validates_token(self):
        with patch.object(b, "_pg_exec") as db:
            self.assertEqual(self.post("/api/premium-waitlist/remove", {"token": "x"})[0], 400)
            db.assert_not_called()

    def test_premium_page_and_contact_line(self):
        r = self.c.get("/premium")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("CONTACT_LINE", r.get_data(as_text=True))
        with patch.dict("os.environ", {"COINBIDS_CONTACT_EMAIL": "x@example.org"}):
            self.assertIn("mailto:x@example.org", self.c.get("/premium").get_data(as_text=True))


class VisitCounting(unittest.TestCase):
    def test_bots_and_non_pages_are_not_counted(self):
        c = b.app.test_client()
        with patch.object(b, "DATABASE_URL", "postgres://x"), patch.object(b, "_record_visit") as rec, \
             patch.object(b.threading, "Thread", side_effect=lambda target, args, daemon: type("T", (), {"start": lambda self: target(*args)})()):
            c.get("/premium", headers={"User-Agent": "Googlebot/2.1"})
            c.get("/health", headers={"User-Agent": "Mozilla/5.0"})
            c.get("/premium", headers={"User-Agent": "Mozilla/5.0 Chrome"})
        self.assertEqual(rec.call_count, 1)
        self.assertEqual(rec.call_args[0][0], "/premium")


if __name__ == "__main__":
    unittest.main()
