#!/usr/bin/env python3
"""Unit tests for all 4 zero-dep agentic harness CLI tools."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import context_budget
import critic_gate
import handoff_pack
import surgical_patch


class TestSurgicalPatch(unittest.TestCase):
    def test_apply_unique_block(self):
        orig = "def greet(name):\n    return f'hi {name}'\n"
        patch = (
            "<<<<<<< SEARCH\n"
            "    return f'hi {name}'\n"
            "=======\n"
            "    return f'hello {name}!'\n"
            ">>>>>>> REPLACE\n"
        )
        blocks = surgical_patch.parse_blocks(patch)
        updated, report = surgical_patch.apply_blocks(orig, blocks)
        self.assertIn("hello {name}!", updated)
        self.assertEqual(len(report), 1)
        self.assertEqual(report[0]["start_line"], 2)

    def test_reject_ambiguous_match(self):
        orig = "x = 1\ny = 2\nx = 1\n"
        patch = "<<<<<<< SEARCH\nx = 1\n=======\nx = 9\n>>>>>>> REPLACE\n"
        blocks = surgical_patch.parse_blocks(patch)
        with self.assertRaises(ValueError) as ctx:
            surgical_patch.apply_blocks(orig, blocks)
        self.assertIn("matched 2 times", str(ctx.exception))

    def test_dry_run_does_not_modify_file(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "app.py"
            patch_file = Path(td) / "fix.patch"
            target.write_text("a = 1\n", encoding="utf-8")
            patch_file.write_text(
                "<<<<<<< SEARCH\na = 1\n=======\na = 2\n>>>>>>> REPLACE\n",
                encoding="utf-8",
            )
            rc = surgical_patch.main([str(target), "--patch-file", str(patch_file), "--dry-run", "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), "a = 1\n")


class TestContextBudget(unittest.TestCase):
    def test_flags_bloated_agents_md(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "AGENTS.md"
            p.write_text("NEVER do this.\n" * 600, encoding="utf-8")
            report = context_budget.scan_repo(Path(td))
            self.assertEqual(len(report["instruction_audits"]), 1)
            self.assertGreaterEqual(len(report["instruction_audits"][0]["warnings"]), 2)
            rc = context_budget.main([td, "--fail-on-bloat"])
            self.assertEqual(rc, 1)


class TestHandoffPack(unittest.TestCase):
    def test_detects_overlapping_paths(self):
        manifest = handoff_pack.build_manifest(
            task_id="t-1",
            goal="Refactor parser",
            writable_paths=["src/parser.py"],
            read_only_paths=["src/parser.py"],
            invariants=["Preserve public API"],
            verification_commands=["python3 -m unittest"],
        )
        errors = handoff_pack.validate_manifest(manifest)
        self.assertTrue(any("both writable and read_only" in e for e in errors))

    def test_valid_manifest_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "handoff.json"
            rc = handoff_pack.main(
                [
                    "create",
                    "--task-id",
                    "t-42",
                    "--goal",
                    "Add retry backoff",
                    "--write",
                    "src/client.py",
                    "--read",
                    "src/config.py",
                    "--verify",
                    "python3 -m unittest",
                    "--out",
                    str(out),
                ]
            )
            self.assertEqual(rc, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["task_id"], "t-42")
            self.assertEqual(handoff_pack.main(["validate", str(out)]), 0)


class TestCriticGate(unittest.TestCase):
    def test_catches_elision_and_syntax_error(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.py"
            bad.write_text("def broken(:\n    # ... rest of code ...\n    pass\n", encoding="utf-8")
            verdict = critic_gate.run_gate(Path(td))
            self.assertFalse(verdict["ok"])
            kinds = {f["kind"] for f in verdict["findings"]}
            self.assertIn("elision_comment", kinds)
            self.assertIn("python_syntax_error", kinds)

    def test_clean_repo_passes(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / "good.py"
            good.write_text("def ok(x: int) -> int:\n    return x + 1\n", encoding="utf-8")
            verdict = critic_gate.run_gate(Path(td))
            self.assertTrue(verdict["ok"])


if __name__ == "__main__":
    unittest.main()
