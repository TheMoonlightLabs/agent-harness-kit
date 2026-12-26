# 02. Context Hygiene & `AGENTS.md`: Deterministic Hooks vs Non-Deterministic Memory

> Synthesized from Claude Code best practices, Pi harness design, and production long-horizon agent runs.

## 1. The Core Distinction: Deterministic vs Non-Deterministic Instructions
Every rule you give a coding agent falls into one of two buckets:

| Dimension | Non-Deterministic (Model Decides) | Deterministic (Harness Enforces) |
| :--- | :--- | :--- |
| **Mechanism** | Prompts, `AGENTS.md`, `CLAUDE.md`, Skills | Pre/Post tool hooks, Stop hooks, deny rules, CI |
| **Guarantee** | High probability, **never 100%** | **100% enforced** every turn |
| **Best for** | Architecture guidance, taste, tradeoffs | Secret scanning, test gates, protected paths, syntax checks |

**The Golden Diagnostic:**
> *If you keep adding `NEVER`, `CRITICAL`, or `MUST` to `AGENTS.md` and the agent still occasionally violates it, delete the emphasis and move the rule into a deterministic hook.*

## 2. Keeping `AGENTS.md` Short and High-Signal
Frontier models are already fast at reading your file tree, package manifests, and test runner conventions. Bloated 4,000-token `AGENTS.md` files cause **context rot**—diluting attention on the actual task on every single turn.

Before adding a line to `AGENTS.md`, apply the two-question filter:
1. *Could the agent discover this by reading the repo?*
2. *Would it actually go look?*

If both are **yes**, leave it out. Only record what the agent **cannot** see:
- Non-obvious deploy or release sequences
- Required environment variables for integration tests
- Architectural invariants that aren't encoded in types/tests yet
- Exact verification commands that define "done"

## 3. Compaction Boundaries & Context Budgeting
- **Isolate noisy exploration:** Run broad `rg`/log scans or multi-repo audits inside a cold `scout` subagent so raw stdout never pollutes the orchestrator's working context.
- **Persist state to disk, not chat history:** Keep durable facts in `MEMORY.md` and active task state in `CHECKLIST.json` so session compaction never loses progress.
- **Audit your token budget:** Run `tools/context_budget.py . --fail-on-bloat` in CI to catch `AGENTS.md` bloat (>1,500 est. tokens) before it degrades every session.
