# AGENTS.md — Exemplar Minimal Repo Memory

This file follows the playbook's own rule: **only document what an agent cannot infer by reading the code**.

## Invariants
- Zero third-party dependencies in `tools/` — Python 3.10+ stdlib only.
- Every CLI tool in `tools/` must support `--json` for machine-readable agent integration and exit non-zero on validation failure.

## Verification (Deterministic Gate)
Before pushing or opening a PR, run:
```bash
python3 -m unittest discover -s tests -v
python3 tools/critic_gate.py .
python3 tools/context_budget.py . --fail-on-bloat
```
