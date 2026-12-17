import unittest

import pandas as pd

from funding_data import REGISTRY, parse_series, snapshot, spread_series


class FundingDataTests(unittest.TestCase):
    def test_explicit_units_even_for_small_values(self):
        data = parse_series("observation_date,WLRRAFOIAL\n2026-01-07,50000\n", REGISTRY["foreign"])
        self.assertEqual(data.iloc[0], 50)
        data = parse_series("observation_date,RRPONTSYD\n2026-01-07,500\n", REGISTRY["onrrp"])
        self.assertEqual(data.iloc[0], 500)

    def test_missing_and_lag(self):
        cfg = REGISTRY["reserves"]
        data = parse_series("DATE,WRBWFRBL\n2026-01-07,2000000\n2026-01-14,.\n2026-01-21,2100000\n", cfg)
        snap = snapshot(data, cfg, "2026-01-21")
        self.assertEqual(snap["value"], 2000)
        self.assertIsNone(snap["change"])
        self.assertEqual(snapshot(data, cfg, "2026-01-22")["change"], 100)
        self.assertIsNone(snapshot(data, cfg, "2020-01-01"))

    def test_spreads_match_observation_dates(self):
        left = pd.Series([4.1, 4.2], index=pd.to_datetime(["2026-01-07", "2026-01-08"]))
        right = pd.Series([4.0], index=pd.to_datetime(["2026-01-07"]))
        spread = spread_series({"a": {"hist": left}, "b": {"hist": right}}, "a", "b")
        self.assertEqual(len(spread), 1)
        self.assertAlmostEqual(spread.iloc[0], 10)
        self.assertTrue(spread_series({}, "a", "b").empty)

    def test_z_excludes_latest_change(self):
        index = pd.date_range("2020-01-01", periods=41)
        series = pd.Series([float(i * i) for i in range(41)], index=index)
        snap = snapshot(series, REGISTRY["onrrp"], index[-1])
        diffs = series.diff().dropna()
        expected = (diffs.iloc[-1] - diffs.iloc[:-1].mean()) / diffs.iloc[:-1].std()
        self.assertAlmostEqual(snap["z"], expected)


if __name__ == "__main__":
    unittest.main()
