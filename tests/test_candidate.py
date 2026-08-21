import json
import tempfile
import unittest
from pathlib import Path

from ai_systems_agent.candidate import Candidate, CandidateError
from ai_systems_agent.provider import candidate_from_response


VALID = {
    "candidate_id": "candidate-1",
    "hypothesis": "A sufficiently detailed and testable systems performance hypothesis.",
    "expected_effect": "Lower lookup latency.",
    "patch": "diff --git a/target/ftl.c b/target/ftl.c\n",
    "provenance": "unit-test",
}


class CandidateTests(unittest.TestCase):
    def test_round_trip(self):
        candidate = Candidate.from_dict(VALID)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            candidate.write(path)
            self.assertEqual(Candidate.from_path(path), candidate)

    def test_rejects_unknown_fields(self):
        payload = VALID | {"benchmark_override": "zero"}
        with self.assertRaises(CandidateError):
            Candidate.from_dict(payload)

    def test_extracts_json_fence_but_still_validates_schema(self):
        response = "```json\n" + json.dumps(VALID) + "\n```"
        self.assertEqual(candidate_from_response(response).candidate_id, "candidate-1")


if __name__ == "__main__":
    unittest.main()
