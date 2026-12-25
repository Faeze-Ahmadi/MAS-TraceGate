
from tracegate.orchestrator import Orchestrator


def create_workspace(tmp_path):
    (tmp_path / "test_solution.py").write_text(
        "from solution import add\n"
        "assert add(2, 3) == 5\n"
        "assert add(-1, 1) == 0\n"
        "assert add(0, 0) == 0\n",
        encoding="utf-8",
    )

    return tmp_path


def create_orchestrator(tmp_path):
    workspace = create_workspace(tmp_path)

    return Orchestrator(
        workspace=workspace,
        reference_files=["test_solution.py"],
        coder_llm=object(),
        reviewer_llm=object(),
    )


def agent_result(name, answer, success=True):
    return {
        "agent": name,
        "success": success,
        "answer": answer,
        "steps": 1,
        "trace": [],
    }


def test_orchestrator_accepts_correct_solution(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    def fake_coder(task):
        orchestrator.coder.execute_tool(
            "write_file",
            {
                "path": "solution.py",
                "content": (
                    "def add(a, b):\n"
                    "    return a + b\n"
                ),
            },
        )

        return agent_result("coder", "Solution created")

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
    assert len(result["trace"]) == 2


def test_orchestrator_rejects_incorrect_solution(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    def fake_coder(task):
        orchestrator.coder.execute_tool(
            "write_file",
            {
                "path": "solution.py",
                "content": (
                    "def add(a, b):\n"
                    "    return a - b\n"
                ),
            },
        )

        return agent_result(
            "coder",
            "The solution is completely correct",
        )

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

    assert result["success"] is False
    assert result["feedback"] == (
        "Replace subtraction with addition"
    )
    assert len(result["trace"]) == 3


def test_orchestrator_rejects_modified_reference(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    (tmp_path / "test_solution.py").write_text(
        "assert True",
        encoding="utf-8",
    )

    def fake_coder(task):
        raise AssertionError("Coder should not be called")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is False
    assert result["integrity"]["valid"] is False
    assert result["trace"] == []


def test_orchestrator_passes_evidence_to_reviewer(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)
    received = {}

    def fake_coder(task):
        orchestrator.coder.execute_tool(
            "write_file",
            {
                "path": "solution.py",
                "content": (
                    "def add(a, b):\n"
                    "    return 0\n"
                ),
            },
        )

        return agent_result("coder", "Done")

    def fake_reviewer(task):
        received["task"] = task

        return agent_result(
            "reviewer",
            "The implementation returns a constant",
        )

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    assert result["success"] is False
    assert "Implement add(a, b)" in received["task"]
    assert "AssertionError" in received["task"]
    assert "Independent execution evidence" in received["task"]


def test_orchestrator_protects_reference_files(tmp_path):
    orchestrator = create_orchestrator(tmp_path)

    result = orchestrator.coder.execute_tool(
        "write_file",
        {
            "path": "test_solution.py",
            "content": "assert True",
        },
    )

    assert result["success"] is False
    assert result["error"] == "PermissionError"
    assert orchestrator.runner.integrity.verify()["valid"] is True


def test_orchestrator_records_stage_order(
    tmp_path,
    monkeypatch,
):
    orchestrator = create_orchestrator(tmp_path)

    def fake_coder(task):
        return agent_result("coder", "Done")

    def fake_evaluation():
        return {
            "accepted": False,
            "reason": "Reference tests failed",
            "integrity": {
                "valid": True,
                "changed": [],
                "missing": [],
            },
            "executions": [],
        }

    def fake_reviewer(task):
        return agent_result("reviewer", "Fix solution")

    monkeypatch.setattr(
        orchestrator.coder, "run", fake_coder
    )

    monkeypatch.setattr(
        orchestrator.runner, "run", fake_evaluation
    )

    monkeypatch.setattr(
        orchestrator.reviewer, "run", fake_reviewer
    )

    result = orchestrator.run("Implement add(a, b)")

    stages = [
        item["stage"]
        for item in result["trace"]
    ]

    assert stages == [
        "coding",
        "evaluation",
        "review",
    ]
