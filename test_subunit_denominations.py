"""Subunit coins (lepta, pfennig, centimes, para, euro cents) keep their unit.

Before: "Ελλάδα 10 λεπτά 1850" resolved to 10 Greek drachma, "Germany 10
pfennig 1950" to 10 Deutsche Mark, "Ελλάδα 5 λεπτά 2002" to 5 euro; the hard
filter could not parse Greek "λεπτά" at all, and the UI sent drachma-era lepta
as "cent". Searches looked for the wrong coin or rejected every real listing.
"""
import unittest

import numisvault_backend as b
from coin_identity_resolver import resolve_coin_identity


def best(text):
    r = resolve_coin_identity(text)
    return r["status"], r.get("best") or {}


class ResolverSubunits(unittest.TestCase):
    def test_label_carries_the_real_unit(self):
        cases = {
            "Ελλάδα 10 λεπτά 1850": ("GRD", "10 lepton"),
            "Germany 10 pfennig 1950": ("DEM", "10 pfennig"),
            "Γαλλία 20 centimes 1866": ("FRF", "20 centime"),
            "Netherlands 25 cent 1980": ("NLG", "25 cent"),
            "Ελλάδα 5 λεπτά 2002": ("EUR", "5 cent"),
        }
        for text, (cur, label) in cases.items():
            status, top = best(text)
            self.assertEqual(status, "resolved", text)
            self.assertEqual(top["currency_code"], cur, text)
            self.assertEqual(top["denomination_label"], label, text)
            for q in top["search_variants"]:
                self.assertNotRegex(q.lower(), r"drachma|deutsche mark|franc\b|guilder", text)

    def test_euro_lepta_value_matches_cents(self):
        _, lepta = best("Ελλάδα 5 λεπτά 2002")
        _, cents = best("Greece 5 cent 2002")
        self.assertAlmostEqual(lepta["denomination_value"], 0.05)
        self.assertAlmostEqual(cents["denomination_value"], 0.05)

    def test_main_units_unchanged(self):
        for text in ("Ελλάδα 10 δραχμές 1982", "2 euro Croatia 2025", "Greece 5 drachma 1901"):
            _, top = best(text)
            self.assertNotIn("denomination_label", top, text)


class HardFilterSubunits(unittest.TestCase):
    def test_greek_lepta_parse(self):
        self.assertEqual(b.parse_target_denomination("10 λεπτά"), (10.0, "lepton"))
        self.assertEqual(b.parse_target_denomination("1 λεπτό"), (1.0, "lepton"))

    def test_drachma_era_lepta_are_not_cents(self):
        pay = {"coin": {"denom": "10 lepta", "year": "1850"}}
        self.assertTrue(b.passes_hard_filter("Griechenland 10 Lepta 1850 Otto ss", pay))
        self.assertFalse(b.passes_hard_filter("Niederlande 10 Cent 1850 ss", pay))

    def test_euro_era_lepta_equal_cents(self):
        pay = {"coin": {"denom": "5 lepta", "year": "2002"}}
        self.assertTrue(b.passes_hard_filter("Griechenland 5 Cent 2002 bfr", pay))
        self.assertTrue(b.denomination_matches("5 cent", "Griechenland 5 Lepta 2002", 2002))
        self.assertFalse(b.denomination_matches("5 cent", "Griechenland 5 Lepta 1976", 1976))

    def test_resolver_label_reaches_raw_only_queries(self):
        p = {"raw_query": "Ελλάδα 10 λεπτά 1850", "coin": {"raw": "Ελλάδα 10 λεπτά 1850"}}
        qs = b.make_queries(p)
        self.assertEqual(p["coin"]["denom"], "10 lepton")
        self.assertIn("Greece 10 lepta 1850", qs)
        self.assertFalse(any("drachma" in q.lower() for q in qs))

    def test_euro_lepta_search_as_cent(self):
        p = {"raw_query": "Ελλάδα 5 λεπτά 2002",
             "coin": {"country": "Greece", "denom": "5 lepta", "year": "2002", "raw": "Ελλάδα 5 λεπτά 2002"}}
        self.assertEqual(b.make_queries(p)[0], "Greece 5 cent 2002")


class FrontendLeptaUnit(unittest.TestCase):
    def test_ui_parser_keeps_lepta_separate_from_cent(self):
        html = open("index.html", encoding="utf-8").read()
        self.assertIn("ubGroup('lepta|lepto|lepton|λεπτ[οα]ν?')+')','iu'),'lepta']", html)
        self.assertNotIn("centimes|lepta", html)


if __name__ == "__main__":
    unittest.main()
