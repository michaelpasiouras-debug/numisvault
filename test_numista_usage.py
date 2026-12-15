"""Every Numista API request is counted and logged (quota: 2000/month free)."""
import unittest
from unittest.mock import patch, MagicMock

import numisvault_backend as b


class NumistaUsage(unittest.TestCase):
    def setUp(self):
        b._NUMISTA_USAGE["months"].clear()

    def resp(self, code):
        m = MagicMock(); m.status_code = code; m.headers = {}; m.json.return_value = {}
        return m

    def test_counts_by_kind_and_status(self):
        with patch.object(b, "NUMISTA_API_KEY", "k"), \
             patch.object(b.requests, "get", side_effect=[self.resp(200), self.resp(200), self.resp(404)]):
            b._numista_get_with_backoff(f"{b.NUMISTA_BASE}/types", params={"q": "x"})
            b._numista_get_with_backoff(f"{b.NUMISTA_BASE}/types/123")
            b._numista_get_with_backoff(f"{b.NUMISTA_BASE}/types/123/issues")
        month = next(iter(b._NUMISTA_USAGE["months"].values()))
        self.assertEqual(month["requests"], 3)
        self.assertEqual(month["ok"], 2)
        self.assertEqual(month["errors"], 1)
        self.assertEqual(month["by_kind"], {"search": 1, "type_detail": 1, "issues": 1})

    def test_retries_after_429_are_counted(self):
        with patch.object(b, "NUMISTA_API_KEY", "k"), patch.object(b.time, "sleep"), \
             patch.object(b.requests, "get", side_effect=[self.resp(429), self.resp(200)]):
            b._numista_get_with_backoff(f"{b.NUMISTA_BASE}/types/5")
        month = next(iter(b._NUMISTA_USAGE["months"].values()))
        self.assertEqual((month["requests"], month["rate_limited"]), (2, 1))

    def test_health_exposes_usage_without_key(self):
        with patch.object(b, "NUMISTA_API_KEY", "secret-key-value"):
            r = b.app.test_client().get("/health")
        self.assertIn("numista_usage", r.json)
        self.assertNotIn("secret-key-value", r.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
