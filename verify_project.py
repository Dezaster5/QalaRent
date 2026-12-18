"""Check the hand-in files from the project folder. Run with Python 3.12."""

from hashlib import sha256
import json
import re
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
DATA = ROOT / "data" / "processed"


class CheckResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rent = pd.read_csv(DATA / "rent_monthly.csv")
        cls.study = cls.rent[cls.rent.year.between(2019, 2025)]
        cls.results = json.loads((DATA / "results.json").read_text(encoding="utf-8"))
        html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
        payload = html.split('id="rent-data">', 1)[1].split("</script>", 1)[0]
        cls.dashboard = json.loads(payload)

    def test_original_files(self):
        manifest = pd.read_csv(RAW / "manifest.csv")
        self.assertEqual(len(manifest), 119)
        self.assertEqual(manifest.month.tolist(), sorted(self.rent.month.unique()))
        for row in manifest.itertuples():
            self.assertEqual(sha256((RAW / row.file).read_bytes()).hexdigest(), row.sha256)

    def test_city_months_and_lags(self):
        self.assertEqual(len(self.rent), 357)
        self.assertEqual(len(self.study), 252)
        self.assertFalse(self.rent.duplicated(["month", "city"]).any())
        self.assertTrue(self.rent.groupby("month").city.nunique().eq(3).all())
        self.assertFalse(self.rent[["rent_index", "rent_kzt_m2"]].isna().any().any())
        np.testing.assert_allclose(self.rent.rent_index - 100, self.rent.change_pct, atol=1e-6)
        np.testing.assert_array_equal(self.rent.rent_index > 100, self.rent.rose)
        for _, rows in self.rent.groupby("city"):
            earlier = rows.change_pct.shift()
            np.testing.assert_allclose(earlier, rows.last_change)
            np.testing.assert_allclose(earlier.rolling(3).mean(), rows.last_three_change, atol=1e-9)
            np.testing.assert_allclose(rows.rent_kzt_m2.shift(), rows.last_rent)

    def test_calendar_and_new_observation(self):
        for period, cells in self.dashboard["calendars"].items():
            first, last = map(int, period.split("–"))
            window = self.rent[self.rent.year.between(first, last)]
            self.assertEqual(len(cells), 36)
            for cell in cells:
                group = window[(window.city == cell["city"]) & (window.month_number == cell["month_number"])]
                self.assertEqual(cell["years"], last - first + 1)
                self.assertEqual(cell["rises"], (group.rent_index > 100).sum())
                self.assertAlmostEqual(cell["median_change"], group.change_pct.median())
        october = self.rent[(self.rent.city == "Shymkent") & (self.rent.month_number == 10)]
        self.assertTrue(october[october.year.between(2019, 2025)].rose.eq(1).all())
        self.assertEqual(october[october.year == 2026].change_pct.item(), -1.5)
        recent = self.rent[self.rent.month == "2026-11"].sort_values("city")
        self.assertEqual((recent.rent_kzt_m2 * 45).tolist(), [280170, 282645, 203940])

    def test_two_separate_test_periods(self):
        scores = self.results["models"]
        for name, start, end, metrics in [
            ("test_predictions.csv", "2024-01", "2025-12", scores),
            ("update_predictions.csv", "2026-01", "2026-11", scores["update"]),
        ]:
            rows = pd.read_csv(DATA / name)
            expected = self.rent[self.rent.month.between(start, end)]
            self.assertEqual(len(rows), len(expected))
            self.assertEqual(list(zip(rows.date, rows.city)), list(zip(expected.date, expected.city)))
            np.testing.assert_allclose(rows.change_pct, expected.change_pct)
            mae = (rows.prediction - rows.change_pct).abs().mean()
            self.assertAlmostEqual(mae, metrics["regression"]["mae"])
            self.assertAlmostEqual(rows.change_pct.abs().mean(), metrics["regression_baseline"]["mae"])
            hits = ((rows.predicted_rise == 1) & (rows.rose == 1)).sum()
            f1 = 2 * hits / (rows.predicted_rise.sum() + rows.rose.sum())
            self.assertAlmostEqual(f1, metrics["classification"]["f1"])

    def test_renter_and_project_views(self):
        directory = ROOT / "dashboard"
        html = (directory / "index.html").read_text(encoding="utf-8")
        menus = {
            "appNav": ["overview", "calendar", "planner"],
            "studyNav": ["research", "calculations", "charts", "tests", "models"],
        }
        for name, screens in menus.items():
            nav = html.split(f'<nav id="{name}"', 1)[1].split("</nav>", 1)[0]
            self.assertEqual(re.findall(r'href="#([a-z]+)"', nav), screens)
            for screen in screens:
                self.assertEqual(html.count(f'<section id="{screen}" class="screen"'), 1)
        tools = html.split('<section id="overview"', 1)[1].split('<section id="research"', 1)[0]
        self.assertNotRegex(tools, r"(?i)bootstrap|p-value|ROC AUC|regression|CSV|median")
        for local in re.findall(r'(?:href|src)="([^"#]+)"', html):
            if not local.startswith("https://"):
                self.assertTrue((directory / local).is_file(), local)

    def test_dashboard_and_report(self):
        self.assertEqual(self.dashboard["tests"], self.results["tests"])
        self.assertEqual(self.dashboard["models"], self.results["models"])
        self.assertEqual(len(self.dashboard["monthly"]), len(self.rent))
        for shown, row in zip(self.dashboard["monthly"], self.rent.itertuples()):
            self.assertEqual((shown["city"], shown["month"]), (row.city, row.month))
            self.assertEqual(shown["rent"], row.rent_kzt_m2)
            self.assertEqual(shown["index_cell"], row.index_cell)
            self.assertEqual(shown["file"], row.file)
        figures = ROOT / "reports" / "figures"
        self.assertEqual(len(list(figures.glob("*.png"))), 8)
        self.assertTrue((ROOT / "reports" / "Final_Report.pdf").read_bytes().startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
