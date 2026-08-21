# Experiment protocol

## Question

Can an AI-proposed FTL mapping-table optimization be accepted using evidence that is independent of the model's explanation?

## Baseline invariant

`ftl_init()` allocates one stable `entries[lpn]` slot for every valid logical page number. Program and trim operations update that slot without reordering it. The reference lookup deliberately scans the table, while the accepted candidate uses this invariant for direct indexing.

This is a teaching-sized FTL mapping model, not a full NAND timing or garbage-collection model. Its purpose is to make the AI verification boundary inspectable.

## Fixed variables

- identical compiler and `-O3 -Wall -Wextra -Werror -Wpedantic` flags;
- unchanged header, self-test, benchmark, trace generator, seed series, and acceptance logic;
- paired baseline/candidate traces with alternating AB/BA execution order;
- identical entries and lookups per sample;
- exact comparison of lookup count, hit count, miss count, and checksum.

## Acceptance gates

All gates must pass:

1. the patch changes only the marked `ftl_lookup()` region;
2. the fixed C semantic self-test exits zero;
3. every paired trace produces exactly the same non-timing output;
4. median nanoseconds per lookup improves by at least 5%;
5. candidate p95 nanoseconds per lookup does not exceed baseline p95.

No single benchmark number can override a correctness or integrity failure.

## Interpretation limits

- Wall-clock microbenchmarks are sensitive to frequency scaling, thermal state, and other host load.
- The nearest-rank p95 is descriptive with seven samples, not a population-level confidence claim.
- A candidate accepted on one compiler/CPU should be rerun on the target deployment architecture.
- The model can identify a useful invariant, but the benchmark harness—not the model—owns the decision.
