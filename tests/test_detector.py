import unittest

import pandas as pd
from pandas.testing import assert_frame_equal

from detect_mules import features, score


class ScoringTest(unittest.TestCase):
    def test_labels_do_not_affect_score_and_future_credits_do_not_match(self):
        accounts = pd.DataFrame({"account_id": ["A", "B"], "account_age_days": [200, 20]})
        tx = pd.DataFrame([
            ("1", "A", "X", 100, "2026-01-01T01:00:00Z"),
            ("2", "X", "A", 100, "2026-01-01T02:00:00Z"),
            ("3", "A", "Y", 90, "2026-01-01T03:00:00Z"),
        ], columns=["txn_id", "sender", "receiver", "amount", "timestamp"])
        tx["timestamp"] = pd.to_datetime(tx.timestamp)
        baseline = score(features(accounts, tx))
        altered = score(features(accounts.assign(role="mule", is_mule=1), tx))
        assert_frame_equal(baseline, altered)
        self.assertEqual(baseline.loc["A", "median_hold_hours"], 1)
        self.assertEqual(baseline.loc["A", "median_mirror_ratio"], 0.9)
        self.assertTrue(pd.isna(baseline.loc["B", "median_hold_hours"]))
        self.assertFalse(baseline.loc["B", "flagged_v2"])
