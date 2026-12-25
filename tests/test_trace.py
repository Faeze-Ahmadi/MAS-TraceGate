
import json
from types import SimpleNamespace

from tracegate.agent import Agent


class FakeLLM:
    def __init__(self, responses):
        self.responses = iter(responses)

    def chat(self, messages, tools=None):
        return next(self.responses)


def run_tool(name, arguments, handlers):
    call = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(
            name=name,
            arguments=arguments,
        ),
    )

    llm = FakeLLM([
        SimpleNamespace(
            content="",
            tool_calls=[call],
        ),
        SimpleNamespace(
            content="Completed",
            tool_calls=[],
        ),
    ])

    agent = Agent(
        name="coder",
        system_prompt="Test agent",
        handlers=handlers,
        llm=llm,
    )

    return agent.run("Execute the tool")


def test_trace_records_arguments():
    result = run_tool(
        "read_file",
        json.dumps({"path": "solution.py"}),
        {"read_file": lambda path: "print(42)"},
    )

    entry = result["trace"][0]

    assert entry["arguments"] == {
        "path": "solution.py",
    }

    assert entry["tool"] == "read_file"
    assert entry["step"] == 1
    assert entry["tool_call_id"] == "call_1"


def test_trace_records_tool_result():
    result = run_tool(
        "inspect",
        "{}",
        {"inspect": lambda: "Completed"},
    )

    entry = result["trace"][0]

    assert entry["success"] is True

    assert entry["result"] == {
        "success": True,
        "result": "Completed",
    }


def test_trace_records_duration():
    result = run_tool(
        "inspect",
        "{}",
        {"inspect": lambda: "Completed"},
    )

    duration = result["trace"][0]["duration_seconds"]

    assert isinstance(duration, float)
    assert duration >= 0


def test_trace_records_invalid_arguments():
    result = run_tool(
        "inspect",
        "{invalid_json",
        {"inspect": lambda: "Completed"},
    )

    entry = result["trace"][0]

    assert entry["arguments"] is None
    assert entry["success"] is False

    assert entry["result"] == {
        "success": False,
        "error": "Invalid tool arguments",
    }


def test_trace_distinguishes_execution_failure():
    result = run_tool(
        "run_python",
        json.dumps({"path": "solution.py"}),
        {
            "run_python": lambda path: {
                "exit_code": 1,
                "stdout": "",
                "stderr": "AssertionError",
                "timed_out": False,
            },
        },
    )

    entry = result["trace"][0]

    assert entry["success"] is True
    assert entry["result"]["success"] is True

    evidence = entry["result"]["result"]

    assert evidence["exit_code"] == 1
    assert evidence["stderr"] == "AssertionError"
    assert evidence["timed_out"] is False
