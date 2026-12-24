"""Unit tests for the portfolio engine (run: .venv/bin/python -m unittest discover -s tests)."""
import unittest

import numpy as np
import pandas as pd

from portfolio.engine import metrics_for, rebalance_dates, simulate


def prices(data, start="2020-01-01"):
    idx = pd.bdate_range(start, periods=len(next(iter(data.values()))))
    return pd.DataFrame(data, index=idx)


class EngineTests(unittest.TestCase):
    def test_buy_and_hold_single_asset_matches_price_ratio(self):
        p = prices({"A": [1.0, 1.5, 0.75, 2.0]})
        v = simulate(p, {"A": 100}, "none", capital=1000)
        self.assertAlmostEqual(v.iloc[-1], 2000.0)
        self.assertAlmostEqual(v.iloc[0], 1000.0)

    def test_weights_must_sum_to_100(self):
        p = prices({"A": [1.0, 1.1], "B": [1.0, 0.9]})
        with self.assertRaises(ValueError):
            simulate(p, {"A": 50, "B": 40}, "none")

    def test_annual_rebalance_resets_weights(self):
        # two assets that double/halve each year: after rebalance the split is back to 50/50
        idx = pd.to_datetime(["2020-12-31", "2021-01-04", "2021-12-31", "2022-01-03"])
        p = pd.DataFrame({"A": [1.0, 2.0, 2.0, 4.0], "B": [1.0, 0.5, 0.5, 0.25]}, index=idx)
        dates = rebalance_dates(p.index, "annual")
        self.assertIn(pd.Timestamp("2022-01-03"), dates)
        v = simulate(p, {"A": 50, "B": 50}, "annual", capital=100)
        # 2021-01-04 (rebalance at close): 50*2 + 50*0.5 = 125 -> reset to 62.5/62.5 (units 31.25 A, 125 B)
        # 2021-12-31 prices A=2, B=0.5 -> 62.5 + 62.5 = 125
        self.assertAlmostEqual(v.loc["2021-12-31"], 125.0)
        # 2022-01-03 rebalance at prices A=4, B=0.25: 31.25*4 + 125*0.25 = 156.25 (no change from rebalancing)
        self.assertAlmostEqual(v.loc["2022-01-03"], 156.25)

    def test_quarterly_and_monthly_counts(self):
        idx = pd.bdate_range("2021-01-01", "2021-12-31")
        self.assertEqual(len(rebalance_dates(idx, "monthly")), 11)
        self.assertEqual(len(rebalance_dates(idx, "quarterly")), 3)
        self.assertEqual(rebalance_dates(idx, "none"), [])

    def test_max_drawdown_and_cagr(self):
        idx = pd.bdate_range("2020-01-01", periods=3, freq="365D")
        v = pd.Series([100.0, 50.0, 100.0], index=idx)
        m = metrics_for(v)
        self.assertAlmostEqual(m["최대낙폭(MDD)"], -0.5)
        self.assertAlmostEqual(m["총수익률"], 0.0)


if __name__ == "__main__":
    unittest.main()
