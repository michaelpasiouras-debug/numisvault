"""Golden patterns: how real collectors describe coins.

Derived from benchmarking a real 393-coin private collection (kept out of this
public repo). Each case is an invented description that reproduces one
pattern. Before these fixes ~19% of that collection resolved to a confidently
WRONG coin, mostly because a series period ("1954-1965") was read as the
coin's year. Rule: a doubtful description must end in "review", never in a
confident wrong identity.
"""
import unittest

from coin_identity_resolver import resolve_coin_identity

# (query, status, country, year, denomination_value, denomination_label)
CASES = [
    # Series period next to the coin's own year: the standalone year wins.
    ("Ελλάδα 1 δραχμή 1959 Παύλος 1954-1965 μεταχειρισμένο (VF)", "resolved", "Greece", 1959, 1.0, None),
    ("Ελλάδα 2 δραχμές 1962 Παύλος (1954-1965) UNC", "resolved", "Greece", 1962, 2.0, None),
    # Only a series period: the year is unknown -> review, not the last year.
    ("Ελλάδα 1 Δραχμή 1954-1965 Παύλος σαν καινούργιο", "review", "Greece", None, 1.0, None),
    ("Ελλάδα 20 δραχμές 1976 -1988 Περικλής XF", "review", "Greece", None, 20.0, None),
    # ...and a drachma-era period never turns lepta into euro cents.
    ("Ελλάδα 50 λεπτά 1976-2002 Μπότσαρης UNC", "review", "Greece", None, 50.0, "50 lepton"),
    # Two different years (coin year + commemorated date): review.
    ("Ελλάδα 20 δραχμές 1973 21η Απριλίου 1967 UNC", "review", "Greece", None, 20.0, None),
    # Decimal commas.
    ("Ελβετία 0,50 Φράγκο 1980 XF", None, "Switzerland", 1980, 0.5, None),
    ("Ελλάδα €1,5 συλλεκτικό νόμισμα 2025", "resolved", "Greece", 2025, 1.5, None),
    # Several coins in one row: review.
    ("Ελλάδα 5 , 10 , 20 λεπτά 1912 μεταχειρισμένα", "review", "Greece", 1912, None, None),
    ("Μονακό σειρά ευρώ 2012 1-2-5-10-20-50-1-2", "review", "Monaco", 2012, None, None),
    ("Σετ 1 , 2 δραχμή 1988 σαν καινούργιο", "review", None, 1988, None, None),
    # Non-coins and copies: review.
    ("Ελλάδα 1000 δραχμές 1987 Ολυμπία ΧΑΡΤΟΝΟΜΙΣΜΑ", "review", "Greece", None, None, None),
    ("Ελλάδα 1 δραχμή 1832 ασημένιο αντίγραφο UNC", "review", "Greece", 1832, 1.0, None),
    ("Αναμνηστικό μετάλλιο Αμερικής 1776–2026 επιχρυσωμένο", "review", None, None, None, None),
    # Greek words for cents and numbers.
    ("ΗΠΑ 25 σεντς 2008-P", "resolved", "United States", 2008, None, "25 cent"),
    ("Ελλάδα Πενήντα λεπτά 1973 aUNC", "resolved", "Greece", 1973, 50.0, "50 lepton"),
    # Unchanged reference coins.
    ("Greece 2 euro 2022 Erasmus", "resolved", "Greece", 2022, 2.0, None),
    ("Ελλάδα 10 δραχμές 1982", "resolved", "Greece", 1982, 10.0, None),
]


class GoldenPatterns(unittest.TestCase):
    def test_cases(self):
        for q, status, country, year, value, label in CASES:
            with self.subTest(q=q):
                r = resolve_coin_identity(q)
                b = r.get("best") or {}
                if status:
                    self.assertEqual(r["status"], status)
                if country:
                    self.assertEqual(b.get("country"), country)
                if year is not None or status == "review" and "1954-1965" in q:
                    self.assertEqual(b.get("year"), year)
                if value is not None:
                    self.assertAlmostEqual(float(b.get("denomination_value")), value)
                if label:
                    self.assertEqual(b.get("denomination_label"), label)
                # The hard rule: no confidently wrong euro for drachma lepta.
                if "1976-2002" in q:
                    self.assertNotEqual(b.get("currency_code"), "EUR")


if __name__ == "__main__":
    unittest.main()
