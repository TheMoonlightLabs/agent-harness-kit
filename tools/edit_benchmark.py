#!/usr/bin/env python3
"""edit_benchmark.py - Reproducible micro-benchmark comparing whole-file vs SEARCH/REPLACE vs udiff."""

from __future__ import annotations

import argparse
import difflib
import json
import time
from typing import Dict, List

import surgical_patch


def generate_module(line_count: int) -> str:
    lines = ['"""Synthetic module for edit-format benchmarking."""', ""]
    fn_idx = 0
    while len(lines) < line_count:
        lines.extend(
            [
                f"def compute_{fn_idx}(x: int, y: int) -> int:",
                f'    """Compute deterministic transform #{fn_idx}."""',
                f"    acc = (x * {fn_idx + 1}) + y",
                "    return acc % 10007",
                "",
            ]
        )
        fn_idx += 1
    return "\n".join(lines[:line_count]) + "\n"


def benchmark_size(line_count: int) -> Dict:
    orig = generate_module(line_count)
    target_old = "    acc = (x * 2) + y\n    return acc % 10007"
    target_new = "    acc = (x * 2) + y + 1\n    return acc % 10007"
    updated = orig.replace(target_old, target_new, 1)

    whole_tokens = (len(updated) + 3) // 4
    sr_patch = f"<<<<<<< SEARCH\n{target_old}\n=======\n{target_new}\n>>>>>>> REPLACE\n"
    sr_tokens = (len(sr_patch) + 3) // 4
    udiff_text = "".join(
        difflib.unified_diff(
            orig.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile="a/mod.py",
            tofile="b/mod.py",
        )
    )
    udiff_tokens = (len(udiff_text) + 3) // 4

    t0 = time.perf_counter()
    blocks = surgical_patch.parse_blocks(sr_patch)
    patched, _ = surgical_patch.apply_blocks(orig, blocks)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert patched == updated

    return {
        "file_lines": line_count,
        "whole_est_tokens": whole_tokens,
        "search_replace_est_tokens": sr_tokens,
        "udiff_est_tokens": udiff_tokens,
        "sr_token_savings_pct": round((1.0 - sr_tokens / whole_tokens) * 100.0, 1),
        "sr_apply_ms": round(elapsed_ms, 3),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark edit formats across file sizes.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    results = [benchmark_size(n) for n in (50, 200, 800)]
    if args.json:
        print(json.dumps({"ok": True, "benchmarks": results}, indent=2))
    else:
        print(f"{'Lines':>6} | {'Whole tok':>10} | {'S/R tok':>8} | {'udiff tok':>9} | {'S/R Saved':>9} | {'Apply ms':>8}")
        print("-" * 66)
        for r in results:
            print(
                f"{r['file_lines']:>6} | {r['whole_est_tokens']:>10} | "
                f"{r['search_replace_est_tokens']:>8} | {r['udiff_est_tokens']:>9} | "
                f"{r['sr_token_savings_pct']:>8.1f}% | {r['sr_apply_ms']:>8.3f}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
