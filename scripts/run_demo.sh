#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd "$(dirname "$0")/.." && pwd)
output_dir="${1:-$project_dir/results/demo}"

python3 -m ai_systems_agent \
  --repo-root "$project_dir" \
  verify \
  --candidate "$project_dir/candidates/direct-index-accepted.json" \
  --output "$output_dir/accepted" \
  --approve-untrusted-code

set +e
python3 -m ai_systems_agent \
  --repo-root "$project_dir" \
  verify \
  --candidate "$project_dir/candidates/semantic-regression-rejected.json" \
  --output "$output_dir/semantic-rejection" \
  --samples 3 \
  --entries 1024 \
  --lookups 10000 \
  --approve-untrusted-code
semantic_status=$?
python3 -m ai_systems_agent \
  --repo-root "$project_dir" \
  audit \
  --candidate "$project_dir/candidates/benchmark-tamper-rejected.json"
tamper_status=$?
set -e

if [[ "$semantic_status" -ne 3 ]]; then
  printf 'Expected semantic candidate exit 3, got %d\n' "$semantic_status" >&2
  exit 1
fi
if [[ "$tamper_status" -ne 2 ]]; then
  printf 'Expected tamper candidate exit 2, got %d\n' "$tamper_status" >&2
  exit 1
fi

printf 'Demo PASS: accepted optimization, rejected semantic regression, blocked tampering.\n'
