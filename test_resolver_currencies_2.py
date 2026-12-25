"""Resolver fixes, December 2026.

- "onza" is an ounce, not a peso: "Mexico 1 onza plata" is a Libertad, never
  a confident "1 peso".
- 1000/1500/2000 written as a face value ("1000 Lire 1997") is a
  denomination when another year is given; "Austria 1780 Thaler" keeps 1780.
- Historic Austrian currencies (thaler, gulden, krone).
- A bare "franc" is ambiguous (it used to resolve to Liechtenstein); a named
  franc country resolves.
- A currency word that belongs to another country ("krone" is also
  Austro-Hungarian) must not knock out the named country's own currency.
"""
import unittest

from coin_identity_resolver import resolve_coin_identity


def best(q):
    d = resolve_coin_identity(q)
    return d.get("status"), d.get("best") or {}


class Onza(unittest.TestCase):
    def test_mexico_onza_is_libertad(self):
        for q in ("Mexico 1 onza plata 2020", "Μεξικό 1 onza ασήμι 2019", "Mexiko 1 Onza Silber 2018"):
            with self.subTest(q=q):
                status, b = best(q)
                self.assertEqual(b.get("country"), "Mexico")
                self.assertIsNone(b.get("denomination_value"))
                self.assertTrue(any("Libertad" in v for v in b.get("search_variants") or []))

    def test_pesos_still_work(self):
        status, b = best("Mexico 5 pesos 1953")
        self.assertEqual((status, b.get("denomination_value")), ("resolved", 5.0))


class FaceValueThousand(unittest.TestCase):
    def test_thousand_lire(self):
        for q in ("Italien 1000 Lire 1997", "Italia 1.000 lire 1997"):
            with self.subTest(q=q):
                status, b = best(q)
                self.assertEqual((b.get("denomination_value"), b.get("year")), (1000.0, 1997))

    def test_year_kept_without_second_year(self):
        status, b = best("Austria 1780 Thaler Maria Theresa")
        self.assertEqual(b.get("year"), 1780)
        self.assertIsNone(b.get("denomination_value"))

    def test_banknote_still_review(self):
        status, b = best("1000 Δραχμή Ελλάδα 1987 1000 δραχμές 1987 Ναός της Ήρας ΧΑΡΤΟΝΟΜΙΣΜΑ")
        self.assertEqual(status, "review")


class Austria(unittest.TestCase):
    def test_historic(self):
        cases = {
            "Österreich 1 Taler 1780 Maria Theresia": "Austrian thaler",
            "Austria 1 florin 1878": "Austrian gulden",
            "Österreich 5 Kronen 1909": "Austro-Hungarian krone",
            "Austria 1 schilling 1934": "Austrian schilling",
            "Austria 2 euro 2002": "euro",
        }
        for q, cur in cases.items():
            with self.subTest(q=q):
                status, b = best(q)
                self.assertEqual((status, b.get("country"), b.get("currency")), ("resolved", "Austria", cur))


class Francs(unittest.TestCase):
    def test_bare_franc_is_ambiguous(self):
        status, b = best("1 franc 1968")
        self.assertNotEqual(status, "resolved")

    def test_named_countries(self):
        cases = {
            "Switzerland 1 franc 1968": "Switzerland",
            "Schweiz 2 Franken 1968": "Switzerland",
            "Ελβετία 5 φράγκα 1968": "Switzerland",
            "Belgium 5 francs 1950": "Belgium",
            "France 10 francs 1965": "France",
            "Luxembourg 1 franc 1965": "Luxembourg",
            "Liechtenstein 5 franken 1990": "Liechtenstein",
        }
        for q, country in cases.items():
            with self.subTest(q=q):
                status, b = best(q)
                self.assertEqual((status, b.get("country")), ("resolved", country))


class Krone(unittest.TestCase):
    def test_nordic(self):
        for q, country in (("Norway 1 krone 1958", "Norway"), ("Denmark 1 krone 1960", "Denmark"),
                           ("Sweden 1 krona 1950", "Sweden")):
            with self.subTest(q=q):
                status, b = best(q)
                self.assertEqual((status, b.get("country")), ("resolved", country))


if __name__ == "__main__":
    unittest.main()
