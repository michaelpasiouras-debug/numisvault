"""MA-Shops item-page specs: a precious metal must come from the coin itself.

Before: "Material: Nickel" was not recognized, so the parser scanned the whole
page and took "Silver" from the site menu / related items. A nickel 10 Lepta
1912 was stored as silver. The English word "or" was also read as French
"or" (gold).
"""
import unittest

import numisvault_backend as b

NAV = "<nav>Gold coins | Silver coins | Medals</nav>"


def specs(html):
    return b.extract_mashops_physical_specs_from_html(html) or {}


class MashopsSpecExtraction(unittest.TestCase):
    def test_declared_base_metal_wins_over_page_noise(self):
        s = specs(f"<html><title>Greece 10 Lepta 1912</title><body>{NAV}"
                  "<h1>Griechenland 10 Lepta 1912</h1><p>Material: Nickel</p>"
                  "<p>Weight: 4.00 g</p><p>Diameter: 21.00 mm</p>"
                  "<div>Related: 5 Drachmai 1876 Silver 900/1000</div></body></html>")
        self.assertEqual(s["composition"], "Nickel")
        self.assertIsNone(s["primary_metal"])
        self.assertIsNone(s["fineness_per_mille"])
        self.assertEqual((s["weight_g"], s["diameter_mm"]), (4.0, 21.0))

    def test_hyphenated_base_metal(self):
        s = specs("<html><body><h1>X</h1><p>Material: Copper-nickel</p><p>Weight: 6 g</p></body></html>")
        self.assertEqual(s["composition"], "Copper-Nickel")
        self.assertIsNone(s["primary_metal"])

    def test_silver_label_unchanged(self):
        s = specs("<html><body><h1>Greece 5 Drachmai 1876</h1><p>Material: Silver</p>"
                  "<p>Weight: 25.00 g</p><p>Fineness: 900 ‰ (22.50 g fine)</p>"
                  "<p>Diameter: 37.00 mm</p></body></html>")
        self.assertEqual(s["primary_metal"], "Silver")
        self.assertEqual(s["fineness_per_mille"], 900)
        self.assertEqual(s["composition"], "Silver (.900)")

    def test_unlabelled_page_ignores_menus(self):
        s = specs(f"<html><body>{NAV}<h1>Griechenland 10 Lepta 1912</h1><p>Weight: 4.00 g</p></body></html>")
        self.assertIsNone(s.get("primary_metal"))
        self.assertIsNone(s.get("composition"))

    def test_unlabelled_page_uses_item_heading(self):
        s = specs("<html><body><h1>Österreich 1 Taler 1780 Silber</h1><p>Weight: 28.0 g</p></body></html>")
        self.assertEqual(s["primary_metal"], "Silver")

    def test_english_or_is_not_gold(self):
        s = specs("<html><body><h1>10 Lepta 1912 VF or better</h1><p>Weight: 4 g</p></body></html>")
        self.assertIsNone(s.get("primary_metal"))


if __name__ == "__main__":
    unittest.main()
