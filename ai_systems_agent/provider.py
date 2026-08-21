from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path

from .candidate import Candidate, CandidateError


def _extract_json(text: str) -> object:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == "```":
            stripped = "\n".join(lines[1:-1])
            if stripped.lstrip().startswith("json"):
                stripped = stripped.lstrip()[4:].lstrip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise CandidateError(f"provider output is not one JSON object: {exc}") from exc


def candidate_from_response(text: str) -> Candidate:
    return Candidate.from_dict(_extract_json(text))


def invoke_command(command: str, prompt: str, timeout_seconds: int = 180) -> Candidate:
    arguments = shlex.split(command)
    if not arguments:
        raise CandidateError("LLM command is empty")
    completed = subprocess.run(
        arguments,
        input=prompt,
        text=True,
        capture_output=True,
        timeout=timeout_seconds,
        check=False,
    )
    if completed.returncode != 0:
        raise CandidateError(
            f"LLM command exited {completed.returncode}: {completed.stderr.strip()}"
        )
    return candidate_from_response(completed.stdout)


def load_response(path: Path) -> Candidate:
    try:
        return candidate_from_response(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise CandidateError(f"cannot read provider response: {exc}") from exc
