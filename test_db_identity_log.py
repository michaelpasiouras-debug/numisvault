"""A missing table logs which database was used, once, and never a secret."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import numisvault_backend as b

REF = "abcdefghijklmnopqrst"


class UndefinedTable(Exception):
    pass


class Cur:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, sql, params=None):
        if "site_daily_visits(" in sql:
            raise UndefinedTable("relation does not exist")
    def fetchone(self): return ("{public}", "public.coin_specs")


class Conn:
    def cursor(self): return Cur()
    def commit(self): pass
    def rollback(self): pass


class DbIdentity(unittest.TestCase):
    def test_logged_once_without_secrets(self):
        for url in (f"postgresql://postgres.{REF}:S3cret@pool.example.com:6543/postgres",
                    f"postgresql://postgres:S3cret@db.{REF}.supabase.co:5432/postgres"):
            out = io.StringIO()
            with patch.object(b, "DATABASE_URL", url), patch.object(b, "_DB_IDENTITY_LOGGED", False), \
                 patch.object(b, "_get_pg_connection", return_value=Conn()), \
                 patch.object(b, "_release_pg_connection"), redirect_stdout(out):
                for _ in range(2):
                    self.assertEqual(b._pg_exec("insert into site_daily_visits(day) values(1)", ()),
                                     (None, "database_error"))
            text = out.getvalue()
            self.assertEqual(text.count("[db-identity]"), 1)
            self.assertIn(f"project_ref={REF}", text)
            self.assertIn("public.coin_specs", text)
            self.assertNotIn("S3cret", text)


if __name__ == "__main__":
    unittest.main()
