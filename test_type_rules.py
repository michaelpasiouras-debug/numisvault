"""Type rules: specs shared by a whole coin type, each with a cited source."""
import json
import sqlite3
import unittest
from unittest.mock import MagicMock, patch

import numisvault_backend as b


def spec(**coin):
    return b.local_coin_spec_match(coin) or {}


class TypeRules(unittest.TestCase):
    def test_every_rule_cites_a_source(self):
        with open("coin_type_rules.json", encoding="utf-8") as f:
            rules = json.load(f)["rules"]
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


class GreekSpecs(unittest.TestCase):
    def test_silver_changes_by_issue(self):
        for value, year, grams, fineness, fine_g in [
            (10, 1930, 7, 500, 3.5), (20, 1930, 11.31, 500, 5.655),
            (20, 1960, 7.5, 835, 6.2625), (30, 1963, 18, 835, 15.03),
            (30, 1964, 12, 835, 10.02),
        ]:
            with self.subTest(value=value, year=year):
                hit = spec(country="Ελλάδα", denom=f"{value} δραχμές", year=year, raw="ασημένιο")
                self.assertEqual(hit["primary_metal"], "Silver")
                self.assertEqual(hit["weight_g"], grams)
                self.assertEqual(hit["fineness_per_mille"], fineness)
                self.assertAlmostEqual(hit["fine_metal_g"], fine_g)
                self.assertTrue(b._spec_is_sufficient(hit))

    def test_currency_and_unit_boundaries(self):
        for label, year, weight in [
            ("1/2 δραχμή", 1834, 2.238), ("1 lepto", 1857, 1),
            ("10 lepton", 1912, 4), ("20 λεπτά", 1976, 1.3),
            ("20 Greek drachma", 1976, 11), ("20 drachmai", 1990, 7),
            ("1 δραχμή", 2000, 2.75), ("2 GRD", 2000, 3.75),
            ("1 euro", 2002, 7.5), ("10 lepta", 2002, 4.1),
        ]:
            with self.subTest(label=label, year=year):
                self.assertEqual(spec(country="Greece", denom=label, year=year)["weight_g"], weight)
        self.assertNotIn("fine_metal_g", spec(country="Greece", denom="20 drachmai", year=1990))
        self.assertFalse(spec(country="Greece", denom="1 drachma", year=2000, currency_code="EUR"))
        self.assertFalse(spec(country="Greece", denom="1 drachma", year=2002))
        self.assertFalse(spec(country="Greece", denom="20", year=1960))
        self.assertFalse(spec(country="Cyprus", denom="20 drachma", year=1960))

    def test_uncertain_or_incompatible_issue_is_not_filled(self):
        for year in (None, "", "1963-1964", "1964?", 1962):
            self.assertFalse(spec(country="Greece", denom="30 drachma", year=year))
        self.assertFalse(spec(country="Greece", denom="20 drachma", year=1962))
        self.assertFalse(spec(country="Greece", denom="10 lepta", year=1922))
        self.assertFalse(spec(country="Greece", denom="10 drachmai", year=1973))
        for term in ("Πήγασος", "Pegasus"):
            self.assertEqual(spec(country="Greece", denom="10 drachmai", year=1973,
                                  theme=term)["weight_g"], 7.5)
        for raw in ("silver plated", "δοκίμιο", "αντίγραφο", "Gold", "χαρτονόμισμα",
                    "coin set", "Greece 20 drachmai 1930", "10 lepta 1960", "10 & 20 lepta"):
            with self.subTest(raw=raw):
                self.assertFalse(spec(country="Greece", denom="20 drachmai", year=1960, raw=raw))
        self.assertFalse(spec(country="Greece", denom="1 drachma", year=2000, raw="silver"))
        self.assertFalse(spec(country="GR", denom="30 drachma", year=1963, raw="wedding"))
        self.assertFalse(spec(country="Greece", denom="30 drachma", year=1964, raw="KM#86"))
        self.assertFalse(spec(country="Greece", denom="30 drachma", year=1964, raw="bronze"))
        exact = spec(country="GR", denom="10 drachmai", year=1973, catalogIds={"KM": "110"})
        self.assertEqual(exact["weight_g"], 7.5)

    def test_lookup_completes_partial_database_hit_without_external_requests(self):
        with patch.object(b, "pg_coin_spec_match", return_value={"composition": "Silver"}), \
             patch.object(b, "mashops_spec_fallback") as ma, \
             patch.object(b, "numista_search") as numista, \
             patch.object(b, "persist_mashops_spec") as persist:
            client = b.app.test_client()
            hit = client.post("/api/coin-lookup", json={
                "raw_query": "Ελλάδα 30 δραχμές 1963 ασημένιο"}).get_json()
            self.assertEqual(hit["provider"], "local")
            self.assertEqual(hit["match"]["fine_metal_g"], 15.03)
            self.assertTrue(hit["match"]["url"].startswith("https://"))
            ma.assert_not_called()
            numista.assert_not_called()
            persist.assert_not_called()

    def test_db_filters_currency_before_ranking(self):
        # Exercise the SELECT against two competing records without a live DB.
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("""create table coin_specs (country, currency_code, denomination_value,
            composition_text, primary_metal, fineness_per_mille, weight_g, diameter_mm,
            fine_metal_g, confidence, source_priority, verified, variant, year_from, year_to)""")
        db.executemany("""insert into coin_specs
            (country, currency_code, denomination_value, composition_text, weight_g, source_priority)
            values ('Greece', ?, 1, ?, ?, ?)""",
            [("EUR", "Bimetallic", 7.5, 10), ("GRD", "Copper", 2.75, 1)])
        conn = MagicMock()
        cur = conn.cursor.return_value.__enter__.return_value
        rows = db.cursor()
        cur.execute.side_effect = lambda sql, params: rows.execute(sql.replace("%s", "?"), params)
        cur.fetchone.side_effect = rows.fetchone
        with patch.object(b, "DATABASE_URL", "offline"), patch.object(b, "_get_pg_connection", return_value=conn), \
             patch.object(b, "_release_pg_connection"):
            result = b.pg_coin_spec_match({"country":"Greece", "denom":"1 drachma", "year":2000})
            self.assertEqual(result["weight_g"], 2.75)

    def test_raw_query_remains_a_guard_for_structured_auction_requests(self):
        with patch.object(b, "pg_coin_spec_match", return_value=None):
            response = b.app.test_client().post("/api/coin-lookup", json={
                "coin": {"countryEN": "Greece", "denom": "30 drachma", "year": 1963},
                "raw_query": "Greece 30 drachmai 1963 gold", "fast": True})
            self.assertIsNone(response.get_json()["match"])

    def test_no_overlapping_grd_specs_or_unbounded_dates(self):
        issued = set()
        for rule in b._TYPE_RULES["rules"]:
            if rule.get("currency") != "GRD":
                continue
            self.assertEqual(rule["year_from"], min(rule["years"]))
            self.assertEqual(rule["year_to"], max(rule["years"]))
            self.assertGreater(rule["weight_g"], 0)
            self.assertGreater(rule["diameter_mm"], 0)
            for year in rule["years"]:
                key = (rule["denomination"], year)
                self.assertNotIn(key, issued, rule["id"])
                issued.add(key)


if __name__ == "__main__":
    unittest.main()
