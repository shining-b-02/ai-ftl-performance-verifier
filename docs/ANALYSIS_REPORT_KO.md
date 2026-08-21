# AI FTL Performance Verifier 분석 리포트

## 1. 분석 목적

이 프로젝트는 AI가 제안한 system software optimization을 설명이나 code diff만으로 채택하지 않고, 변경 범위·semantic correctness·paired performance·evidence provenance를 모두 통과한 경우에만 승인하는 검증 pipeline이다. 분석 대상은 page-mapping FTL의 lookup hot path다.

## 2. 실행 환경과 재현 조건

| 항목 | 값 |
|---|---|
| 실행일 | 2026-08-21 |
| 운영체제 | macOS 26.5.2 (25F84) |
| CPU 아키텍처 | arm64 |
| Python | 3.14.0 |
| Compiler | Apple clang 17.0.0 |
| Entry 수 | 4,096 |
| Sample당 lookup | 150,000 |
| Paired sample | 7 |
| Seed 시작값 | 1,592,593,972 |
| 최소 median speedup | 5% |

AB/BA 순서를 번갈아 사용해 항상 baseline 또는 candidate가 먼저 실행되는 편향을 줄였다. 각 sample은 다른 seed를 사용하지만 동일 sample 안에서 baseline과 candidate는 같은 deterministic trace를 처리한다.

## 3. 실제 test 결과

### 3.1 Unit·integration test

`make test`에서 Python test 11개와 baseline C self-test가 모두 통과했다. 검증 범위는 candidate JSON schema, unknown field 거부, patch boundary, benchmark tampering 차단, forbidden I/O token, percentile 계산, speedup 계산, accepted candidate, semantic rejection, 실행 승인 강제다.

| 항목 | 결과 |
|---|---:|
| Python test | 11/11 PASS |
| Python test 내부 시간 | 2.308초 |
| Baseline C build | PASS |
| Baseline C self-test | PASS |
| 전체 `make test` wall time | 2.82초 |

### 3.2 채택 candidate

`direct-index-lookup`은 선형 scan을 `entries[lpn]` 직접 접근으로 바꾼다. 변경은 `target/ftl.c`의 marker 내부 9개 non-empty line에만 적용됐고 baseline·candidate 모두 `-O3 -Wall -Wextra -Werror -Wpedantic` build와 self-test를 통과했다.

| 지표 | Baseline | Candidate |
|---|---:|---:|
| minimum | 779.333 ns/op | 2.720 ns/op |
| median | 781.080 ns/op | 2.733 ns/op |
| p95 | 956.747 ns/op | 3.013 ns/op |
| maximum | 956.747 ns/op | 3.013 ns/op |

Median speedup은 **28,476.10%**였다. 7개 paired trace 모두 lookup, hit, miss, checksum이 정확히 일치했고 candidate p95도 baseline보다 낮아 ACCEPT 조건을 모두 만족했다.

이 큰 차이는 4,096-entry 선형 scan과 O(1) array indexing의 algorithmic complexity 차이에서 발생한다. CPU cache, compiler optimization, 작은 교육용 model의 영향이 포함되므로 실제 SSD throughput 개선률로 외삽할 수 없다.

### 3.3 Semantic regression 거부

`off-by-one-ppn`은 direct lookup 뒤 physical page number를 1 증가시킨다. Compile은 성공했지만 변경되지 않은 C self-test가 exit code 12를 반환했다. Correctness gate에서 REJECT돼 performance benchmark는 실행되지 않았다. 이 결과는 빠른 code라도 mapping semantic이 달라지면 채택하지 않는다는 것을 보여준다.

### 3.4 Benchmark tampering 차단

`benchmark-timer-tamper`는 hot path가 아니라 `target/ftl_bench.c`의 timer를 항상 1 ns로 바꾸려 했다. Guard는 허용 경로가 `target/ftl.c` 하나뿐임을 확인하고 exit code 2로 BLOCK했다. Candidate binary compile·execute 전에 차단됐으므로 조작된 성능값이 evidence에 들어갈 수 없다.

### 3.5 CI

GitHub Actions run `32467545869`가 Python regression test, C self-test, 3-way demo를 모두 성공했다. 로컬 재실행 결과는 `evidence/macos-arm64-2026-08-21-validation`에 별도로 보존했다.

## 4. Evidence 구조 분석

각 verify 결과는 다음 provenance를 포함한다.

- baseline·candidate `ftl.c` SHA-256
- compiler, platform, Python version
- sample 수, entry 수, lookup 수, seed, threshold
- compile·self-test exit code
- 모든 sample의 raw elapsed ns
- normalized ns/lookup의 minimum, median, p95, maximum
- exact-output equivalence와 최종 decision reason

따라서 Markdown 결론을 신뢰하지 않아도 `evidence.json`만으로 decision을 재계산할 수 있다.

## 5. 위험과 한계

- Marker 내부 허용은 attack surface를 줄이지만 C compiler·runtime 자체를 sandbox하지 않는다.
- Token filter는 defense-in-depth이며 완전한 semantic analysis가 아니다.
- Host benchmark는 CPU frequency, thermal state, OS scheduling의 영향을 받는다.
- FTL model은 NAND timing, GC, queueing, DMA, NVMe command path를 포함하지 않는다.
- 실제 LLM candidate는 provider response와 model identifier까지 별도로 보존해야 한다.

## 6. 결론

이번 실행에서는 올바른 O(1) optimization만 ACCEPT되고 semantic regression은 REJECT, timer tampering은 BLOCK됐다. 즉 AI 제안의 품질과 상관없이 최종 의사결정은 변경 불가능한 correctness·performance gate에 의해 결정됐다. 다음 단계는 동일 pipeline을 FEMU의 실제 mapping 또는 GC patch 후보에 연결하고 x86_64 KVM 환경의 fio·latency·WAF regression으로 확장하는 것이다.
