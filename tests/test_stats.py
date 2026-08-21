import unittest

from ai_systems_agent.stats import percentile, speedup_percent, summarize_ns_per_lookup


class StatsTests(unittest.TestCase):
    def test_nearest_rank_percentile(self):
        self.assertEqual(percentile([5.0, 1.0, 4.0, 2.0, 3.0], 95.0), 5.0)

    def test_normalizes_and_calculates_speedup(self):
        summary = summarize_ns_per_lookup([1000, 1200, 1100], 100)
        self.assertEqual(summary["median"], 11.0)
        self.assertAlmostEqual(speedup_percent(10.0, 5.0), 100.0)


if __name__ == "__main__":
    unittest.main()
