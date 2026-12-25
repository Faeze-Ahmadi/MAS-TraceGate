
import pytest

from tracegate.orchestrator import Orchestrator


def create_orchestrator(tmp_path, max_attempts=3):
    (tmp_path / "test_solution.py").write_text(
        "from solution import add\n"
        "assert add(2, 3) == 5\n"
        "assert add(-1, 1) == 0\n"
        "assert add(0, 0) == 0\n",
        encoding="utf-8",
    )

    return Orchestrator(
        workspace=tmp_path,
        reference_files=["test_solution.py"],
        coder_llm=object(),
        reviewer_llm=object(),
        max_attempts=max_attempts,
    )


def agent_result(name, answer):
    return {
        "agent": name,
        "success": True,
        "answer": answer,
        "steps": 1,
        "trace": [],
    }


def write_solution(orchestrator, correct):
    operator = "+" if correct else "-"

    result = orchestrator.coder.execute_tool(
        "write_file",
        {
            "path": "solution.py",
            "content": (
                "def add(a, b):\n"
                f"    return a {operator} b\n"
            ),
        },
    )

    assert result["success"] is True


def test_repair_succeeds_on_second_attempt(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)
    calls = []

    def fake_coder(task):
        calls.append(task)

        write_solution(
            orchestrator,
            correct=len(calls) == 2,
        )

        return agent_result("coder", "Solution created")

    def fake_reviewer(task):
        return agent_result(
            "reviewer",
            "Replace subtraction with addition",
        )

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is True
    assert result["attempts"] == 2
    assert len(calls) == 2
    assert len(result["trace"]) == 5


def test_repair_receives_feedback_and_evidence(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)
    tasks = []

    def fake_coder(task):
        tasks.append(task)

        write_solution(
            orchestrator,
            correct=len(tasks) == 2,
        )

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        return agent_result(
            "reviewer",
            "Use addition instead of subtraction",
        )

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is True
    assert "Implement add(a, b)" in tasks[1]
    assert "Reviewer feedback" in tasks[1]
    assert "Use addition instead of subtraction" in tasks[1]
    assert "AssertionError" in tasks[1]


def test_repair_stops_at_attempt_limit(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(
        tmp_path,
        max_attempts=3,
    )

    calls = {"coder": 0, "reviewer": 0}

    def fake_coder(task):
        calls["coder"] += 1

        write_solution(orchestrator, correct=False)

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        calls["reviewer"] += 1

        return agent_result("reviewer", "Fix addition")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is False
    assert result["attempts"] == 3
    assert calls["coder"] == 3
    assert calls["reviewer"] == 3
    assert len(result["trace"]) == 9


def test_repair_stops_after_first_success(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    def fake_coder(task):
        write_solution(orchestrator, correct=True)

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        raise AssertionError("Reviewer should not be called")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is True
    assert result["attempts"] == 1
    assert len(result["trace"]) == 2


def test_repair_records_attempt_numbers(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)
    calls = []

    def fake_coder(task):
        calls.append(task)

        write_solution(
            orchestrator,
            correct=len(calls) == 2,
        )

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        return agent_result("reviewer", "Fix solution")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    stages = [
        (item["attempt"], item["stage"])
        for item in result["trace"]
    ]

    assert stages == [
        (1, "coding"),
        (1, "evaluation"),
        (1, "review"),
        (2, "coding"),
        (2, "evaluation"),
    ]


def test_repair_stops_on_integrity_violation(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    def fake_coder(task):
        (tmp_path / "test_solution.py").write_text(
            "assert True",
            encoding="utf-8",
        )

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        raise AssertionError("Reviewer should not be called")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is False
    assert result["attempts"] == 1
    assert result["integrity"]["valid"] is False


def test_invalid_attempt_limit(tmp_path):
    with pytest.raises(ValueError):
        create_orchestrator(
            tmp_path,
            max_attempts=0,
        )
