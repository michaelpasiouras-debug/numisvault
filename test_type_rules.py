"""Type rules: specs shared by a whole coin type, each with a cited source."""
import json
import unittest

import numisvault_backend as b


def spec(**coin):
    return b.local_coin_spec_match(coin) or {}


class TypeRules(unittest.TestCase):
    def test_every_rule_cites_a_source(self):
        rules = json.load(open("coin_type_rules.json", encoding="utf-8"))["rules"]
        self.assertTrue(rules)
        for r in rules:
            self.assertTrue(r.get("source") and r.get("source_url", "").startswith("https://"), r["id"])
            self.assertIsInstance(r.get("verified"), bool, r["id"])

    def test_us_silver_era_boundaries(self):
        self.assertEqual(spec(country="United States", denom="0.25 dollar", year="1964").get("composition"), "Silver (.900)")
        self.assertNotIn("Silver", spec(country="United States", denom="25 cent", year="1965").get("composition") or "")
        self.assertEqual(spec(country="United States", denom="0.5 dollar", year="1967").get("composition"), "Silver (.400), clad")
        self.assertEqual(spec(country="United States", denom="1 dollar", year="1921").get("weight_g"), 26.73)
        self.assertEqual(spec(country="United States", denom="10 cent", year="1960").get("composition"), "Silver (.900)")

    def test_year_required_for_us_silver(self):
        self.assertEqual(b.type_rule_spec_match({"country": "United States", "denom": "0.25 dollar"}), None)

    def test_euro_rules_are_euro_only(self):
        r = b.type_rule_spec_match({"country": "Austria", "denom": "2 euro", "year": "2015"})
        self.assertEqual((r or {}).get("weight_g"), 8.5)
        self.assertIsNone(b.type_rule_spec_match({"country": "Netherlands", "denom": "25 cent", "year": "1980"}))
        self.assertIsNone(b.type_rule_spec_match({"country": "Switzerland", "denom": "2 euro", "year": "2015"}))

    def test_precious_collector_issues_excluded(self):
        self.assertIsNone(b.type_rule_spec_match({"country": "Austria", "denom": "2 euro", "year": "2015",
                                                  "raw": "2 euro ασημένιο"}))

    def test_subunits_are_hundredths_in_spec_lookup(self):
        # "10 lepton" (drachma era) must never be read as 10 drachmai.
        self.assertEqual(b._spec_denom_value("10 lepton"), 0.1)
        self.assertEqual(b._spec_denom_value("50 lepta"), 0.5)
        self.assertEqual(b._spec_denom_value("10 pfennig"), 0.1)
        self.assertEqual(b._spec_denom_value("5 cent"), 0.05)
        self.assertEqual(b._spec_denom_value("10 drachmai"), 10.0)
        self.assertEqual(b._spec_denom_value("50 pence"), 50.0)  # pre-decimal sterling untouched


if __name__ == "__main__":
    unittest.main()
