"""Decimals, fractions and thousands in denominations.

norm() turns "." and "," into spaces, so before the fix "0.5 dollar" was read
as 5 dollars (a 5 Dollars listing passed the hard filter for a Kennedy half
dollar), "1/2" as 2, "2,5" as 5 and "1.000 Lire" as 0.  The resolver also read
"1.000 δραχμές" as a confident 1 drachma.
"""
import os
import unittest

os.environ.pop("DATABASE_URL", None)

import numisvault_backend as b
from coin_identity_resolver import resolve_coin_identity


class TargetParsing(unittest.TestCase):
    def test_values(self):
        cases = {
            "0.5 United States dollar": (0.5, "dollar"),
            "1/2 drachma": (0.5, "drachma"),
            "0.5 Greek drachma": (0.5, "drachma"),
            "2 1/2 Mark": (2.5, "mark"),
            "2,5 drachmai": (2.5, "drachma"),
            "0,50 euro": (0.5, "euro"),
            "1.000 lire": (1000.0, "lira"),
            "1,000 lire": (1000.0, "lira"),
            "10.000 drachmai": (10000.0, "drachma"),
            "5 Greek drachma": (5.0, "drachma"),
        }
        for text, (value, unit) in cases.items():
            with self.subTest(text=text):
                parsed = b.parse_target_denomination(text)
                self.assertIsNotNone(parsed)
                self.assertAlmostEqual(parsed[0], value)
                self.assertEqual(b._normalize_denom_unit(parsed[1]), b._normalize_denom_unit(unit))


class HardFilter(unittest.TestCase):
    def check(self, target, title, expected):
        with self.subTest(target=target, title=title):
            self.assertEqual(b.denomination_matches(target, title), expected)

    def test_half_dollar(self):
        self.check("0.5 United States dollar", "USA 5 Dollars 2000 American Eagle", False)
        self.check("0.5 United States dollar", "USA 1/2 Dollar 1964 Kennedy", True)
        self.check("0.5 United States dollar", "USA Half Dollar 1964 Kennedy", True)
        self.check("1/2 dollar", "USA 2 Dollars 1964", False)

    def test_half_drachma(self):
        self.check("0.5 Greek drachma", "Griechenland 5 Drachmai 1976", False)
        self.check("0.5 Greek drachma", "Griechenland 1/2 Drachme 1976", True)

    def test_two_and_a_half(self):
        self.check("2.5 German mark", "BRD 2 1/2 Mark 1955 J", True)
        self.check("2.5 German mark", "BRD 2½ DM 1955", True)
        self.check("2.5 German mark", "BRD 2 DM 1955", False)
        self.check("2.5 drachma", "Griechenland 5 Drachmai 1971", False)
        self.check("2.5 Spanish peseta", "Spanien 2,50 Pesetas 1953", True)

    def test_thousands(self):
        self.check("1000 lira", "Italien 1.000 Lire 1997", True)
        self.check("1000 lira", "Italy 1,000 Lire 1997", True)
        self.check("1000 lira", "Italien 1000 Lire 1997", True)
        self.check("1 lira", "Italien 1.000 Lire 1997", False)

    def test_unchanged_integers(self):
        self.check("5 drachma", "Griechenland 5 Drachmai 1876", True)
        self.check("2 euro", "Griechenland 2 Euro 2022 Erasmus", True)
        self.check("20 drachma", "Greece 20 Drachmai 1960 silver 7.5 g", True)
        self.check("20 drachma", "Greece 2 Drachmai 1960", False)


class Resolver(unittest.TestCase):
    def test_thousands_never_confident_one(self):
        for q in ("Ελλάδα 1.000 δραχμές 2000", "Greece 1,000 drachmai 2000",
                  "Italia 1.000 lire 1997", "Austria 1.000 Schilling 1994"):
            with self.subTest(q=q):
                best = resolve_coin_identity(q).get("best") or {}
                self.assertNotEqual(best.get("denomination_value"), 1.0)

    def test_ten_thousand(self):
        best = resolve_coin_identity("Greece 10.000 drachmai 1979 gold").get("best") or {}
        self.assertEqual(best.get("denomination_value"), 10000.0)

    def test_decimal_comma_kept(self):
        best = resolve_coin_identity("Ελλάδα 2,5 δραχμές 1971").get("best") or {}
        self.assertEqual(best.get("denomination_value"), 2.5)


if __name__ == "__main__":
    unittest.main()
