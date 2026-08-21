# Threat model

AI-generated source is untrusted input.

## Enforced controls

- strict five-field JSON candidate schema and 8 KiB patch limit;
- one allowlisted path: `target/ftl.c`;
- byte-for-byte repository manifest check outside the editable region;
- markers around the only editable function body;
- rejection of I/O, allocation, environment, process, socket, timer, assembly, and preprocessor tokens in that body;
- fixed compiler flags, tests, benchmark, seeds, sample count, and decision thresholds;
- CPU, address-space, file-size, and file-descriptor resource limits where the host permits them;
- explicit `--approve-untrusted-code` flag before compilation and execution.

## Residual risk

Static token filtering is not a complete C sandbox. A sufficiently adversarial expression could exploit a compiler or use an unanticipated language construct. Live model output must be manually reviewed and should be executed inside a disposable container or VM without credentials or network access.

The included CI candidates are reviewed fixtures. CI never calls an external model, so its result is reproducible and cannot leak an API key.

The value passed to `--llm-command` is an operator-selected local executable and is outside the patch sandbox. Do not run a command from an untrusted source; prefer the two-step `prompt`/`--response-file` flow for remote providers.

## Protected evidence

The AI cannot edit the benchmark, tests, headers, acceptance thresholds, reports, or workflow through its candidate patch. The verifier records source hashes and omits ambient environment variables from evidence.
