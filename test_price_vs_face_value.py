"""MA-Shops rows: the item price is the amount right before shipping.

Live QA run #146 (14 Dec 2026): the same two Erasmus offers were priced
3,40 EUR and 5,00 EUR by one query and 2,00 EUR by another, because the
parser took the FIRST euro amount in the row, the face value "2 €" in the
listing subtitle. "€2 2022" could even become 22022 EUR.
"""
import unittest

import numisvault_backend as b

ROWS = [
    ("Grèce GREECE - 2 EURO 2022 - 35 YEARS OF THE ERASMUS PROGRAM",
     "Grèce GREECE - 2 EURO 2022 - 35 YEARS OF THE ERASMUS PROGRAM Grèce 2 € commémorative "
     "GREECE - 2 EURO 2022 - 35 YEARS OF THE ERASMUS PROGRAM XF/UNC numisaisne FR View item "
     "2 € 2022 XF/UNC 3,40 EUR + 7,50 EUR shipping Delivery: 5 - 8 days Add to cart", 3.40, 7.50),
    ("2022 Greece Erasmus Program 2 Euro Coin",
     "2022 Greece Erasmus Program 2 Euro Coin €22022 Greece Erasmus Program 2 Euro Coin "
     "Uncirculated remysaid FR View item €2 2022 Uncirculated 5,00 EUR + 8,90 EUR shipping "
     "Delivery: 5 - 8 days Add to cart", 5.00, 8.90),
    ("Sachsen 10 Mark 1912",
     "Sachsen Friedrich August III. Sachsen 10 Mark 1912 BU Beutler DE View item 10 Mark 1912 BU "
     "1150,00 EUR + 15,90 EUR shipping Delivery: 5 - 8 days Add to cart", 1150.00, 15.90),
    ("Cook Islands 10 dollars",
     "Cook Islands 10 dollars 100 Years Titanic Coinsberg LT View item 10 dollars 2012 Proof "
     "365,94 EUR free shipping Delivery: 5 - 8 days Add to cart", 365.94, 0.0),
    ("1 Euro 2002 Deutschland",
     "1 Euro 2002 Deutschland View item 1 € 2002 bfr 4,00 EUR 2,50 EUR + 5,00 EUR shipping Add to cart",
     2.50, 5.00),
    ("Greece 2 euro",
     "Greece 2 € 2022 View item 2 € 2022 UNC 3,40 EUR (ca. 3,95 USD) + 7,50 EUR shipping", 3.40, 7.50),
    ("Greece 2 euro no shipping", "Greece 2 € 2022 View item 2 € 2022 UNC 3,40 EUR Add to cart", 3.40, None),
    ("Explicit label", "Some coin 2 € Price: 7,00 EUR shipping: 3,00 EUR", 7.00, 3.00),
    ("Whole euro price", "Greece 5 € 2022 View item 5 € 2022 150 EUR + 9,00 EUR shipping", 150.0, 9.0),
]


class PriceVsFaceValue(unittest.TestCase):
    def test_rows(self):
        for title, text, price, shipping in ROWS:
            with self.subTest(title=title):
                r = b.extract_prices_with_shipping(text, title)
                self.assertIsNotNone(r)
                self.assertAlmostEqual(r[0], price)
                if shipping is None:
                    self.assertIsNone(r[1])
                else:
                    self.assertAlmostEqual(r[1], shipping)


if __name__ == "__main__":
    unittest.main()
