
import pytest

from tracegate.tools.registry import build_tools


def test_tool_names(tmp_path):
    tools, handlers = build_tools(tmp_path)

    names = {tool["function"]["name"] for tool in tools}

    assert len(tools) == 4
    assert names == {
        "read_file",
        "write_file",
        "grep",
        "run_python",
    }
    assert names == set(handlers)


def test_tool_schema(tmp_path):
    tools, _ = build_tools(tmp_path)

    for tool in tools:
        assert tool["type"] == "function"

        function = tool["function"]
        parameters = function["parameters"]

        assert function["description"]
        assert parameters["type"] == "object"
        assert parameters["additionalProperties"] is False
        assert set(parameters["required"]).issubset(
            parameters["properties"]
        )


def test_read_handler(tmp_path):
    _, handlers = build_tools(tmp_path)

    (tmp_path / "example.txt").write_text(
        "Hello TraceGate",
        encoding="utf-8",
    )

    result = handlers["read_file"](path="example.txt")

    assert result == "Hello TraceGate"


def test_write_handler(tmp_path):
    _, handlers = build_tools(tmp_path)

    handlers["write_file"](
        path="example.py",
        content="print('Hello')",
    )

    assert (tmp_path / "example.py").read_text(
        encoding="utf-8"
    ) == "print('Hello')"


def test_grep_handler(tmp_path):
    _, handlers = build_tools(tmp_path)

    (tmp_path / "example.py").write_text(
        "def calculate():\n    return 42",
        encoding="utf-8",
    )

    result = handlers["grep"](pattern="calculate")

    assert "example.py:1:" in result
    assert "def calculate():" in result


def test_workspace_boundary(tmp_path):
    _, handlers = build_tools(tmp_path)

    with pytest.raises(ValueError):
        handlers["write_file"](
            path="../outside.py",
            content="blocked",
        )


def test_run_python_handler(tmp_path, monkeypatch):
    (tmp_path / "example.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    def fake_run(self, command):
        assert command == ["python", "--", "example.py"]

        return {
            "exit_code": 0,
            "stdout": "Hello\n",
            "stderr": "",
            "timed_out": False,
        }

    monkeypatch.setattr(
        "tracegate.tools.registry.DockerSandbox.run",
        fake_run,
    )

    _, handlers = build_tools(tmp_path)

    result = handlers["run_python"](path="example.py")

    assert result["exit_code"] == 0
    assert result["stdout"] == "Hello\n"
    assert result["timed_out"] is False


def test_run_python_outside_workspace(tmp_path):
    _, handlers = build_tools(tmp_path)

    with pytest.raises(ValueError):
        handlers["run_python"](path="../outside.py")


def test_run_python_invalid_extension(tmp_path):
    _, handlers = build_tools(tmp_path)

    with pytest.raises(ValueError):
        handlers["run_python"](path="example.txt")


def test_run_python_missing_file(tmp_path):
    _, handlers = build_tools(tmp_path)

    with pytest.raises(FileNotFoundError):
        handlers["run_python"](path="missing.py")
