"""Claude Code PreToolUse hook: block file edits outside the allowed paths or on pinned files.

Claude Code sends the tool call as JSON on stdin. Exit 0 lets it run; exit 2 blocks it and
shows stderr to Claude so it can change course. See https://code.claude.com/docs/en/hooks
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from scope_guard.config import MANIFEST_PATH, Config, matches

PATH_KEYS = {
    "Edit": "file_path",
    "Write": "file_path",
    "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}


def pinned_files(root: Path) -> set[str]:
    manifest = root / MANIFEST_PATH
    if not manifest.exists():
        return set()
    lines = manifest.read_text(encoding="utf-8").splitlines()
    return {line.split("  ", 1)[1] for line in lines if "  " in line}


def decide(payload: dict, root: Path, config: Config) -> tuple[bool, str]:
    key = PATH_KEYS.get(payload.get("tool_name", ""))
    if key is None:
        return True, "not a file edit"
    raw = (payload.get("tool_input") or {}).get(key)
    if not raw:
        return False, "edit has no file path"
    root = root.resolve()
    target = Path(raw)
    if not target.is_absolute():
        target = root / target
    target = target.resolve()
    try:
        rel = target.relative_to(root).as_posix()
    except ValueError:
        return False, f"{raw} is outside the project ({root}); edits there are not allowed"
    if matches(rel, config.pin) or rel in pinned_files(root):
        return False, (
            f"{rel} is pinned (eval code, validation data or config). Do not change it; "
            "if the task truly needs it, stop and ask the user."
        )
    if config.allow and not matches(rel, config.allow):
        return False, (
            f"{rel} is outside this task's scope. Allowed paths: {', '.join(config.allow)} "
            "(see .claude/scope.json). Stay inside them or ask the user to widen the scope."
        )
    return True, f"{rel} is in scope"


def main() -> int:
    payload = json.load(sys.stdin)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    ok, reason = decide(payload, root, Config.load(root))
    if ok:
        return 0
    print(f"scope-guard blocked this edit: {reason}", file=sys.stderr)
    return 2
