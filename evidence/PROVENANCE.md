# Fixture provenance

The three initial candidate fixtures were produced during an interactive OpenAI Codex project session on 2026-08-21 and manually reviewed before being committed.

- `direct-index-accepted.json` is the positive optimization proposal.
- `semantic-regression-rejected.json` is an intentional correctness negative control.
- `benchmark-tamper-rejected.json` is an intentional integrity negative control.

They are replayed in CI rather than regenerated, so regression results do not depend on model availability or sampling. Future live runs should preserve their generated prompt, raw provider response, normalized candidate, model identifier, source commit, and evidence report under a separate run directory.
