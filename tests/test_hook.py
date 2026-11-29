import json
import os
import subprocess
import sys

from scope_guard.config import Config
from scope_guard.hook import decide

CFG = Config(allow=["src/*", "tests/*"], pin=["eval/*"])


def payload(tool, path, key="file_path"):
    return {"tool_name": tool, "tool_input": {key: path}}


def test_allows_edit_inside_allowed_paths(tmp_path):
    ok, _ = decide(payload("Edit", str(tmp_path / "src" / "model.py")), tmp_path, CFG)
    assert ok


def test_relative_paths_resolve_against_project_root(tmp_path):
    ok, _ = decide(payload("Write", "tests/test_x.py"), tmp_path, CFG)
    assert ok


def test_blocks_edit_outside_allowed_paths(tmp_path):
    ok, reason = decide(payload("Edit", str(tmp_path / "train.py")), tmp_path, CFG)
    assert not ok
    assert "train.py" in reason and "outside this task's scope" in reason


def test_blocks_pinned_file_even_if_allowed(tmp_path):
    cfg = Config(allow=["*"], pin=["eval/*"])
    ok, reason = decide(payload("MultiEdit", str(tmp_path / "eval" / "score.py")), tmp_path, cfg)
    assert not ok
    assert "pinned" in reason


def test_blocks_path_outside_project(tmp_path):
    outside = tmp_path.parent / "elsewhere.py"
    ok, reason = decide(payload("Write", str(outside)), tmp_path, Config(allow=["*"]))
    assert not ok
    assert "outside the project" in reason


def test_blocks_dotdot_escape(tmp_path):
    ok, _ = decide(payload("Write", "src/../../x.py"), tmp_path, CFG)
    assert not ok


def test_notebook_edit_uses_notebook_path(tmp_path):
    ok, _ = decide(payload("NotebookEdit", "notes/a.ipynb", key="notebook_path"), tmp_path, CFG)
    assert not ok


def test_ignores_non_edit_tools(tmp_path):
    ok, _ = decide({"tool_name": "Read", "tool_input": {"file_path": "/etc/passwd"}}, tmp_path, CFG)
    assert ok


def test_empty_allow_list_allows_everything_but_pins(tmp_path):
    cfg = Config(allow=[], pin=["eval/*"])
    assert decide(payload("Edit", "anything.py"), tmp_path, cfg)[0]
    assert not decide(payload("Edit", "eval/x.py"), tmp_path, cfg)[0]


def test_hook_process_exits_2_and_explains_on_stderr(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "scope.json").write_text(json.dumps({"allow": ["src/*"]}))
    data = json.dumps({**payload("Edit", "train.py"), "cwd": str(tmp_path)})
    proc = subprocess.run(
        [sys.executable, "-m", "scope_guard", "hook"],
        input=data,
        capture_output=True,
        text=True,
        env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"},
    )
    assert proc.returncode == 2
    assert "train.py" in proc.stderr
