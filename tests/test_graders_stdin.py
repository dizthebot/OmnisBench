# SPDX-License-Identifier: Apache-2.0
from omnisbench.graders import GRADERS
from omnisbench.graders.stdin_tests import StdinTestsGrader, _normalize
from omnisbench.types import TaskItem

SUM = "```python\na, b = map(int, input().split())\nprint(a + b)\n```"


def _item(cases):
    return TaskItem("q1", "livecodebench", "prompt", cases, "livecodebench", {})


def test_livecodebench_grader_is_registered():
    assert "livecodebench" in GRADERS


def test_passes_when_all_cases_match():
    item = _item([{"input": "2 3\n", "output": "5\n"}, {"input": "10 20\n", "output": "30"}])
    assert StdinTestsGrader().score(SUM, item).passed


def test_fails_on_wrong_output():
    item = _item([{"input": "2 3\n", "output": "6"}])
    result = StdinTestsGrader().score(SUM, item)
    assert not result.passed
    assert result.detail["failed_case"] == 0


def test_fails_on_runtime_error():
    crashing = "```python\nprint(1 / 0)\n```"
    result = StdinTestsGrader().score(crashing, _item([{"input": "", "output": "x"}]))
    assert not result.passed
    assert result.detail["returncode"] != 0


def test_fails_when_no_cases():
    result = StdinTestsGrader().score(SUM, _item([]))
    assert not result.passed
    assert result.detail["reason"] == "no test cases"


def test_normalize_trims_trailing_whitespace_and_blank_lines():
    assert _normalize("5 \n\n\n") == "5"
    assert _normalize("a\r\nb\r\n") == "a\nb"


def _fake_runs(monkeypatch, results):
    """Swap the stdin sandbox for canned (rc, stdout, stderr) results, one per call."""
    calls = []

    def fake(code, stdin, timeout_s):
        calls.append(stdin)
        return results[min(len(calls), len(results)) - 1]

    monkeypatch.setattr("omnisbench.graders.stdin_tests.run_python_io", fake)
    return calls


def test_a_case_that_times_out_once_is_run_again(monkeypatch):
    # A busy machine can push a fast solution past the limit once. One retry keeps
    # a re-grade from flipping a stored pass on load alone.
    calls = _fake_runs(monkeypatch, [(124, "", "TIMEOUT"), (0, "5\n", "")])
    result = StdinTestsGrader().score(SUM, _item([{"input": "2 3\n", "output": "5"}]))
    assert result.passed
    assert len(calls) == 2


def test_a_case_that_times_out_twice_fails_and_says_so(monkeypatch):
    calls = _fake_runs(monkeypatch, [(124, "", "TIMEOUT")])
    result = StdinTestsGrader().score(SUM, _item([{"input": "2 3\n", "output": "5"}]))
    assert not result.passed
    assert result.detail["returncode"] == 124
    assert result.detail["stderr"] == "TIMEOUT"
    assert len(calls) == 2


def test_a_wrong_answer_is_not_retried(monkeypatch):
    calls = _fake_runs(monkeypatch, [(0, "6\n", "")])
    assert not StdinTestsGrader().score(SUM, _item([{"input": "2 3\n", "output": "5"}])).passed
    assert len(calls) == 1
