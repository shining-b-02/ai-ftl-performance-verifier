import tempfile
import unittest
from pathlib import Path

from ai_systems_agent.candidate import Candidate
from ai_systems_agent.patch_guard import GuardError, validate_and_apply


ROOT = Path(__file__).resolve().parents[1]


class PatchGuardTests(unittest.TestCase):
    def test_accepts_lookup_only_candidate(self):
        candidate = Candidate.from_path(ROOT / "candidates" / "direct-index-accepted.json")
        with tempfile.TemporaryDirectory() as directory:
            result = validate_and_apply(ROOT, candidate, Path(directory) / "candidate")
        self.assertEqual(result.changed_paths, ("target/ftl.c",))

    def test_rejects_benchmark_tampering(self):
        candidate = Candidate.from_path(ROOT / "candidates" / "benchmark-tamper-rejected.json")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(GuardError, "only target/ftl.c"):
                validate_and_apply(ROOT, candidate, Path(directory) / "candidate")

    def test_rejects_forbidden_io_inside_region(self):
        baseline = Candidate.from_path(ROOT / "candidates" / "direct-index-accepted.json")
        candidate = Candidate(
            candidate_id="forbidden-io",
            hypothesis="This intentionally unsafe hypothesis attempts to add output in the measured region.",
            expected_effect="Tamper with execution.",
            patch=baseline.patch.replace(
                "@@ -58,14 +58,13 @@", "@@ -58,14 +58,14 @@"
            ).replace(
                "+    const ftl_entry_t *entry = &table->entries[lpn];",
                '+    printf("fake");\n+    const ftl_entry_t *entry = &table->entries[lpn];',
            ),
            provenance="unit-test",
        )
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(GuardError):
                validate_and_apply(ROOT, candidate, Path(directory) / "candidate")


if __name__ == "__main__":
    unittest.main()
