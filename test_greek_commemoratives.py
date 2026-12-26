"""Greek 2-euro commemoratives match dealer titles in every language.

Real case (26 Dec 2026): 36 listings found, 35 rejected, and the only offer
left was a graded proof at 160 EUR for a coin that sells for a few euro.
Titles below are real listing titles.
"""
import io
import json
import os
import unittest
from contextlib import redirect_stdout

os.environ.pop("DATABASE_URL", None)

import numisvault_backend as b

SAME = ["Griechenland 2 Euro 2 Euro 2020 -Schlacht bei den Thermopylen",
        "2 Euro Griechenland 2020 PP Thermopylae",
        "GRECE 2 Euro 2020 COIN CARD 2 EUROS - Grèce, Bataille des Thermopyles BU",
        "2020 GREECE 2500 BATTLE OF THERMOPLYAE 2 EURO COIN",
        "2 Euros Grèce 2020 - Bataille des Thermophyles UNC",
        "Griekenland 2 Euro 2020 I Thermopylae - Leonidas Unc",
        "Griechenland 2 Euro mit Polymer-Ring 2020 im blauen Polymerring - Thermopyen"]
OTHER = ["Griechenland 2 Euro 2 Euro 2020 -Thrakien", "2 Euros Grèce 2020 - Union de la Thrace UNC",
         "100 jaar sinds de vereniging van Thracië met Griekenland 2 Euro 2020 Proof",
         "Griechenland 2 Euro 2020 Kursmünze Der Stier CH UNC", "Greece 2 Euro 2020 Republic, since 1973 Uncirculated",
         "Grèce 2 Euros 2020 Lot commémorative Union de la Thrace et Bataille des Thermopyles"]


def keeps(title, theme, year=2020):
    raw = f"Greece 2 euro, {theme} {year}"
    payload = {"raw_query": raw, "coin": {"raw": raw, "country": "Greece", "denom": "2 euro", "year": year, "theme": theme}}
    with redirect_stdout(io.StringIO()):
        return b.passes_hard_filter(title, payload)


class Listings(unittest.TestCase):
    def test_same_coin_in_any_language(self):
        for theme in ("2500th anniversary of the battle of thermopylae", "thermopylae"):
            for title in SAME:
                with self.subTest(theme=theme, title=title):
                    self.assertTrue(keeps(title, theme))

    def test_other_coins_stay_rejected(self):
        for title in OTHER:
            with self.subTest(title=title):
                self.assertFalse(keeps(title, "thermopylae"))
        self.assertTrue(keeps(OTHER[0], "union of thrace"))
        self.assertFalse(keeps(SAME[0], "union of thrace"))

    def test_years_agree_with_photo_themes(self):
        from coin_photo import year_from_theme
        with open(os.path.join(os.path.dirname(os.path.abspath(b.__file__)), "coin_issue_database.json"), encoding="utf-8") as f:
            issues = [i for i in json.load(f)["issues"] if i.get("confidence_source") == "ec_ecb_commemorative_list"]
        self.assertEqual(len(issues), 33)
        for i in issues:
            year = year_from_theme("Greece", "2 Euro - " + i["canonical_title"].split("— ")[1])
            with self.subTest(title=i["canonical_title"]):
                self.assertEqual(year, i["year"])


if __name__ == "__main__":
    unittest.main()
