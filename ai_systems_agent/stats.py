from __future__ import annotations

import math
import statistics
from collections.abc import Sequence


def percentile(values: Sequence[float], percentage: float) -> float:
    if not values:
        raise ValueError("cannot calculate a percentile of an empty sequence")
    if not 0.0 <= percentage <= 100.0:
        raise ValueError("percentage must be between 0 and 100")
    ordered = sorted(values)
    rank = max(1, math.ceil((percentage / 100.0) * len(ordered)))
    return ordered[rank - 1]


def summarize_ns_per_lookup(elapsed_ns: Sequence[int], lookups: int) -> dict[str, float]:
    if lookups <= 0:
        raise ValueError("lookups must be positive")
    normalized = [value / lookups for value in elapsed_ns]
    return {
        "median": statistics.median(normalized),
        "p95": percentile(normalized, 95.0),
        "minimum": min(normalized),
        "maximum": max(normalized),
    }


def speedup_percent(baseline_median: float, candidate_median: float) -> float:
    if baseline_median <= 0.0 or candidate_median <= 0.0:
        raise ValueError("median timings must be positive")
    return ((baseline_median / candidate_median) - 1.0) * 100.0
