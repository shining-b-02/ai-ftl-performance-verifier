# Live AI workflow

The verifier is provider-neutral. A model command must read the generated prompt from standard input and emit one JSON object to standard output.

## Capture a proposal

Direct command adapter:

```bash
python3 -m ai_systems_agent propose \
  --llm-command "your-llm-cli --json" \
  --output results/live/candidate.json
```

Two-step adapter for an API client, UI, or offline model:

```bash
python3 -m ai_systems_agent prompt --output results/live/prompt.txt
# Send prompt.txt to the chosen model and preserve its raw response.
python3 -m ai_systems_agent propose \
  --response-file results/live/raw-response.json \
  --output results/live/candidate.json
```

## Audit, review, and verify

```bash
python3 -m ai_systems_agent audit --candidate results/live/candidate.json
# Manually inspect the candidate JSON and unified diff here.
python3 -m ai_systems_agent verify \
  --candidate results/live/candidate.json \
  --output results/live/evidence \
  --approve-untrusted-code
```

Preserve the prompt, raw response, normalized candidate, report, evidence JSON, model identifier, source commit, and rejected candidates. Negative results are part of the engineering evidence.
