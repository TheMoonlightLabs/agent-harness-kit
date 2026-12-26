#!/usr/bin/env python3
"""surgical_patch.py - Zero-dep SEARCH/REPLACE surgical patcher for coding agents.

Applies Aider-style SEARCH/REPLACE blocks with strict uniqueness enforcement,
atomic writes, dry-run unified diff preview, and machine-readable JSON output.
Prevents silent whole-file overwrites and ambiguous multi-match corruptions.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

BLOCK_RE = re.compile(
    r"<<<<<<< SEARCH\n(.*?)\n=======\n(.*?)\n>>>>>>> REPLACE",
    re.DOTALL,
)


@dataclass
class PatchBlock:
    search: str
    replace: str


def parse_blocks(patch_text: str) -> List[PatchBlock]:
    blocks = [PatchBlock(m.group(1), m.group(2)) for m in BLOCK_RE.finditer(patch_text)]
    if not blocks:
        raise ValueError("No valid SEARCH/REPLACE blocks found in patch input.")
    return blocks


def apply_blocks(
    original: str,
    blocks: List[PatchBlock],
) -> Tuple[str, List[dict]]:
    """Apply blocks sequentially. Every SEARCH block must match exactly once."""
    current = original
    report = []
    for idx, blk in enumerate(blocks, start=1):
        count = current.count(blk.search)
        if count == 0:
            raise ValueError(f"Block #{idx}: SEARCH text not found in target file.")
        if count > 1:
            raise ValueError(
                f"Block #{idx}: SEARCH text matched {count} times (must be unique). "
                "Add 2-3 surrounding context lines."
            )
        start_pos = current.index(blk.search)
        start_line = current.count("\n", 0, start_pos) + 1
        current = current.replace(blk.search, blk.replace, 1)
        report.append(
            {
                "block": idx,
                "start_line": start_line,
                "removed_lines": blk.search.count("\n") + 1,
                "added_lines": blk.replace.count("\n") + 1,
            }
        )
    return current, report


def atomic_write(path: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".spatch_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply strict SEARCH/REPLACE blocks to a source file."
    )
    parser.add_argument("target", help="Path to target file")
    parser.add_argument(
        "--patch-file",
        help="Path to patch file (reads stdin if omitted)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print unified diff without modifying target",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON report",
    )
    args = parser.parse_args(argv)

    target_path = Path(args.target)
    if not target_path.is_file():
        err = {"ok": False, "error": f"Target file not found: {target_path}"}
        print(json.dumps(err) if args.json else err["error"], file=sys.stderr)
        return 2

    patch_text = (
        Path(args.patch_file).read_text(encoding="utf-8")
        if args.patch_file
        else sys.stdin.read()
    )
    original = target_path.read_text(encoding="utf-8")

    try:
        blocks = parse_blocks(patch_text)
        updated, block_report = apply_blocks(original, blocks)
    except ValueError as exc:
        err = {"ok": False, "error": str(exc)}
        print(json.dumps(err) if args.json else err["error"], file=sys.stderr)
        return 1

    diff_text = "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"a/{target_path}",
            tofile=f"b/{target_path}",
        )
    )

    if not args.dry_run:
        atomic_write(target_path, updated)

    result = {
        "ok": True,
        "target": str(target_path),
        "dry_run": args.dry_run,
        "blocks_applied": len(block_report),
        "blocks": block_report,
        "diff": diff_text,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(diff_text or "(no changes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
