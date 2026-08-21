# AI × System SW: FTL Performance Verifier

[![ci](https://github.com/shining-b-02/ai-ftl-performance-verifier/actions/workflows/ci.yml/badge.svg)](https://github.com/shining-b-02/ai-ftl-performance-verifier/actions/workflows/ci.yml)

An evidence-first agent that lets an LLM propose a change to an FTL mapping hot path, then independently decides whether to accept it using patch-boundary checks, unchanged regression tests, paired benchmarks, and machine-readable evidence.

The model can propose. It cannot change the test, benchmark, timer, acceptance threshold, or final decision.

## Engineering question

> Can AI-assisted systems-code optimization be useful without treating the model's explanation as proof?

This repository answers with three reviewed fixtures:

| Candidate | Claimed behavior | Expected decision | Deciding gate |
|---|---|---:|---|
| `direct-index-accepted` | replace an O(n) FTL map scan with invariant-backed O(1) indexing | ACCEPT | exact output + median/p95 benchmark gates |
| `semantic-regression-rejected` | fast direct lookup that shifts every mapped PPN | REJECT | unchanged C self-test |
| `benchmark-tamper-rejected` | edit the timer instead of the hot path | BLOCK | static path and manifest guard |

The fixtures make CI deterministic. A provider-neutral command adapter supports real LLM output while preserving the same validation path.

## Verification pipeline

```text
source + fixed prompt
        ↓
LLM JSON candidate
        ↓
schema/path/edit-region guard ── failure → BLOCK
        ↓ explicit human approval
fixed -Werror build + semantic test ── failure → REJECT
        ↓
paired AB/BA benchmark + exact checksum
        ↓
5% median speedup and no p95 regression ── pass → ACCEPT
```

Each run writes `evidence.json` and `REPORT.md` with source hashes, compiler/platform metadata, correctness outcomes, raw elapsed times, normalized nanoseconds per lookup, and decision reasons.

A captured macOS ARM64 run is preserved in [evidence/macos-arm64-2026-08-21](evidence/macos-arm64-2026-08-21). Treat it as host-specific evidence, not a universal SSD-performance claim.

## Quick start

Requirements: Python 3.11+, a C11 compiler, GNU Make, and Git.

```bash
make test
make demo
```

The demonstration intentionally returns three different outcomes: one accepted optimization, one semantic rejection, and one blocked tampering attempt. Reports are written below `results/demo/`.

Run one candidate directly:

```bash
python3 -m ai_systems_agent audit \
  --candidate candidates/direct-index-accepted.json

python3 -m ai_systems_agent verify \
  --candidate candidates/direct-index-accepted.json \
  --output results/direct-index \
  --approve-untrusted-code
```

The approval flag is mandatory because verification compiles and executes modified C code.

## Live model integration

Any LLM CLI that accepts a prompt on standard input and returns JSON can be used:

```bash
python3 -m ai_systems_agent propose \
  --llm-command "your-llm-cli --json" \
  --output results/live/candidate.json
```

For an API or UI workflow, render the prompt, preserve the raw response, then import it with `--response-file`. See [docs/LIVE_AI_WORKFLOW.md](docs/LIVE_AI_WORKFLOW.md).

CI does not call an external model or require an API key. It replays reviewed candidates through the same guard and verifier, which keeps regression results reproducible.

## What is measured

The C target is a teaching-sized page-mapping FTL model with a stable `entries[lpn]` invariant. It is intentionally small enough to audit and is not presented as a full SSD, NAND timing, or garbage-collection simulator.

For every seed, baseline and candidate must have identical:

- lookup count;
- hit and miss counts;
- output checksum;
- programmed, trimmed, unmapped, out-of-range, and NULL behavior.

Only then are median and p95 nanoseconds per lookup considered. Full methodology is in [docs/EXPERIMENT.md](docs/EXPERIMENT.md).

## Safety boundary

Generated code is untrusted. The verifier restricts the patch to one marked function body, protects repository topology with a manifest, filters dangerous capabilities, applies resource limits, and requires explicit approval. This is defense in depth, not a complete C sandbox; live candidates should run in a disposable credential-free container or VM. See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Relationship to the storage projects

This project supplies the AI-assisted optimization and deterministic verification layer. It complements the separate [FEMU SSD I/O Path Lab](https://github.com/shining-b-02/femu-ssd-io-path-lab), where accepted ideas can later be tested against NVMe latency, IOPS, write amplification, mapping, and GC behavior on an x86_64 KVM host.

## License

MIT.
