"""The resolver-corrections endpoints require the exact shared secret."""
import unittest
from unittest.mock import patch

import numisvault_backend as b


class CorrectionsGuard(unittest.TestCase):
    def get(self, secret, header=None):
        with patch.object(b, "CORRECTIONS_SECRET", secret):
            headers = {} if header is None else {"X-Corrections-Secret": header}
            return b.app.test_client().get("/api/resolver/corrections", headers=headers)

    def test_missing_or_wrong_secret_is_refused(self):
        self.assertEqual(self.get("s3cret").status_code, 403)
        self.assertEqual(self.get("s3cret", "wrong").status_code, 403)
        self.assertEqual(self.get("s3cret", "s3cre").status_code, 403)

    def test_unconfigured_secret_disables_writes(self):
        self.assertEqual(self.get("", "").status_code, 403)

    def test_correct_secret_is_accepted(self):
        if not b.CORRECTIONS_AVAILABLE:
            self.skipTest("corrections store not available")
        self.assertEqual(self.get("s3cret", "s3cret").status_code, 200)


if __name__ == "__main__":
    unittest.main()
