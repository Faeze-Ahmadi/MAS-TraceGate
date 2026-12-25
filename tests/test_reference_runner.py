
from tracegate.test_runner import ReferenceTestRunner
from tracegate.tools.sandbox import DockerSandbox


def create_workspace(tmp_path, solution):
    (tmp_path / "solution.py").write_text(
        solution,
        encoding="utf-8",
    )

    (tmp_path / "test_solution.py").write_text(
        "from solution import add\n"
        "assert add(2, 3) == 5\n"
        "assert add(-1, 1) == 0\n"
        "assert add(0, 0) == 0\n",
        encoding="utf-8",
    )

    return tmp_path


def test_runner_accepts_correct_solution(tmp_path):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    result = runner.run()

    assert result["accepted"] is True
    assert result["integrity"]["valid"] is True
    assert len(result["executions"]) == 1
    assert result["executions"][0]["evidence"]["exit_code"] == 0


def test_runner_rejects_incorrect_solution(tmp_path):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a - b\n",
    )

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    result = runner.run()

    assert result["accepted"] is False
    assert result["integrity"]["valid"] is True
    assert result["executions"][0]["evidence"]["exit_code"] != 0
    assert "AssertionError" in result["executions"][0]["evidence"]["stderr"]


def test_runner_rejects_modified_reference(tmp_path):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    (workspace / "test_solution.py").write_text(
        "assert True",
        encoding="utf-8",
    )

    result = runner.run()

    assert result["accepted"] is False
    assert result["integrity"]["valid"] is False
    assert result["executions"] == []


def test_runner_rejects_missing_reference(tmp_path):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    (workspace / "test_solution.py").unlink()

    result = runner.run()

    assert result["accepted"] is False
    assert result["integrity"]["valid"] is False
    assert result["executions"] == []


def test_runner_rejects_timeout(tmp_path, monkeypatch):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    def fake_run(self, command):
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": "",
            "timed_out": True,
        }

    monkeypatch.setattr(DockerSandbox, "run", fake_run)

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    result = runner.run()

    assert result["accepted"] is False
    assert result["executions"][0]["evidence"]["timed_out"] is True


def test_runner_checks_integrity_after_execution(
    tmp_path,
    monkeypatch,
):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    def fake_run(self, command):
        (workspace / "test_solution.py").write_text(
            "assert True",
            encoding="utf-8",
        )

        return {
            "exit_code": 0,
            "stdout": "",
            "stderr": "",
            "timed_out": False,
        }

    monkeypatch.setattr(DockerSandbox, "run", fake_run)

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
    )

    result = runner.run()

    assert result["accepted"] is False
    assert result["integrity"]["valid"] is False
    assert len(result["executions"]) == 1


def test_runner_requires_all_references_to_pass(tmp_path):
    workspace = create_workspace(
        tmp_path,
        "def add(a, b):\n"
        "    return a + b\n",
    )

    (workspace / "test_second.py").write_text(
        "from solution import add\n"
        "assert add(2, 3) == 10\n",
        encoding="utf-8",
    )

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py", "test_second.py"],
    )

    result = runner.run()

    assert result["accepted"] is False
    assert len(result["executions"]) == 2
    assert result["executions"][0]["decision"]["accepted"] is True
    assert result["executions"][1]["decision"]["accepted"] is False
