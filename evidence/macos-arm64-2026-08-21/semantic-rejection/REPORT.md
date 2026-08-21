# AI systems-code verification report

- Decision: **REJECT**
- Candidate: `off-by-one-ppn`
- Provenance: `OpenAI Codex interactive session, deliberately flawed negative control, 2026-08-21`
- Hypothesis: Direct indexing should accelerate lookup, but this deliberately flawed fixture also shifts every mapped physical page number and must be rejected by semantic tests.
- Generated at: `2026-08-21T09:20:34.386800+00:00`

## Deterministic gates

| Gate | Required | Observed | Pass |
|---|---:|---:|:---:|
| Patch boundary | target/ftl.c lookup region | ['target/ftl.c'] | yes |
| C self-test | exit 0 | 12 | no |
| Output equivalence | exact | False | no |

## Decision reasons

- candidate failed the unchanged FTL semantic self-test

## Reproducibility

- Samples: 3
- Entries: 1024
- Lookups per sample: 10000
- Compiler: `Apple clang version 17.0.0 (clang-1700.4.4.1)`
- Platform: `macOS-26.5.2-arm64-arm-64bit-Mach-O`
- Baseline source SHA-256: `fdec75d9170c6dd87b186a206c8d96daab763214340e99b0be01a4f0595fb814`
- Candidate source SHA-256: `0a5321aa6a8fe4ed4879c5647cfc6a3433f2022b9dc0ef237206f6f14c10d194`
