#!/usr/bin/env python3
"""critic_gate.py - Deterministic pre-push / Stop-hook critic gate."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
CODE_EXTS = {".py", ".js", ".ts", ".mjs", ".cjs", ".go", ".rs", ".java", ".c", ".cpp", ".sh"}
MAX_FILE_BYTES = 1_048_576  # 1 MiB cap to prevent unbounded memory reads

ELISION_PATTERNS = [
    re.compile(r"^\s*(#|//)\s*\.\.\.\s*(rest of|existing|original|unchanged|remaining)", re.IGNORECASE),
    re.compile(r"^\s*(#|//)\s*(TODO|FIXME):\s*implement\s+the\s+rest", re.IGNORECASE),
]

SECRET_PATTERNS = [
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
]


def audit_file(fpath: Path, rel: str, max_file_bytes: int = MAX_FILE_BYTES) -> List[Dict]:
    findings: List[Dict] = []
    if fpath.is_symlink():
        return findings
    try:
        if fpath.stat().st_size > max_file_bytes:
            return findings
        text = fpath.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return findings

    is_code = fpath.suffix.lower() in CODE_EXTS
    for lineno, line in enumerate(text.splitlines(), start=1):
        if is_code:
            for pat in ELISION_PATTERNS:
                if pat.search(line):
                    findings.append(
                        {"file": rel, "line": lineno, "kind": "elision_comment", "message": "Suspected lazy code elision placeholder."}
                    )
        for name, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append(
                    {"file": rel, "line": lineno, "kind": f"secret_{name}", "message": f"Potential hardcoded secret ({name}) detected."}
                )

    if fpath.suffix == ".py":
        try:
            ast.parse(text, filename=rel)
        except SyntaxError as exc:
            findings.append({"file": rel, "line": exc.lineno or 1, "kind": "python_syntax_error", "message": str(exc.msg)})
    return findings


def run_gate(root: Path, max_file_bytes: int = MAX_FILE_BYTES) -> Dict:
    findings: List[Dict] = []
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in IGNORE_DIRS and not (Path(dirpath) / d).is_symlink()
        )
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.is_symlink():
                continue
            rel = fpath.relative_to(root).as_posix()
            scanned += 1
            findings.extend(audit_file(fpath, rel, max_file_bytes=max_file_bytes))
    return {"ok": len(findings) == 0, "root": str(root), "files_scanned": scanned, "finding_count": len(findings), "findings": findings}


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic critic gate for elision comments, secrets, and Python syntax.")
    parser.add_argument("path", nargs="?", default=".", help="Directory to scan")
    parser.add_argument("--json", action="store_true", help="Emit JSON verdict")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Directory not found: {root}", file=sys.stderr)
        return 2

    verdict = run_gate(root)
    if args.json:
        print(json.dumps(verdict, indent=2))
    else:
        status = "PASS" if verdict["ok"] else "FAIL"
        print(f"[{status}] Scanned {verdict['files_scanned']} files, {verdict['finding_count']} findings.")
        for f in verdict["findings"]:
            print(f"  {f['file']}:{f['line']} [{f['kind']}] {f['message']}")
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
