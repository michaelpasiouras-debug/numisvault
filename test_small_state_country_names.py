"""Regression tests: small euro-issuing states must be recognized in the
languages dealers use, both in the user's query (resolver) and in marketplace
listing titles (country filter). Before the fix, "Malte"/"Saint-Marin" were
ignored by the resolver and German/French/Italian listings for Malta, San
Marino, Vatican City and Andorra were dropped by the listing filter.
"""
import unittest

from coin_identity_resolver import resolve_coin_identity
import numisvault_backend as backend

CASES = [
    ("Malte 2 euro 2021", "MT", "Malta", "Malte 2 euro 2021 BU"),
    ("Saint-Marin 2 euro 2022", "SM", "San Marino", "Saint-Marin 2 euro 2022"),
    ("Vatikan 2 Euro 2023", "VA", "Vatican City", "Vatikan 2 Euro 2023 Raffael"),
    ("Vaticano 2 euro 2023", "VA", "Vatican City", "Vaticano 2 euro 2023 FDC"),
    ("Watykan 2 euro 2022", "VA", "Vatican City", "Watykan 2 euro 2022"),
    ("Βατικανό 2 ευρώ 2023", "VA", "Vatican City", "Βατικανό 2 ευρώ 2023"),
    ("Andorre 2 euro 2022", "AD", "Andorra", "Andorre 2 euro 2022"),
]


class SmallStateCountryNames(unittest.TestCase):
    def test_resolver_recognizes_country(self):
        for query, code, _, _ in CASES:
            r = resolve_coin_identity(query)
            self.assertEqual(r["status"], "resolved", query)
            self.assertEqual((r.get("best") or {}).get("country_code"), code, query)

    def test_listing_titles_match_country(self):
        for _, _, country, title in CASES:
            self.assertTrue(backend.country_in_title(country, backend.norm(title)), title)

    def test_other_countries_still_rejected(self):
        for _, _, country, _ in CASES:
            self.assertFalse(backend.country_in_title(country, backend.norm("Italia 2 euro 2022")), country)
            self.assertFalse(backend.country_in_title(country, backend.norm("Griechenland 2 Euro 2022")), country)


if __name__ == "__main__":
    unittest.main()
