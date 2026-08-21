from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .benchmark import VerificationConfig, verify_candidate
from .candidate import Candidate, CandidateError
from .patch_guard import GuardError, validate_and_apply
from .prompt import build_prompt
from .provider import invoke_command, load_response


def _default_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-ftl-verifier",
        description="Generate, guard, and benchmark AI-proposed FTL hot-path changes.",
    )
    parser.add_argument("--repo-root", type=Path, default=_default_root())
    subparsers = parser.add_subparsers(dest="command_name", required=True)

    prompt_parser = subparsers.add_parser("prompt", help="render the constrained LLM prompt")
    prompt_parser.add_argument("--output", type=Path)

    propose_parser = subparsers.add_parser("propose", help="invoke an LLM command or import its response")
    source = propose_parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--llm-command", help="command that reads the prompt on stdin and writes JSON")
    source.add_argument("--response-file", type=Path, help="previously captured provider response")
    propose_parser.add_argument("--output", type=Path, required=True)

    audit_parser = subparsers.add_parser("audit", help="apply static patch-boundary checks without execution")
    audit_parser.add_argument("--candidate", type=Path, required=True)

    verify_parser = subparsers.add_parser("verify", help="compile, test, benchmark, and decide")
    verify_parser.add_argument("--candidate", type=Path, required=True)
    verify_parser.add_argument("--output", type=Path, required=True)
    verify_parser.add_argument("--samples", type=int, default=7)
    verify_parser.add_argument("--entries", type=int, default=4096)
    verify_parser.add_argument("--lookups", type=int, default=150_000)
    verify_parser.add_argument("--seed", type=int, default=1_592_593_972)
    verify_parser.add_argument("--min-speedup-percent", type=float, default=5.0)
    verify_parser.add_argument("--approve-untrusted-code", action="store_true")
    return parser


def _write_text(path: Path | None, content: str) -> None:
    if path is None:
        print(content, end="")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(path)


def main() -> int:
    args = _parser().parse_args()
    repo_root = args.repo_root.resolve()
    try:
        if args.command_name == "prompt":
            _write_text(args.output, build_prompt(repo_root))
            return 0
        if args.command_name == "propose":
            prompt = build_prompt(repo_root)
            candidate = (
                invoke_command(args.llm_command, prompt)
                if args.llm_command
                else load_response(args.response_file)
            )
            candidate.write(args.output)
            print(args.output)
            return 0
        if args.command_name == "audit":
            candidate = Candidate.from_path(args.candidate)
            with tempfile.TemporaryDirectory(prefix="ai-ftl-audit-") as temporary:
                result = validate_and_apply(repo_root, candidate, Path(temporary) / "candidate")
            print(
                json.dumps(
                    {
                        "candidate_id": candidate.candidate_id,
                        "status": "PASS",
                        "changed_paths": result.changed_paths,
                        "editable_lines": result.editable_lines,
                    },
                    indent=2,
                )
            )
            return 0
        if args.command_name == "verify":
            candidate = Candidate.from_path(args.candidate)
            config = VerificationConfig(
                samples=args.samples,
                entries=args.entries,
                lookups=args.lookups,
                seed=args.seed,
                min_speedup_percent=args.min_speedup_percent,
            )
            evidence = verify_candidate(
                repo_root,
                candidate,
                args.output,
                config,
                args.approve_untrusted_code,
            )
            print(json.dumps({"decision": evidence["decision"], "output": str(args.output)}))
            return 0 if evidence["decision"] == "ACCEPT" else 3
    except (CandidateError, GuardError, PermissionError, RuntimeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
