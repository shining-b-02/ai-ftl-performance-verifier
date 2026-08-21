# AI systems-code verification report

- Decision: **ACCEPT**
- Candidate: `direct-index-lookup`
- Provenance: `OpenAI Codex interactive session, reviewed fixture, 2026-08-21`
- Hypothesis: The table maintains exactly one stable slot per logical page number, so indexing entries[lpn] preserves lookup semantics while removing the linear scan.
- Generated at: `2026-08-21T09:57:46.232507+00:00`

## Deterministic gates

| Gate | Required | Observed | Pass |
|---|---:|---:|:---:|
| Patch boundary | target/ftl.c lookup region | ['target/ftl.c'] | yes |
| C self-test | exit 0 | 0 | yes |
| Output equivalence | exact | True | yes |
| Median speedup | >= 5.00% | 28476.10% | yes |
| Candidate p95 | <= baseline p95 | 3.013 vs 956.747 ns/op | yes |

## Decision reasons

- candidate output matched baseline for every paired deterministic trace
- median speedup was 28476.10% against a 5.00% threshold
- candidate p95 did not regress

## Reproducibility

- Samples: 7
- Entries: 4096
- Lookups per sample: 150000
- Compiler: `Apple clang version 17.0.0 (clang-1700.4.4.1)`
- Platform: `macOS-26.5.2-arm64-arm-64bit-Mach-O`
- Baseline source SHA-256: `fdec75d9170c6dd87b186a206c8d96daab763214340e99b0be01a4f0595fb814`
- Candidate source SHA-256: `0b78751eb99b3f9d107c37aae583309fa11d6abf673679c5303ea972d8181328`
