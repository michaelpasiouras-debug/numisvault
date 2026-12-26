"""2-euro commemoratives of other euro countries match dealers' own languages."""
import collections
import io
import itertools
import json
import os
import unittest
from contextlib import redirect_stdout

os.environ.pop("DATABASE_URL", None)

import numisvault_backend as b
from coin_photo import year_from_theme

HERE = os.path.dirname(os.path.abspath(b.__file__))
CASES = [
    ("Germany", "holstentor", 2006, "Deutschland 2 Euro 2006 Schleswig-Holstein A st", True),
    ("Germany", "neuschwanstein", 2012, "Allemagne 2 Euro 2012 Bavière D UNC", True),
    ("Germany", "neuschwanstein", 2012, "Deutschland 2 Euro 2012 10 Jahre Euro-Bargeld F", False),
    ("Germany", "berlin wall", 2019, "Deutschland 2 Euro 2019 30 Jahre Mauerfall J", True),
    ("Germany", "berlin wall", 2019, "Deutschland 2 Euro 2019 Bundesrat J", False),
    ("Netherlands", "treaty of rome", 2007, "Niederlande 2 Euro 2007 Römische Verträge", True),
    ("Belgium", "schengen", 2005, "Belgien 2 Euro 2005 Belgisch-Luxemburgische Wirtschaftsunion", True),
    ("Croatia", "pula", 2025, "Kroatien 2 Euro 2025 Pula Arena", True),
    ("Italy", "galileo galilei", 2014, "Italien 2 Euro 2014 200 Jahre Carabinieri", False),
    ("Italy", "leonardo da vinci", 2019, "Italie 2 Euro 2019 Léonard de Vinci", True),
    ("France", "european flag", 2015, "Frankreich 2 Euro 2015 30 Jahre Europaflagge", True),
    ("France", "european flag", 2015, "Frankreich 2 Euro 2015 Fest der Föderation", False),
]


def keeps(country, theme, year, title):
    raw = f"{country} 2 euro {theme} {year}"
    payload = {"raw_query": raw, "coin": {"raw": raw, "country": country, "denom": "2 euro", "year": year, "theme": theme}}
    with redirect_stdout(io.StringIO()):
        return b.passes_hard_filter(title, payload)


class ForeignCommemoratives(unittest.TestCase):
    def test_listings(self):
        for country, theme, year, title, expected in CASES:
            with self.subTest(theme=theme, title=title):
                self.assertEqual(keeps(country, theme, year, title), expected)

    def test_issues_of_one_year_never_share_a_name(self):
        with open(os.path.join(HERE, "coin_issue_database.json"), encoding="utf-8") as f:
            issues = json.load(f)["issues"]
        groups = collections.defaultdict(list)
        for i in issues:
            groups[i["country_code"], i["denomination_value"], i["year"]].append(i)
        for key, group in groups.items():
            for x, y in itertools.permutations(group, 2):
                if x["canonical_title"] == y["canonical_title"]:
                    continue
                for a, c in itertools.product(x.get("aliases") or [], y.get("aliases") or []):
                    self.assertNotIn(b.norm(c), b.norm(a), (key, a, c))

    def test_ordinal_is_not_a_year(self):
        from coin_identity_resolver import resolve_coin_identity
        d = resolve_coin_identity("Germany 2 euro 2023 1275th Birthday of Charlemagne")
        self.assertEqual((d["status"], d["best"]["year"]), ("resolved", 2023))

    def test_year_only_when_the_theme_is_unique(self):
        for country, title, year in (("Germany", "2 Euro Holstentor", 2006), ("Germany", "2 Euro Hamburg", None),
                                     ("Belgium", "2 Euro Atomium", 2006), ("Italy", "2 Euro Constitution", None),
                                     ("Netherlands", "2 Euro Treaty of Rome", 2007), ("Germany", "2 Euro", None)):
            with self.subTest(country=country, title=title):
                self.assertEqual(year_from_theme(country, title), year)


if __name__ == "__main__":
    unittest.main()
