from __future__ import annotations

import json
from pathlib import Path


def write_report(output_dir: Path, evidence: dict[str, object]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "evidence.json").write_text(
        json.dumps(evidence, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    candidate = evidence["candidate"]
    criteria = evidence["criteria"]
    lines = [
        "# AI systems-code verification report",
        "",
        f"- Decision: **{evidence['decision']}**",
        f"- Candidate: `{candidate['candidate_id']}`",
        f"- Provenance: `{candidate['provenance']}`",
        f"- Hypothesis: {candidate['hypothesis']}",
        f"- Generated at: `{evidence['generated_at_utc']}`",
        "",
        "## Deterministic gates",
        "",
        "| Gate | Required | Observed | Pass |",
        "|---|---:|---:|:---:|",
        f"| Patch boundary | target/ftl.c lookup region | {evidence['guard']['changed_paths']} | {'yes' if criteria['patch_guard'] else 'no'} |",
        f"| C self-test | exit 0 | {evidence['correctness']['candidate_self_test_exit']} | {'yes' if criteria['self_test'] else 'no'} |",
        f"| Output equivalence | exact | {criteria['output_equivalence']} | {'yes' if criteria['output_equivalence'] else 'no'} |",
    ]
    timings = evidence.get("timings")
    if timings:
        lines.extend(
            [
                f"| Median speedup | >= {evidence['configuration']['min_speedup_percent']:.2f}% | {timings['speedup_percent']:.2f}% | {'yes' if criteria['median_speedup'] else 'no'} |",
                f"| Candidate p95 | <= baseline p95 | {timings['candidate_ns_per_lookup']['p95']:.3f} vs {timings['baseline_ns_per_lookup']['p95']:.3f} ns/op | {'yes' if criteria['p95_no_regression'] else 'no'} |",
            ]
        )
    lines.extend(["", "## Decision reasons", ""])
    for reason in evidence["reasons"]:
        lines.append(f"- {reason}")
    lines.extend(["", "## Reproducibility", ""])
    lines.append(f"- Samples: {evidence['configuration']['samples']}")
    lines.append(f"- Entries: {evidence['configuration']['entries']}")
    lines.append(f"- Lookups per sample: {evidence['configuration']['lookups']}")
    lines.append(f"- Compiler: `{evidence['environment']['compiler']}`")
    lines.append(f"- Platform: `{evidence['environment']['platform']}`")
    lines.append(f"- Baseline source SHA-256: `{evidence['hashes']['baseline_ftl_c']}`")
    lines.append(f"- Candidate source SHA-256: `{evidence['hashes']['candidate_ftl_c']}`")
    lines.append("")
    (output_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
