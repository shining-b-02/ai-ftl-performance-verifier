import tempfile
import unittest
from pathlib import Path

from ai_systems_agent.benchmark import VerificationConfig, verify_candidate
from ai_systems_agent.candidate import Candidate


ROOT = Path(__file__).resolve().parents[1]
FAST_CONFIG = VerificationConfig(samples=3, entries=1024, lookups=10_000, min_speedup_percent=5.0)


class VerificationTests(unittest.TestCase):
    def test_requires_explicit_execution_approval(self):
        candidate = Candidate.from_path(ROOT / "candidates" / "direct-index-accepted.json")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                verify_candidate(ROOT, candidate, Path(directory), FAST_CONFIG, False)

    def test_accepts_correct_speedup(self):
        candidate = Candidate.from_path(ROOT / "candidates" / "direct-index-accepted.json")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "good"
            result = verify_candidate(ROOT, candidate, output, FAST_CONFIG, True)
            self.assertEqual(result["decision"], "ACCEPT")
            self.assertTrue(result["criteria"]["output_equivalence"])
            self.assertTrue((output / "REPORT.md").exists())

    def test_rejects_semantic_regression_before_benchmark(self):
        candidate = Candidate.from_path(ROOT / "candidates" / "semantic-regression-rejected.json")
        with tempfile.TemporaryDirectory() as directory:
            result = verify_candidate(ROOT, candidate, Path(directory), FAST_CONFIG, True)
            self.assertEqual(result["decision"], "REJECT")
            self.assertFalse(result["criteria"]["self_test"])
            self.assertIsNone(result["timings"])


if __name__ == "__main__":
    unittest.main()
