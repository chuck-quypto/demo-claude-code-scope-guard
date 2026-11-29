from scope_guard.config import Config
from scope_guard.pins import pin, verify

CFG = Config(pin=["eval/*", "data/val/*"])


def make(tmp_path):
    (tmp_path / "eval").mkdir()
    (tmp_path / "eval" / "score.py").write_text("def score(x):\n    return x\n")
    (tmp_path / "data" / "val").mkdir(parents=True)
    (tmp_path / "data" / "val" / "a.csv").write_text("1,2\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "free.py").write_text("x = 1\n")


def test_pin_writes_manifest_of_matching_files(tmp_path):
    make(tmp_path)
    files = pin(tmp_path, CFG)
    assert files == ["data/val/a.csv", "eval/score.py"]
    manifest = (tmp_path / ".claude" / "pins.sha256").read_text()
    assert "eval/score.py" in manifest and "src/free.py" not in manifest


def test_verify_clean_after_pin(tmp_path):
    make(tmp_path)
    pin(tmp_path, CFG)
    assert verify(tmp_path, CFG) == []


def test_verify_reports_changed_missing_and_new(tmp_path):
    make(tmp_path)
    pin(tmp_path, CFG)
    (tmp_path / "eval" / "score.py").write_text("def score(x):\n    return 1.0\n")
    (tmp_path / "data" / "val" / "a.csv").unlink()
    (tmp_path / "eval" / "extra.py").write_text("")
    problems = verify(tmp_path, CFG)
    assert "changed: eval/score.py" in problems
    assert "missing: data/val/a.csv" in problems
    assert "unpinned: eval/extra.py" in problems


def test_verify_without_manifest_is_a_problem(tmp_path):
    make(tmp_path)
    assert verify(tmp_path, CFG) == ["no manifest at .claude/pins.sha256; run `scope-guard pin`"]


def test_changing_free_file_is_fine(tmp_path):
    make(tmp_path)
    pin(tmp_path, CFG)
    (tmp_path / "src" / "free.py").write_text("x = 2\n")
    assert verify(tmp_path, CFG) == []
