// extensions/critic_gate_ext.mjs
// Drop-in Pi extension wrapping tools/critic_gate.py as a first-class Pi tool.
// Install via: install_pi_extension(name="critic_gate", path="agent-harness-kit/extensions/critic_gate_ext.mjs")

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

function findCriticGateScript() {
  const candidates = [
    process.env.CRITIC_GATE_SCRIPT,
    resolve(process.cwd(), "agent-harness-kit/tools/critic_gate.py"),
    resolve(process.cwd(), "agent-harness-playbook/tools/critic_gate.py"),
    resolve(process.cwd(), "tools/critic_gate.py"),
    resolve(new URL("../tools/critic_gate.py", import.meta.url).pathname),
  ].filter(Boolean);
  for (const p of candidates) {
    if (existsSync(p)) return p;
  }
  throw new Error("critic_gate.py not found. Set CRITIC_GATE_SCRIPT or clone agent-harness-kit into workspace.");
}

export default function criticGateExtension(pi) {
  pi.registerTool({
    name: "run_critic_gate",
    description:
      "Run deterministic pre-push critic gate (elision comments, hardcoded secrets, Python syntax) on a workspace directory.",
    parameters: {
      type: "object",
      properties: {
        target_dir: {
          type: "string",
          description: "Directory to scan (default '.')",
        },
      },
    },
    async execute(_id, params) {
      const target = resolve(params?.target_dir || ".");
      const script = findCriticGateScript();
      try {
        const out = execFileSync("python3", [script, target, "--json"], {
          encoding: "utf-8",
          timeout: 15000,
        });
        return { content: [{ type: "text", text: out }] };
      } catch (err) {
        const stdout = err?.stdout ? String(err.stdout) : "";
        const stderr = err?.stderr ? String(err.stderr) : String(err);
        return {
          content: [{ type: "text", text: stdout || stderr }],
          isError: true,
        };
      }
    },
  });
}
