#!/usr/bin/env python3
"""handoff_pack.py - Deterministic multi-agent task handoff manifest builder/validator.

Eliminates ambiguous natural-language delegation between orchestrator and
worker/critic subagents by enforcing a strict schema: goal, writable_paths,
read_only_paths, invariants, and verification_commands.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REQUIRED_FIELDS = ("task_id", "goal", "writable_paths", "verification_commands")


def validate_manifest(data: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    for field in REQUIRED_FIELDS:
        if field not in data or not data[field]:
            errors.append(f"Missing or empty required field: '{field}'")

    writable = set(data.get("writable_paths") or [])
    read_only = set(data.get("read_only_paths") or [])
    overlap = writable & read_only
    if overlap:
        errors.append(f"Paths cannot be both writable and read_only: {sorted(overlap)}")

    for cmd in data.get("verification_commands") or []:
        if not isinstance(cmd, str) or not cmd.strip():
            errors.append("verification_commands must contain non-empty command strings")
            break

    return errors


def build_manifest(
    task_id: str,
    goal: str,
    writable_paths: List[str],
    read_only_paths: List[str],
    invariants: List[str],
    verification_commands: List[str],
) -> Dict[str, Any]:
    return {
        "schema_version": "1.0",
        "task_id": task_id,
        "goal": goal,
        "writable_paths": writable_paths,
        "read_only_paths": read_only_paths,
        "invariants": invariants,
        "verification_commands": verification_commands,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build or validate a structured multi-agent handoff manifest."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("create", help="Create a handoff manifest JSON")
    p_init.add_argument("--task-id", required=True)
    p_init.add_argument("--goal", required=True)
    p_init.add_argument("--write", action="append", default=[], dest="writable_paths")
    p_init.add_argument("--read", action="append", default=[], dest="read_only_paths")
    p_init.add_argument("--invariant", action="append", default=[], dest="invariants")
    p_init.add_argument("--verify", action="append", default=[], dest="verification_commands")
    p_init.add_argument("--out", help="Output file path (prints stdout if omitted)")

    p_val = sub.add_parser("validate", help="Validate an existing handoff manifest JSON")
    p_val.add_argument("manifest", help="Path to manifest JSON")

    args = parser.parse_args(argv)

    if args.cmd == "create":
        manifest = build_manifest(
            task_id=args.task_id,
            goal=args.goal,
            writable_paths=args.writable_paths,
            read_only_paths=args.read_only_paths,
            invariants=args.invariants,
            verification_commands=args.verification_commands,
        )
        errors = validate_manifest(manifest)
        if errors:
            print(json.dumps({"ok": False, "errors": errors}, indent=2), file=sys.stderr)
            return 1
        rendered = json.dumps(manifest, indent=2) + "\n"
        if args.out:
            Path(args.out).write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
        return 0

    if args.cmd == "validate":
        path = Path(args.manifest)
        if not path.is_file():
            print(json.dumps({"ok": False, "errors": [f"File not found: {path}"]}), file=sys.stderr)
            return 2
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(json.dumps({"ok": False, "errors": [f"Invalid JSON: {exc}"]}), file=sys.stderr)
            return 1
        errors = validate_manifest(data)
        print(json.dumps({"ok": not errors, "errors": errors}, indent=2))
        return 0 if not errors else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
