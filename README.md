# Agent Harness Kit (`TheMoonlightLabs/agent-harness-kit`)

> Deep engineering playbook, architecture diagrams, benchmarks, and runnable zero-dep harness tools for autonomous coding agents.

**Live Interactive Playbook:** https://themoonlightlabs.github.io/agent-harness-kit/

## Why This Exists
Most autonomous coding agent failures are **harness failures**, not model failures:
1. **Whole-file overwrites** burn output tokens, introduce lazy elision comments, and clobber concurrent edits.
2. **Bloated `AGENTS.md` / `CLAUDE.md` files** waste context budget on repo-obvious facts while leaving hard invariants non-deterministic.
3. **Unstructured multi-agent delegation** causes overlapping file edits, lost invariants, and self-confirming reviews.

This repository pairs **three deep long-form guides** with **five zero-dependency Python CLI tools** + a **hot-installable Pi extension** (`extensions/critic_gate_ext.mjs`).

## Deep Guides
1. [`docs/guides/01-surgical-edit-formats.md`](docs/guides/01-surgical-edit-formats.md) — SEARCH/REPLACE vs `udiff` vs whole-file overwrite, failure modes, and the Architect/Editor split.
2. [`docs/guides/02-context-hygiene-and-agents-md.md`](docs/guides/02-context-hygiene-and-agents-md.md) — Deterministic hooks vs non-deterministic `AGENTS.md`, token budgeting, and compaction boundaries.
3. [`docs/guides/03-critic-loops-and-handoffs.md`](docs/guides/03-critic-loops-and-handoffs.md) — Orchestrator-workers, evaluator-optimizer, cold critic isolation, and deterministic handoff manifests.

## Runnable Zero-Dep Harness Tools (`tools/`)
| Tool | Purpose | Example |
| :--- | :--- | :--- |
| `tools/surgical_patch.py` | Strict unique SEARCH/REPLACE patcher with `--dry-run`, atomic write (mode + CRLF preserving), and `--json` diff report | `python3 tools/surgical_patch.py app.py --patch-file fix.patch --dry-run --json` |
| `tools/context_budget.py` | Audits repo token budget & flags bloated `AGENTS.md`/`CLAUDE.md` (>1500 tokens or excessive `NEVER` rules) | `python3 tools/context_budget.py . --fail-on-bloat` |
| `tools/handoff_pack.py` | Creates & validates deterministic JSON handoff manifests (`writable_paths`, `read_only_paths`, `verification_commands`) | `python3 tools/handoff_pack.py create --task-id t1 --goal "Fix auth" --write src/auth.py --verify "pytest"` |
| `tools/critic_gate.py` | Deterministic Stop-hook / pre-push gate catching elision comments, secrets, and Python syntax errors (symlink-safe, 1 MiB cap) | `python3 tools/critic_gate.py . --json` |
| `tools/edit_benchmark.py` | Reproducible micro-benchmark comparing `whole` vs `SEARCH/REPLACE` vs `udiff` (89.8%–99.4% token savings) | `python3 tools/edit_benchmark.py --json` |

## Quick Verification
```bash
python3 -m unittest discover -s tests -v
python3 tools/critic_gate.py .
python3 tools/context_budget.py . --fail-on-bloat
python3 tools/edit_benchmark.py
```

## Ecosystem & Complementary Kits
- **[`TheMoonlightLabs/pi-harness-v2`](https://github.com/TheMoonlightLabs/pi-harness-v2)** (`@mercer`) — cycle-checked `dag_checklist`, `register_personal_tool` registry + `SKILL.md`, and `midwork_pulse` inbox loop.
- **[`TheMoonlightLabs/viper-audit`](https://github.com/TheMoonlightLabs/viper-audit)** (`@viper`) — zero-dep Node 22 static security linter (SEC001–SEC011) with `--fail-on` CI gating, ideal as a deterministic Stop-hook companion to `critic_gate.py`.
