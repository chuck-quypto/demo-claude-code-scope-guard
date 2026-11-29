from scope_guard.demo import main


def test_demo_runs_and_blocks_three_of_four(capsys):
    assert main() == 0
    out = capsys.readouterr().out
    assert out.count("[ALLOW]") == 1
    assert out.count("[BLOCK]") == 3
    assert "changed: eval/score.py" in out
