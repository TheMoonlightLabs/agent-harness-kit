# 01. Surgical Edit Formats: SEARCH/REPLACE vs `udiff` vs Whole-File Overwrite

> Based on empirical lessons from Aider, SWE-agent, Codex, Claude Code, and Pi.

## 1. Why Whole-File Overwrites Fail at Scale
Returning the entire file on every edit (`whole` format) is the default failure mode of naive coding harnesses. It breaks down across four axes:
1. **Output-token latency & cost:** Changing 3 lines in a 900-line file forces the model to emit ~6,000+ output tokens.
2. **Lazy elision (`# ... existing code ...`):** Under long-output pressure, models silently drop unmodified functions and replace them with placeholder comments, destroying production code.
3. **Silent clobbering:** In multi-agent or parallel-lane workflows, a whole-file rewrite blindly overwrites sibling edits made to other regions of the same file.
4. **Review noise:** Diffs become noisy if formatting or trailing newlines drift.

## 2. Comparing Frontier Edit Formats

| Format | Used By | Token Cost | Elision Risk | Failure Mode | Best Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`whole`** | Naive wrappers | Very High | High | Truncation & clobbering | Only use for brand-new files (<150 lines) |
| **`diff` (SEARCH/REPLACE)** | Aider, Pi `edit`, Claude Code `Edit` | Very Low | Near Zero | Ambiguous multi-match or whitespace mismatch | Require exact unique match + 2–3 context lines |
| **`diff-fenced`** | Aider (Gemini tuning) | Very Low | Near Zero | Fence-escaping edge cases | Place path inside fence when model drops outer headers |
| **`udiff` (simplified unified diff)** | GPT-4 Turbo / Codex | Low | Very Low | Line-number drift (`@@ -12,6 +12,7 @@`) | Omit brittle line numbers; match by context hunks |
| **`editor-diff` (Architect/Editor split)** | Aider Architect mode | Low–Med | Near Zero | Two-turn latency | Reasoning model plans in prose; fast editor emits diffs |

## 3. Harness Design Rules for Surgical Patching
1. **Enforce strict uniqueness (`count == 1`):** Never silently patch the first occurrence when `SEARCH` matches multiple times. Fail fast with an actionable error telling the model to include 2–3 surrounding context lines.
2. **Atomic writes only:** Write to a sibling temp file and `os.replace()` so a mid-write crash never leaves a half-written source file.
3. **Dry-run diff preview:** Always support `--dry-run --json` so an agent or critic can inspect the exact unified diff before mutating disk.
4. **Batch disjoint edits:** When touching multiple regions of one file, apply them in one atomic patch operation rather than 5 sequential tool calls.

## 4. Runnable Tool
Use `tools/surgical_patch.py` from this repo:
```bash
python3 tools/surgical_patch.py src/app.py --patch-file fix.patch --dry-run --json
```
Wire it directly into your personal tool registry or Pi extension so every file mutation is uniqueness-checked and atomically applied.
