from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .candidate import Candidate


EDITABLE_PATH = "target/ftl.c"
BEGIN_MARKER = "    /* AI_EDIT_BEGIN lookup */"
END_MARKER = "    /* AI_EDIT_END lookup */"
FORBIDDEN_TOKENS = (
    "#include",
    "#define",
    "__asm",
    "asm(",
    "system(",
    "popen(",
    "fork(",
    "exec",
    "socket(",
    "syscall(",
    "fopen(",
    "open(",
    "unlink(",
    "remove(",
    "rename(",
    "getenv(",
    "clock_gettime(",
    "printf(",
    "abort(",
    "exit(",
    "malloc(",
    "calloc(",
    "realloc(",
    "free(",
)


class GuardError(ValueError):
    """Raised when a candidate crosses the editable or safety boundary."""


@dataclass(frozen=True)
class GuardResult:
    changed_paths: tuple[str, ...]
    editable_lines: int


def _changed_paths(patch: str) -> tuple[str, ...]:
    paths: list[str] = []
    file_headers: list[str] = []
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            fields = line.split()
            if len(fields) != 4 or not fields[2].startswith("a/") or not fields[3].startswith("b/"):
                raise GuardError("malformed diff header")
            old_path = fields[2][2:]
            new_path = fields[3][2:]
            if old_path != new_path:
                raise GuardError("renames are not allowed")
            paths.append(old_path)
        elif line.startswith("--- ") or line.startswith("+++ "):
            field = line.split("\t", 1)[0].split(" ", 1)[1]
            if field == "/dev/null" or not field.startswith(("a/", "b/")):
                raise GuardError("file creation and nonstandard paths are not allowed")
            file_headers.append(field[2:])
    if not paths:
        raise GuardError("patch has no diff header")
    if len(paths) != len(set(paths)):
        raise GuardError("a path may appear only once")
    if set(file_headers) != set(paths):
        raise GuardError("diff and file headers refer to different paths")
    return tuple(paths)


def _manifest(root: Path) -> dict[str, str]:
    ignored_parts = {".git", "build", "results", "__pycache__"}
    manifest: dict[str, str] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in ignored_parts or part.startswith("build-") for part in relative.parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        manifest[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return manifest


def _split_editable(source: str) -> tuple[str, str, str]:
    if source.count(BEGIN_MARKER) != 1 or source.count(END_MARKER) != 1:
        raise GuardError("editable markers are missing or duplicated")
    prefix, remainder = source.split(BEGIN_MARKER, 1)
    body, suffix = remainder.split(END_MARKER, 1)
    return prefix + BEGIN_MARKER, body, END_MARKER + suffix


def validate_and_apply(repo_root: Path, candidate: Candidate, destination: Path) -> GuardResult:
    changed_paths = _changed_paths(candidate.patch)
    if changed_paths != (EDITABLE_PATH,):
        raise GuardError(f"only {EDITABLE_PATH} may change; got {changed_paths}")

    baseline_source = (repo_root / EDITABLE_PATH).read_text(encoding="utf-8")
    baseline_manifest = _manifest(repo_root)
    if destination.exists():
        raise GuardError(f"destination already exists: {destination}")
    shutil.copytree(
        repo_root,
        destination,
        ignore=shutil.ignore_patterns(".git", "build", "build-*", "results", "__pycache__", "*.pyc"),
    )
    checked = subprocess.run(
        ["git", "apply", "--whitespace=error", "--check", "-"],
        cwd=destination,
        input=candidate.patch,
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )
    if checked.returncode != 0:
        raise GuardError(f"patch does not apply cleanly: {checked.stderr.strip()}")
    applied = subprocess.run(
        ["git", "apply", "--whitespace=error", "-"],
        cwd=destination,
        input=candidate.patch,
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )
    if applied.returncode != 0:
        raise GuardError(f"patch application failed: {applied.stderr.strip()}")

    candidate_manifest = _manifest(destination)
    protected_baseline = baseline_manifest | {EDITABLE_PATH: "allowed-to-change"}
    protected_candidate = candidate_manifest | {EDITABLE_PATH: "allowed-to-change"}
    if protected_baseline != protected_candidate:
        raise GuardError("candidate changed a protected file or repository topology")

    patched_source = (destination / EDITABLE_PATH).read_text(encoding="utf-8")
    baseline_prefix, _, baseline_suffix = _split_editable(baseline_source)
    patched_prefix, patched_body, patched_suffix = _split_editable(patched_source)
    if (baseline_prefix != patched_prefix) or (baseline_suffix != patched_suffix):
        raise GuardError("candidate changed code outside the editable lookup region")

    editable_lines = len([line for line in patched_body.splitlines() if line.strip()])
    if editable_lines > 40:
        raise GuardError("editable lookup region exceeds 40 non-empty lines")
    lowered = patched_body.lower()
    for token in FORBIDDEN_TOKENS:
        if token.lower() in lowered:
            raise GuardError(f"forbidden token in editable region: {token}")
    return GuardResult(changed_paths=changed_paths, editable_lines=editable_lines)
