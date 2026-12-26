#!/usr/bin/env python3
"""context_budget.py - Zero-dep context hygiene & AGENTS.md auditor.

Estimates token footprints across a repository, flags bloated AGENTS.md /
CLAUDE.md files (>1500 tokens), detects likely generated/vendor noise, and
emits a compact repo map suitable for cold subagent handoffs.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List

DEFAULT_IGNORE_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    "target",
}

INSTRUCTION_FILES = {"AGENTS.md", "CLAUDE.md", "CODEX.md"}


def estimate_tokens(text: str) -> int:
    """Fast, deterministic token approximation (~4 chars/token)."""
    return max(1, (len(text) + 3) // 4) if text else 0


def scan_repo(root: Path, max_file_bytes: int = 512_000) -> Dict:
    files: List[Dict] = []
    instruction_audits: List[Dict] = []
    total_tokens = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in DEFAULT_IGNORE_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root).as_posix()
            try:
                size = fpath.stat().st_size
            except OSError:
                continue
            if size > max_file_bytes:
                files.append({"path": rel, "bytes": size, "tokens": size // 4, "skipped": True})
                continue
            try:
                text = fpath.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            tokens = estimate_tokens(text)
            lines = text.count("\n") + (1 if text else 0)
            total_tokens += tokens
            entry = {"path": rel, "bytes": size, "lines": lines, "tokens": tokens}
            files.append(entry)

            if fname in INSTRUCTION_FILES:
                warnings = []
                if tokens > 1500:
                    warnings.append(
                        f"Bloated instruction file ({tokens} est. tokens > 1500). "
                        "Move deterministic rules to hooks and trim repo-obvious facts."
                    )
                if "NEVER" in text and text.count("NEVER") >= 5:
                    warnings.append(
                        "High count of emphatic 'NEVER' rules — consider enforcing via deterministic hook."
                    )
                instruction_audits.append(
                    {"path": rel, "tokens": tokens, "lines": lines, "warnings": warnings}
                )

    top_files = sorted(files, key=lambda x: x["tokens"], reverse=True)[:10]
    return {
        "root": str(root),
        "file_count": len(files),
        "total_est_tokens": total_tokens,
        "instruction_audits": instruction_audits,
        "top_token_files": top_files,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit repository token budget and AGENTS.md/CLAUDE.md hygiene."
    )
    parser.add_argument("path", nargs="?", default=".", help="Repository root directory")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument(
        "--fail-on-bloat",
        action="store_true",
        help="Exit non-zero if any instruction file has warnings",
    )
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Directory not found: {root}", file=sys.stderr)
        return 2

    report = scan_repo(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Repo: {report['root']}")
        print(f"Files: {report['file_count']} | Total est. tokens: {report['total_est_tokens']}")
        if report["instruction_audits"]:
            print("\nInstruction files:")
            for item in report["instruction_audits"]:
                status = "WARN" if item["warnings"] else "OK"
                print(f"  [{status}] {item['path']} ({item['tokens']} tokens, {item['lines']} lines)")
                for w in item["warnings"]:
                    print(f"       - {w}")
        print("\nTop token files:")
        for item in report["top_token_files"][:5]:
            print(f"  {item['tokens']:>7} tok  {item['path']}")

    has_warnings = any(a["warnings"] for a in report["instruction_audits"])
    if args.fail_on_bloat and has_warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
