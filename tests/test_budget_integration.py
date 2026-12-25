
import json
from types import SimpleNamespace

import pytest

from tracegate.agent import Agent
from tracegate.budget import Budget
from tracegate.orchestrator import Orchestrator


class FakeLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    def chat(self, messages, tools=None):
        self.calls += 1
        return next(self.responses)


def make_response(content="", tool_calls=None):
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls or [],
    )


def make_tool_call(name, arguments, call_id="call_1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=name,
            arguments=json.dumps(arguments),
        ),
    )


def create_workspace(tmp_path, valid=True):
    solution = tmp_path / "solution.py"

    solution.write_text(
        "def add(a, b):\n"
        f"    return a {'+' if valid else '-'} b\n",
        encoding="utf-8",
    )

    reference = tmp_path / "test_solution.py"

    reference.write_text(
        "from solution import add\n"
        "assert add(2, 3) == 5\n"
        "assert add(-1, 1) == 0\n",
        encoding="utf-8",
    )

    return tmp_path


def test_agent_consumes_budget():
    budget = Budget(5)

    llm = FakeLLM([
        make_response("Completed"),
    ])

    agent = Agent(
        name="coder",
        system_prompt="Test agent",
        llm=llm,
        budget=budget,
    )

    result = agent.run("Solve the task")

    assert result["success"] is True
    assert llm.calls == 1
    assert budget.used_calls == 1
    assert budget.usage == {"coder": 1}


def test_agent_stops_when_budget_exhausted():
    budget = Budget(1)

    llm = FakeLLM([
        make_response(
            tool_calls=[
                make_tool_call("inspect", {}),
            ],
        ),
    ])

    agent = Agent(
        name="coder",
        system_prompt="Test agent",
        handlers={"inspect": lambda: "Done"},
        llm=llm,
        budget=budget,
        max_steps=5,
    )

    result = agent.run("Inspect the code")

    assert result["success"] is False
    assert result["budget_exhausted"] is True
    assert result["steps"] == 1
    assert len(result["trace"]) == 1
    assert llm.calls == 1
    assert budget.remaining == 0


def test_orchestrator_shared_budget(tmp_path):
    workspace = create_workspace(tmp_path)

    orchestrator = Orchestrator(
        workspace,
        ["test_solution.py"],
        coder_llm=FakeLLM([]),
        reviewer_llm=FakeLLM([]),
        max_llm_calls=10,
    )

    assert orchestrator.coder.budget is orchestrator.budget
    assert orchestrator.reviewer.budget is orchestrator.budget


def test_success_with_last_budget_call(tmp_path):
    workspace = create_workspace(tmp_path)

    coder_llm = FakeLLM([
        make_response("Completed"),
    ])

    reviewer_llm = FakeLLM([])

    orchestrator = Orchestrator(
        workspace,
        ["test_solution.py"],
        coder_llm=coder_llm,
        reviewer_llm=reviewer_llm,
        max_llm_calls=1,
    )

    result = orchestrator.run("Implement addition")

    assert result["success"] is True
    assert result["budget"]["exhausted"] is True
    assert result["budget"]["used_calls"] == 1
    assert coder_llm.calls == 1
    assert reviewer_llm.calls == 0


def test_budget_blocks_reviewer(tmp_path):
    workspace = create_workspace(
        tmp_path,
        valid=False,
    )

    coder_llm = FakeLLM([
        make_response("Completed"),
    ])

    reviewer_llm = FakeLLM([])

    orchestrator = Orchestrator(
        workspace,
        ["test_solution.py"],
        coder_llm=coder_llm,
        reviewer_llm=reviewer_llm,
        max_attempts=3,
        max_llm_calls=1,
    )

    result = orchestrator.run("Implement addition")

    assert result["success"] is False
    assert result["reason"] == "LLM call budget exhausted"
    assert result["attempts"] == 1
    assert coder_llm.calls == 1
    assert reviewer_llm.calls == 0
    assert result["budget"]["remaining"] == 0


def test_shared_usage_blocks_next_attempt(tmp_path):
    workspace = create_workspace(
        tmp_path,
        valid=False,
    )

    coder_llm = FakeLLM([
        make_response("Completed"),
    ])

    reviewer_llm = FakeLLM([
        make_response("Replace subtraction with addition"),
    ])

    orchestrator = Orchestrator(
        workspace,
        ["test_solution.py"],
        coder_llm=coder_llm,
        reviewer_llm=reviewer_llm,
        max_attempts=3,
        max_llm_calls=2,
    )

    result = orchestrator.run("Implement addition")

    assert result["success"] is False
    assert result["reason"] == "LLM call budget exhausted"
    assert result["attempts"] == 1
    assert coder_llm.calls == 1
    assert reviewer_llm.calls == 1

    assert result["budget"]["usage"] == {
        "coder": 1,
        "reviewer": 1,
    }


def test_repair_within_budget(tmp_path):
    workspace = create_workspace(
        tmp_path,
        valid=False,
    )

    coder_llm = FakeLLM([
        make_response("First attempt"),
        make_response(
            tool_calls=[
                make_tool_call(
                    "write_file",
                    {
                        "path": "solution.py",
                        "content": (
                            "def add(a, b):\n"
                            "    return a + b\n"
                        ),
                    },
                ),
            ],
        ),
        make_response("Repaired"),
    ])

    reviewer_llm = FakeLLM([
        make_response("Replace subtraction with addition"),
    ])

    orchestrator = Orchestrator(
        workspace,
        ["test_solution.py"],
        coder_llm=coder_llm,
        reviewer_llm=reviewer_llm,
        max_attempts=3,
        max_llm_calls=4,
    )

    result = orchestrator.run("Implement addition")

    assert result["success"] is True
    assert result["attempts"] == 2
    assert result["budget"]["used_calls"] == 4
    assert result["budget"]["remaining"] == 0

    assert result["budget"]["usage"] == {
        "coder": 3,
        "reviewer": 1,
    }


def test_invalid_orchestrator_budget(tmp_path):
    workspace = create_workspace(tmp_path)

    with pytest.raises(ValueError):
        Orchestrator(
            workspace,
            ["test_solution.py"],
            coder_llm=FakeLLM([]),
            reviewer_llm=FakeLLM([]),
            max_llm_calls=0,
        )
