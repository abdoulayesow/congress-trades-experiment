#!/usr/bin/env node
// PostToolUse hook: Warn when money-critical files are edited.
// Runs after Edit or Write on risk_manager.py, broker.py, or claude_engine.py.
// Returns a message reminding to run the Reviewer agent.
// Exit code 0 = passthrough (non-blocking).

const MONEY_CRITICAL_FILES = [
  "risk_manager.py",
  "broker.py",
  "claude_engine.py",
  "position_tracker.py",
];

function main() {
  let input = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", (chunk) => { input += chunk; });
  process.stdin.on("end", () => {
    try {
      const event = JSON.parse(input);
      const filePath = event?.tool_input?.file_path ?? "";

      const matched = MONEY_CRITICAL_FILES.find((f) => filePath.endsWith(f));

      if (matched) {
        const response = JSON.stringify({
          decision: "approve",
          reason: `MONEY-CRITICAL FILE EDITED: ${matched}. All five agents (PM, Architect, Trading Expert, Developer, Reviewer) must review changes to this file. Run the Reviewer agent before marking this story done. Check: no VIP bypass (D3), risk engine stays deterministic (D6), no orphaned stops.`,
        });
        process.stdout.write(response);
      }

      process.exit(0);
    } catch {
      process.exit(0);
    }
  });
}

main();
