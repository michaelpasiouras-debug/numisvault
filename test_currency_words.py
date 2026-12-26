"""Approved hard-filter vocabulary (26 Dec 2026): missing currency words only.

Value, country and year stay exactly as strict as before.
"""
import os
import unittest

os.environ.pop("DATABASE_URL", None)

import numisvault_backend as b

KEEP = [("5 Mexican peso", "Mexiko 5 Pesos 1953"), ("5 South African rand", "Südafrika 5 Rand 1994"),
        ("2 Ukrainian hryvnia", "Ukraine 2 Griwna 2005"), ("5 Austro-Hungarian krone", "Österreich 5 Kronen 1909"),
        ("1 Austrian gulden", "Austria 1 Florin 1878"), ("1 Russian ruble", "Russland 1 Rubel 1912"),
        ("1 pound sterling", "Grossbritannien 1 Pfund 1983"), ("5 Swiss franc", "Switzerland 5 Swiss Francs 1968"),
        ("5 Australian dollar", "Australia 5 Australian Dollars 1990"), ("5 Swiss franc", "Schweiz 5 Franken 1968")]
REJECT = [("5 Mexican peso", "Mexiko 10 Pesos 1953"), ("5 Mexican peso", "Mexiko 5 Centavos 1953"),
          ("5 Mexican peso", "Philippines 5 Pesetas 1900"), ("5 Austro-Hungarian krone", "Österreich 5 Korun 1909"),
          ("1 Austrian gulden", "Austria 2 Florin 1878"), ("1 Russian ruble", "Russland 1 Kopeck 1912"),
          ("1 pound sterling", "Germany 1 Pfennig 1983"), ("5 Swiss franc", "Switzerland 5 Swiss Rappen 1968"),
          ("5 Swiss franc", "Lot 5 Swiss and French Francs 1968"), ("2 euro", "Greece 2 Greek Drachmai 2002")]


class CurrencyWords(unittest.TestCase):
    def test_same_denomination(self):
        for target, title in KEEP:
            with self.subTest(target=target, title=title):
                self.assertTrue(b.denomination_matches(target, title))

    def test_other_denominations_still_rejected(self):
        for target, title in REJECT:
            with self.subTest(target=target, title=title):
                self.assertFalse(b.denomination_matches(target, title))


if __name__ == "__main__":
    unittest.main()
