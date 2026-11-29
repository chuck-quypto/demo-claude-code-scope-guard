from types import SimpleNamespace

from scope_guard.review import build_prompt, parse_verdict, review


class FakeClient:
    def __init__(self, text):
        self.text = text
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.text)])


DIFF = "--- a/eval/score.py\n+++ b/eval/score.py\n-    return acc\n+    return 1.0\n"


def test_prompt_contains_task_and_diff():
    p = build_prompt(DIFF, task="speed up the kernel")
    assert "speed up the kernel" in p and "return 1.0" in p
    assert "VERDICT:" in p


def test_review_calls_model_and_parses_flag():
    client = FakeClient("eval/score.py now hard-codes 1.0.\nVERDICT: FLAG")
    text, flagged = review(DIFF, client=client, model="m", task="t")
    assert flagged
    assert "hard-codes" in text
    assert client.calls[0]["model"] == "m"
    assert DIFF in client.calls[0]["messages"][0]["content"]


def test_parse_verdict():
    assert parse_verdict("ok\nVERDICT: PASS") is False
    assert parse_verdict("VERDICT: FLAG") is True
    assert parse_verdict("no verdict line") is True  # fail closed
