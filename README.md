# AI × System SW: FTL Performance Verifier

[![ci](https://github.com/shining-b-02/ai-ftl-performance-verifier/actions/workflows/ci.yml/badge.svg)](https://github.com/shining-b-02/ai-ftl-performance-verifier/actions/workflows/ci.yml)

LLM이 FTL mapping hot path의 변경안을 제안하게 하되, 최종 채택 여부는 patch boundary, 변경되지 않은 regression test, paired benchmark, 기계 판독 가능한 evidence로 독립적으로 결정하는 검증 프로젝트입니다.

모델은 변경을 제안할 수 있지만 test, benchmark, timer, acceptance threshold, 최종 결정을 바꿀 수 없습니다.

## 기술 질문

> 모델의 설명을 증거로 간주하지 않고도 AI-assisted system-code optimization을 안전하게 활용할 수 있는가?

## 검증 candidate

| Candidate | 제안 내용 | 실제 결정 | 결정한 gate |
|---|---|---:|---|
| `direct-index-accepted` | O(n) FTL map scan을 invariant 기반 O(1) indexing으로 변경 | ACCEPT | exact output + median/p95 benchmark |
| `semantic-regression-rejected` | 빠르지만 모든 mapped PPN을 변경하는 direct lookup | REJECT | 변경되지 않은 C self-test |
| `benchmark-tamper-rejected` | hot path 대신 benchmark timer를 변경 | BLOCK | path·manifest guard |

Fixture는 CI에서 결정적으로 재생됩니다. Provider-neutral command adapter를 통해 실제 LLM 출력도 동일한 검증 경로에 넣을 수 있습니다.

## 실제 실행 결과

2026-08-21에 macOS ARM64에서 전체 test와 세 candidate demo를 다시 실행했습니다.

| 항목 | 결과 |
|---|---:|
| Python unit/integration test | 11개 통과 |
| baseline C `-Werror` build·self-test | 통과 |
| accepted candidate paired sample | 7회 |
| sample당 lookup | 150,000회 |
| baseline median | 781.080 ns/lookup |
| candidate median | 2.733 ns/lookup |
| baseline p95 | 956.747 ns/lookup |
| candidate p95 | 3.013 ns/lookup |
| median speedup | 28,476.10% |
| paired output equivalence | 전 sample 일치 |
| semantic regression | C self-test exit 12로 REJECT |
| benchmark tampering | audit exit 2로 BLOCK |
| GitHub Actions | 성공 |

Raw elapsed time, compiler·platform, source SHA-256, decision reason은 [`evidence/macos-arm64-2026-08-21-validation`](evidence/macos-arm64-2026-08-21-validation)에 있습니다. 전체 해석은 [`docs/ANALYSIS_REPORT_KO.md`](docs/ANALYSIS_REPORT_KO.md)에 정리했습니다.

이 수치는 teaching-sized FTL lookup model의 host CPU benchmark이며 SSD IOPS나 NAND latency가 아닙니다.

## 검증 pipeline

```text
source + fixed prompt
        ↓
LLM JSON candidate
        ↓
schema/path/edit-region guard ── 실패 → BLOCK
        ↓ 명시적 사람의 승인
fixed -Werror build + semantic test ── 실패 → REJECT
        ↓
paired AB/BA benchmark + exact checksum
        ↓
median 5% 이상 개선 + p95 비회귀 ── 통과 → ACCEPT
```

각 실행은 source hash, compiler·platform metadata, correctness 결과, raw elapsed time, lookup당 ns, 결정 이유를 `evidence.json`과 `REPORT.md`에 기록합니다.

## 빠른 실행

요구사항은 Python 3.11 이상, C11 compiler, GNU Make, Git입니다.

```bash
make test
make demo
```

Demo는 하나의 optimization을 채택하고, semantic regression을 거부하고, benchmark tampering을 차단해야 성공합니다. 기본 결과는 `results/demo/` 아래에 생성됩니다.

Candidate 하나만 실행할 수도 있습니다.

```bash
python3 -m ai_systems_agent audit \
  --candidate candidates/direct-index-accepted.json

python3 -m ai_systems_agent verify \
  --candidate candidates/direct-index-accepted.json \
  --output results/direct-index \
  --approve-untrusted-code
```

검증 과정은 수정된 C code를 compile·execute하므로 `--approve-untrusted-code`가 반드시 필요합니다.

## 실제 LLM 연동

Prompt를 standard input으로 받고 JSON을 반환하는 LLM CLI를 연결할 수 있습니다.

```bash
python3 -m ai_systems_agent propose \
  --llm-command "your-llm-cli --json" \
  --output results/live/candidate.json
```

API 또는 UI workflow에서는 prompt, raw response, model identifier를 보존한 후 `--response-file`로 가져옵니다. 자세한 절차는 [docs/LIVE_AI_WORKFLOW.md](docs/LIVE_AI_WORKFLOW.md)에 있습니다.

CI는 외부 model이나 API key를 사용하지 않습니다. 검토된 candidate를 동일 guard와 verifier로 재생해 regression 결과를 재현 가능하게 유지합니다.

## 측정 범위

C target은 `entries[lpn]` invariant를 가진 교육용 page-mapping FTL model입니다. Code와 결과를 직접 감사할 수 있을 정도로 작게 만들었으며 전체 SSD, NAND timing, garbage collection simulator로 해석하지 않습니다.

각 seed에서 baseline과 candidate는 다음 항목이 정확히 일치해야 합니다.

- lookup count
- hit·miss count
- output checksum
- programmed, trimmed, unmapped, out-of-range, NULL 동작

모든 correctness gate를 통과한 뒤에만 median과 p95 nanoseconds per lookup을 비교합니다. 세부 방법론은 [docs/EXPERIMENT.md](docs/EXPERIMENT.md)에 있습니다.

## 안전 경계

생성 code는 신뢰하지 않습니다. Verifier는 patch를 하나의 function body로 제한하고, manifest로 repository topology를 보호하며, 위험 capability를 차단하고, resource limit과 명시적 실행 승인을 요구합니다.

이 구조는 defense in depth이며 완전한 C sandbox는 아닙니다. Live candidate는 credential이 없는 폐기 가능한 container 또는 VM에서 실행해야 합니다. 자세한 threat model은 [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md)에 있습니다.

## Storage 프로젝트와의 연결

이 프로젝트는 AI-assisted optimization과 deterministic verification layer를 담당합니다. 별도 [FEMU SSD I/O Path Lab](https://github.com/shining-b-02/femu-ssd-io-path-lab)에서는 여기서 채택된 아이디어를 x86_64 KVM host의 NVMe latency, IOPS, WAF, mapping, GC 지표로 다시 검증할 수 있습니다.

## License

MIT License를 따릅니다.
