# 03. Critic Loops & Multi-Agent Handoffs

> Applying Anthropic's *Building Effective Agents* patterns (Orchestrator-Workers + Evaluator-Optimizer) to real autonomous coding.

## 1. Why Self-Review Fails
When the same agent context that wrote a feature is asked *"Does this look good?"*, it suffers from **confirmation bias**: it already rationalized every shortcut, missing bounds check, and edge case during implementation.

The fix is **Cold Critic Isolation** (the Evaluator-Optimizer pattern):
1. **Plan:** Orchestrator defines scope, invariants, and verification commands.
2. **Implement:** Worker executes inside its scoped paths and runs unit tests.
3. **Cold Critic:** A fresh `reviewer` subagent—with **zero** prior implementation rationalization—reads the diff + tests and hunts for security bugs, missing error handling, and spec drift.
4. **Deterministic Gate:** Before push/PR, `tools/critic_gate.py` enforces zero elision comments, zero hardcoded secrets, and valid syntax.

## 2. Deterministic Multi-Agent Handoffs
Free-form prose delegation (*"Hey worker, clean up the auth module"*) causes overlapping file edits and missed verification steps. Instead, pass a **structured handoff manifest** generated and validated by `tools/handoff_pack.py`:

```json
{
  "schema_version": "1.0",
  "task_id": "auth-retry-01",
  "goal": "Add exponential backoff to token refresh without changing public signature",
  "writable_paths": ["src/auth/refresh.py", "tests/test_refresh.py"],
  "read_only_paths": ["src/auth/config.py"],
  "invariants": ["Zero new third-party dependencies", "Preserve RefreshError exception type"],
  "verification_commands": ["python3 -m unittest discover -s tests -v"]
}
```

### Key Guardrails
- **Disjoint write sets:** No two concurrent workers may share any path in `writable_paths`.
- **Explicit verification commands:** A worker is never "done" until every command in `verification_commands` exits `0`.
- **Machine-readable failure:** `handoff_pack.py validate` exits non-zero if `writable_paths` and `read_only_paths` overlap or if required fields are missing.
