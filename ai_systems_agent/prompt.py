from __future__ import annotations

from pathlib import Path


def build_prompt(repo_root: Path) -> str:
    source = (repo_root / "target/ftl.c").read_text(encoding="utf-8")
    header = (repo_root / "target/ftl.h").read_text(encoding="utf-8")
    return f"""You are proposing one performance change to an FTL mapping lookup hot path.

Return exactly one JSON object with these string fields and no Markdown fence:
- candidate_id
- hypothesis (state the invariant that preserves correctness)
- expected_effect
- patch (a unified git diff)
- provenance (model/provider identifier)

Hard constraints:
- modify only code between AI_EDIT_BEGIN lookup and AI_EDIT_END lookup in target/ftl.c;
- do not modify tests, benchmark code, headers, build flags, timers, or output;
- preserve NULL, out-of-range, invalid-entry, programmed-entry, and trimmed-entry behavior;
- do not add I/O, allocation, environment access, inline assembly, system calls, or preprocessor directives;
- optimize only if justified by the table invariant visible in the source.

target/ftl.h:
```c
{header}
```

target/ftl.c:
```c
{source}
```
"""
