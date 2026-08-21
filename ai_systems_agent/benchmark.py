from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .candidate import Candidate
from .patch_guard import GuardResult, validate_and_apply
from .report import write_report
from .stats import speedup_percent, summarize_ns_per_lookup


@dataclass(frozen=True)
class VerificationConfig:
    samples: int = 7
    entries: int = 4096
    lookups: int = 150_000
    seed: int = 1_592_593_972
    min_speedup_percent: float = 5.0


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _limits() -> None:
    requested = (
        (resource.RLIMIT_CPU, 20),
        (resource.RLIMIT_AS, 1024 * 1024 * 1024),
        (resource.RLIMIT_FSIZE, 64 * 1024 * 1024),
        (resource.RLIMIT_NOFILE, 64),
    )
    for resource_id, desired in requested:
        try:
            _, current_hard = resource.getrlimit(resource_id)
            hard_limit = (
                desired
                if current_hard == resource.RLIM_INFINITY
                else min(desired, current_hard)
            )
            resource.setrlimit(resource_id, (hard_limit, hard_limit))
        except (OSError, ValueError):
            continue


def _run(command: list[str], cwd: Path, timeout: int, limited: bool = False) -> subprocess.CompletedProcess[str]:
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LANG": "C",
        "LC_ALL": "C",
    }
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
        env=environment,
        preexec_fn=_limits if limited else None,
    )


def _compile(root: Path, output: Path, compiler: str) -> subprocess.CompletedProcess[str]:
    return _run(
        [
            compiler,
            "-std=c11",
            "-O3",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Wpedantic",
            "-I",
            "target",
            "target/ftl.c",
            "target/ftl_bench.c",
            "-o",
            str(output),
        ],
        root,
        timeout=30,
    )


def _benchmark_once(binary: Path, root: Path, config: VerificationConfig, seed: int) -> dict[str, int]:
    completed = _run(
        [
            str(binary),
            "--entries",
            str(config.entries),
            "--lookups",
            str(config.lookups),
            "--seed",
            str(seed),
        ],
        root,
        timeout=30,
        limited=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"benchmark exited {completed.returncode}: {completed.stderr.strip()}")
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"benchmark emitted invalid JSON: {completed.stdout!r}") from exc
    required = {"elapsed_ns", "lookups", "hits", "misses", "checksum"}
    if set(payload) != required or not all(isinstance(payload[name], int) for name in required):
        raise RuntimeError("benchmark JSON does not match the evidence schema")
    return payload


def _base_evidence(
    candidate: Candidate,
    config: VerificationConfig,
    guard: GuardResult,
    compiler_version: str,
    baseline_source: Path,
    candidate_source: Path,
) -> dict[str, object]:
    return {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "candidate": candidate.to_dict() | {"patch": "stored in candidate JSON; omitted from report"},
        "configuration": {
            "samples": config.samples,
            "entries": config.entries,
            "lookups": config.lookups,
            "seed": config.seed,
            "min_speedup_percent": config.min_speedup_percent,
        },
        "guard": {
            "changed_paths": list(guard.changed_paths),
            "editable_lines": guard.editable_lines,
        },
        "environment": {
            "compiler": compiler_version,
            "platform": platform.platform(),
            "python": platform.python_version(),
        },
        "hashes": {
            "baseline_ftl_c": _sha256(baseline_source),
            "candidate_ftl_c": _sha256(candidate_source),
        },
    }


def verify_candidate(
    repo_root: Path,
    candidate: Candidate,
    output_dir: Path,
    config: VerificationConfig,
    approve_untrusted_code: bool,
) -> dict[str, object]:
    if not approve_untrusted_code:
        raise PermissionError(
            "verification compiles and executes AI-modified C; inspect the patch and pass "
            "--approve-untrusted-code explicitly"
        )
    if config.samples < 3 or config.samples % 2 == 0:
        raise ValueError("samples must be an odd integer of at least 3")
    if config.entries <= 0 or config.lookups <= 0:
        raise ValueError("entries and lookups must be positive")

    compiler = os.environ.get("CC", "cc")
    compiler_probe = _run([compiler, "--version"], repo_root, timeout=10)
    if compiler_probe.returncode != 0:
        raise RuntimeError(f"compiler is unavailable: {compiler_probe.stderr.strip()}")
    compiler_version = compiler_probe.stdout.splitlines()[0]

    with tempfile.TemporaryDirectory(prefix="ai-ftl-verify-") as temporary:
        temp_root = Path(temporary)
        candidate_root = temp_root / "candidate"
        guard = validate_and_apply(repo_root, candidate, candidate_root)
        baseline_binary = temp_root / "baseline-bench"
        candidate_binary = temp_root / "candidate-bench"
        baseline_compile = _compile(repo_root, baseline_binary, compiler)
        candidate_compile = _compile(candidate_root, candidate_binary, compiler)

        evidence = _base_evidence(
            candidate,
            config,
            guard,
            compiler_version,
            repo_root / "target/ftl.c",
            candidate_root / "target/ftl.c",
        )
        evidence["criteria"] = {
            "patch_guard": True,
            "self_test": False,
            "output_equivalence": False,
            "median_speedup": False,
            "p95_no_regression": False,
        }
        evidence["correctness"] = {
            "baseline_compile_exit": baseline_compile.returncode,
            "candidate_compile_exit": candidate_compile.returncode,
            "baseline_self_test_exit": None,
            "candidate_self_test_exit": None,
        }
        evidence["timings"] = None

        if baseline_compile.returncode != 0 or candidate_compile.returncode != 0:
            evidence["decision"] = "REJECT"
            evidence["reasons"] = ["baseline or candidate failed the fixed -Werror compilation gate"]
            write_report(output_dir, evidence)
            return evidence

        baseline_test = _run([str(baseline_binary), "--self-test"], repo_root, 10, limited=True)
        candidate_test = _run([str(candidate_binary), "--self-test"], candidate_root, 10, limited=True)
        evidence["correctness"]["baseline_self_test_exit"] = baseline_test.returncode
        evidence["correctness"]["candidate_self_test_exit"] = candidate_test.returncode
        evidence["criteria"]["self_test"] = (
            baseline_test.returncode == 0 and candidate_test.returncode == 0
        )
        if not evidence["criteria"]["self_test"]:
            evidence["decision"] = "REJECT"
            evidence["reasons"] = ["candidate failed the unchanged FTL semantic self-test"]
            write_report(output_dir, evidence)
            return evidence

        baseline_rows: list[dict[str, int]] = []
        candidate_rows: list[dict[str, int]] = []
        equivalent = True
        for sample in range(config.samples):
            seed = config.seed + sample
            if sample % 2 == 0:
                baseline_row = _benchmark_once(baseline_binary, repo_root, config, seed)
                candidate_row = _benchmark_once(candidate_binary, candidate_root, config, seed)
            else:
                candidate_row = _benchmark_once(candidate_binary, candidate_root, config, seed)
                baseline_row = _benchmark_once(baseline_binary, repo_root, config, seed)
            baseline_rows.append(baseline_row)
            candidate_rows.append(candidate_row)
            equivalent = equivalent and all(
                baseline_row[name] == candidate_row[name]
                for name in ("lookups", "hits", "misses", "checksum")
            )

        baseline_summary = summarize_ns_per_lookup(
            [row["elapsed_ns"] for row in baseline_rows], config.lookups
        )
        candidate_summary = summarize_ns_per_lookup(
            [row["elapsed_ns"] for row in candidate_rows], config.lookups
        )
        speedup = speedup_percent(baseline_summary["median"], candidate_summary["median"])
        evidence["criteria"]["output_equivalence"] = equivalent
        evidence["criteria"]["median_speedup"] = speedup >= config.min_speedup_percent
        evidence["criteria"]["p95_no_regression"] = (
            candidate_summary["p95"] <= baseline_summary["p95"]
        )
        evidence["correctness"]["paired_output_equivalence"] = equivalent
        evidence["timings"] = {
            "baseline_ns_per_lookup": baseline_summary,
            "candidate_ns_per_lookup": candidate_summary,
            "speedup_percent": speedup,
            "baseline_elapsed_ns": [row["elapsed_ns"] for row in baseline_rows],
            "candidate_elapsed_ns": [row["elapsed_ns"] for row in candidate_rows],
        }
        passed = all(evidence["criteria"].values())
        evidence["decision"] = "ACCEPT" if passed else "REJECT"
        reasons: list[str] = []
        reasons.append("candidate output matched baseline for every paired deterministic trace" if equivalent else "candidate output diverged from baseline")
        reasons.append(
            f"median speedup was {speedup:.2f}% against a {config.min_speedup_percent:.2f}% threshold"
        )
        reasons.append(
            "candidate p95 did not regress" if evidence["criteria"]["p95_no_regression"] else "candidate p95 regressed"
        )
        evidence["reasons"] = reasons
        write_report(output_dir, evidence)
        return evidence
