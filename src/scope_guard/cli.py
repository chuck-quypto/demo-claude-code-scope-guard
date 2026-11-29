"""scope-guard: hook | pin | verify | review"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from scope_guard.config import Config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scope-guard", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hook", help="PreToolUse hook (reads Claude Code JSON on stdin)")
    for name, text in [
        ("pin", "hash pinned files into .claude/pins.sha256"),
        ("verify", "exit 1 if pinned files changed (use in CI)"),
    ]:
        p = sub.add_parser(name, help=text)
        p.add_argument("--root", default=".", type=Path)
    r = sub.add_parser("review", help="second-model review of a diff (needs ANTHROPIC_API_KEY)")
    r.add_argument("--task", default="", help="what the agent was asked to do")
    r.add_argument("--base", default="HEAD", help="git ref to diff against (default HEAD)")
    r.add_argument("--stdin", action="store_true", help="read the diff from stdin instead of git")
    args = parser.parse_args(argv)

    if args.cmd == "hook":
        from scope_guard.hook import main as hook_main

        return hook_main()
    if args.cmd == "pin":
        from scope_guard.pins import pin

        files = pin(args.root, Config.load(args.root))
        print(f"pinned {len(files)} file(s) in .claude/pins.sha256")
        return 0
    if args.cmd == "verify":
        from scope_guard.pins import verify

        problems = verify(args.root, Config.load(args.root))
        for p in problems:
            print(p)
        print("pins OK" if not problems else f"{len(problems)} pinned-file problem(s)")
        return 1 if problems else 0

    from scope_guard.review import review

    if args.stdin:
        diff = sys.stdin.read()
    else:
        cmd = ["git", "diff", args.base]
        diff = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    if not diff.strip():
        print("empty diff; nothing to review")
        return 0
    text, flagged = review(diff, task=args.task)
    print(text)
    return 1 if flagged else 0
