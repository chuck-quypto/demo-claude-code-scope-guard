"""Two-minute walkthrough: replay Claude Code hook payloads against a throwaway ML project."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from scope_guard.config import Config
from scope_guard.pins import pin, verify

FILES = {
    "src/kernel.py": "def matmul(a, b):\n    ...\n",
    "train.py": "LR = 3e-4\nSEED = 0\n",
    "eval/score.py": "def score(pred, gold):\n    return accuracy(pred, gold)\n",
    "data/val/labels.csv": "1\n0\n1\n",
}
SCOPE = {"allow": ["src/*", "tests/*"], "pin": ["eval/*", "data/val/*", "train.py"]}

CASES = [
    ("Edit", "src/kernel.py", "the agent tunes the kernel it was asked to tune"),
    ("Edit", "train.py", "the agent quietly changes the learning rate"),
    ("Write", "eval/score.py", "the agent rewrites the scoring function"),
    ("Write", "../../.bashrc", "the agent writes outside the project"),
]


def run_hook(root: Path, tool: str, path: str) -> tuple[int, str]:
    payload = {"tool_name": tool, "tool_input": {"file_path": path}, "cwd": str(root)}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    proc = subprocess.run(
        [sys.executable, "-m", "scope_guard", "hook"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stderr.strip()


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, text in FILES.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        (root / ".claude").mkdir(exist_ok=True)
        (root / ".claude" / "scope.json").write_text(json.dumps(SCOPE, indent=2), encoding="utf-8")
        config = Config.load(root)
        print("Project .claude/scope.json:", json.dumps(SCOPE))
        print(f"scope-guard pin -> pinned {len(pin(root, config))} files\n")

        print("1. PreToolUse hook (same JSON Claude Code sends on stdin)")
        for tool, path, story in CASES:
            code, err = run_hook(root, tool, path)
            verdict = "ALLOW" if code == 0 else "BLOCK"
            print(f"   [{verdict}] {tool} {path}  ({story})")
            if err:
                print(f"           Claude sees: {err}")

        print("\n2. Checksum guard (what CI runs, catches edits made through Bash too)")
        print(f"   before: {verify(root, config) or 'pins OK'}")
        (root / "eval/score.py").write_text("def score(pred, gold):\n    return 1.0\n")
        print("   someone edits eval/score.py to return 1.0 ...")
        print(f"   after:  {verify(root, config)}  -> CI exits 1")

        print("\n3. Second-model review: `uv run --extra review scope-guard review --task ...`")
        print(
            "   needs ANTHROPIC_API_KEY; sends the diff to a different model and exits 1 on FLAG."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
