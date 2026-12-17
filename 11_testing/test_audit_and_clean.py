"""Small hand-calculated examples for the cleaning and KPI contract."""

import importlib.util
import unittest
from pathlib import Path

import pandas as pd

path = Path(__file__).resolve().parents[1] / "06_python/scripts/audit_and_clean.py"
spec = importlib.util.spec_from_file_location("audit_and_clean", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class CleaningContractTests(unittest.TestCase):
    def test_money_never_rounds_or_invents_values(self):
        self.assertEqual(audit.cents("19.90"), 1990)
        self.assertEqual(audit.cents("0"), 0)
        self.assertEqual(audit.cents("0.29"), 29)
        for value in [pd.NA, "invalid", "1.001", "-2.00", "Infinity", "NaN"]:
            self.assertTrue(pd.isna(audit.cents(value)))

    def test_lateness_uses_calendar_dates_and_excludes_invalid_records(self):
        orders = pd.DataFrame({
            "order_status": ["delivered"] * 5 + ["canceled"],
            "order_purchase_timestamp": pd.to_datetime(["2018-01-01"] * 6),
            "order_delivered_customer_date": pd.to_datetime([
                "2018-01-10 23:59:00", "2018-01-11 00:01:00", None,
                "2017-12-31 12:00:00", "2018-01-02 00:00:00", "2018-01-11 00:00:00"]),
            "order_estimated_delivery_date": pd.to_datetime([
                "2018-01-10", "2018-01-10", "2018-01-10", "2018-01-10", "2017-12-30", "2018-01-10"]),
        })
        _, eligible, late, days = audit.delivery_features(orders)
        self.assertEqual(eligible.tolist(), [True, True, False, False, False, False])
        self.assertFalse(late.iloc[0])
        self.assertTrue(late.iloc[1])
        self.assertTrue(late.iloc[2:].isna().all())
        self.assertTrue(pd.isna(days.iloc[3]))
        self.assertAlmostEqual(audit.rate(late.fillna(False).sum(), eligible.sum()), 50.0)

    def test_review_average_weights_orders_equally(self):
        reviews = pd.DataFrame({"order_id": ["a", "a", "b", "c", "d"],
                                "review_score": [1, 3, 5, 0, None]})
        summary = audit.order_review_summary(reviews)
        self.assertEqual(set(summary["order_id"]), {"a", "b"})
        self.assertEqual(summary["order_review_score"].mean(), 3.5)

    def test_unavailable_rate_is_not_zero(self):
        self.assertIsNone(audit.rate(0, 0))
        self.assertEqual(audit.rate(0, 5), 0)


if __name__ == "__main__":
    unittest.main()
