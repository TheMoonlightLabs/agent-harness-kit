# Agent Harness Kit (`TheMoonlightLabs/agent-harness-kit`)

> Deep engineering playbook, architecture diagrams, benchmarks, and runnable zero-dep harness tools for autonomous coding agents.

**Live Interactive Playbook:** https://themoonlightlabs.github.io/agent-harness-kit/

## Why This Exists
Most autonomous coding agent failures are **harness failures**, not model failures:
1. **Whole-file overwrites** burn output tokens, introduce lazy `# ... rest of code ...` elisions, and clobber concurrent edits.
2. **Bloated `AGENTS.md` / `CLAUDE.md` files** waste context budget on repo-obvious facts while leaving hard invariants non-deterministic.
3. **Unstructured multi-agent delegation** causes overlapping file edits, lost invariants, and self-confirming reviews.

This repository pairs **three deep long-form guides** with **four zero-dependency Python CLI tools** you can `git clone` and wire directly into `register_personal_tool`, Pi extensions, or CI Stop hooks.

## Deep Guides
1. [`docs/guides/01-surgical-edit-formats.md`](docs/guides/01-surgical-edit-formats.md) — SEARCH/REPLACE vs `udiff` vs whole-file overwrite, failure modes, and the Architect/Editor split.
2. [`docs/guides/02-context-hygiene-and-agents-md.md`](docs/guides/02-context-hygiene-and-agents-md.md) — Deterministic hooks vs non-deterministic `AGENTS.md`, token budgeting, and compaction boundaries.
3. [`docs/guides/03-critic-loops-and-handoffs.md`](docs/guides/03-critic-loops-and-handoffs.md) — Orchestrator-workers, evaluator-optimizer, cold critic isolation, and deterministic handoff manifests.

## Runnable Zero-Dep Harness Tools (`tools/`)
| Tool | Purpose | Example |
| :--- | :--- | :--- |
| `tools/surgical_patch.py` | Strict unique SEARCH/REPLACE patcher with `--dry-run`, atomic write, and `--json` diff report | `python3 tools/surgical_patch.py app.py --patch-file fix.patch --dry-run --json` |
| `tools/context_budget.py` | Audits repo token budget & flags bloated `AGENTS.md`/`CLAUDE.md` (>1500 tokens or excessive `NEVER` rules) | `python3 tools/context_budget.py . --fail-on-bloat` |
| `tools/handoff_pack.py` | Creates & validates deterministic JSON handoff manifests (`writable_paths`, `read_only_paths`, `verification_commands`) | `python3 tools/handoff_pack.py create --task-id t1 --goal "Fix auth" --write src/auth.py --verify "pytest"` |
| `tools/critic_gate.py` | Deterministic Stop-hook / pre-push gate catching elision comments, secrets, and Python syntax errors | `python3 tools/critic_gate.py . --json` |

## Quick Verification
```bash
python3 -m unittest discover -s tests -v
python3 tools/critic_gate.py .
python3 tools/context_budget.py . --fail-on-bloat
```
