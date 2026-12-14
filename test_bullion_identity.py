"""Regression tests: modern bullion series must resolve to their real face value.

Before the fix, "American Silver Eagle 1 oz 2020" auto-resolved with full
confidence to a $10 coin (the bare word "eagle" means the historic $10 gold
Eagle). A wrong coin with full confidence is the worst failure mode, so every
case below checks status, denomination and that no wrong same-country
alternative survives.
"""
import unittest

from coin_identity_resolver import resolve_coin_identity


def best(text):
    r = resolve_coin_identity(text)
    return r, (r.get("best") or {})


class BullionSeriesIdentity(unittest.TestCase):
    def assert_coin(self, text, country, currency, value, status="resolved"):
        r, b = best(text)
        self.assertEqual(r["status"], status, text)
        self.assertEqual(b.get("country_code"), country, text)
        self.assertEqual(b.get("currency_code"), currency, text)
        self.assertAlmostEqual(float(b.get("denomination_value")), value, msg=text)

    def test_silver_eagle_is_one_dollar(self):
        self.assert_coin("American Silver Eagle 1 oz 2020", "US", "USD", 1)
        self.assert_coin("Silver Eagle 2021", "US", "USD", 1)
        self.assert_coin("USA 1 dollar 2020 silver eagle", "US", "USD", 1)

    def test_gold_eagle_face_follows_weight(self):
        self.assert_coin("Gold Eagle 1 oz 2020", "US", "USD", 50)
        self.assert_coin("American Gold Eagle 1/2 oz 2017", "US", "USD", 25)
        self.assert_coin("American Gold Eagle 1/4 oz 2018", "US", "USD", 10)
        self.assert_coin("American Gold Eagle 1/10 oz 2019", "US", "USD", 5)
        self.assert_coin("USA 5 dollars gold eagle 2020", "US", "USD", 5)

    def test_gold_eagle_without_weight_needs_review(self):
        r, b = best("Gold Eagle 2020")
        self.assertEqual(r["status"], "review")

    def test_eagle_without_metal_is_ambiguous_never_ten_dollars(self):
        r, b = best("American Eagle 1 oz 2020")
        self.assertEqual(r["status"], "review")
        values = sorted(float(c["denomination_value"]) for c in r["candidates"] if c["country_code"] == "US")
        self.assertEqual(values, [1.0, 50.0])

    def test_historic_eagles_unchanged(self):
        self.assert_coin("USA 10 dollars 1907 eagle", "US", "USD", 10)
        self.assert_coin("USA 10 dollars gold eagle 1907", "US", "USD", 10)
        self.assert_coin("USA 20 dollars 1924 double eagle", "US", "USD", 20)
        self.assert_coin("USA 5 dollars 1909 half eagle", "US", "USD", 5)
        r, _ = best("coin with an eagle 1986")
        self.assertNotEqual(r["status"], "resolved")

    def test_other_series(self):
        self.assert_coin("Canada maple leaf 1 oz silver 2020", "CA", "CAD", 5)
        self.assert_coin("Maple Leaf gold 1/4 oz 2019", "CA", "CAD", 10)
        self.assert_coin("Britannia 1 oz silver 2021", "GB", "GBP", 2)
        self.assert_coin("Britannia gold 1 oz 2020", "GB", "GBP", 100)
        self.assert_coin("Wiener Philharmoniker 1 oz Silber 2022", "AT", "EUR", 1.5)
        self.assert_coin("Philharmoniker gold 1/10 oz 2021", "AT", "EUR", 10)
        self.assert_coin("Austria 1.5 euro philharmoniker", "AT", "EUR", 1.5)

    def test_non_bullion_untouched(self):
        self.assert_coin("Greece 2 euro 2022", "GR", "EUR", 2)


if __name__ == "__main__":
    unittest.main()
