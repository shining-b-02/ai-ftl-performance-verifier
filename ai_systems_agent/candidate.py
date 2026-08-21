from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


class CandidateError(ValueError):
    """Raised when an AI response does not match the candidate contract."""


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    hypothesis: str
    expected_effect: str
    patch: str
    provenance: str

    @classmethod
    def from_dict(cls, payload: object) -> "Candidate":
        if not isinstance(payload, dict):
            raise CandidateError("candidate must be a JSON object")
        required = {"candidate_id", "hypothesis", "expected_effect", "patch", "provenance"}
        missing = required - payload.keys()
        extra = payload.keys() - required
        if missing:
            raise CandidateError(f"missing candidate fields: {sorted(missing)}")
        if extra:
            raise CandidateError(f"unexpected candidate fields: {sorted(extra)}")
        values = {name: payload[name] for name in required}
        if not all(isinstance(value, str) for value in values.values()):
            raise CandidateError("all candidate fields must be strings")
        if not values["candidate_id"].replace("-", "").replace("_", "").isalnum():
            raise CandidateError("candidate_id must be alphanumeric with '-' or '_'")
        if len(values["hypothesis"]) < 20:
            raise CandidateError("hypothesis is too short to be auditable")
        if len(values["patch"].encode("utf-8")) > 8192:
            raise CandidateError("patch exceeds the 8 KiB limit")
        return cls(**values)

    @classmethod
    def from_path(cls, path: Path) -> "Candidate":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CandidateError(f"cannot read candidate: {exc}") from exc
        return cls.from_dict(payload)

    def to_dict(self) -> dict[str, str]:
        return {
            "candidate_id": self.candidate_id,
            "hypothesis": self.hypothesis,
            "expected_effect": self.expected_effect,
            "patch": self.patch,
            "provenance": self.provenance,
        }

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")
