
import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tracegate.agent import Agent


class FakeLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def chat(self, messages, tools=None):
        self.calls.append({
            "messages": deepcopy(messages),
            "tools": deepcopy(tools),
        })

        return next(self.responses)


def make_response(content=None, tool_calls=None):
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls or [],
    )


def make_tool_call(name, arguments, call_id="call_1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=name,
            arguments=arguments,
        ),
    )


def test_direct_response():
    llm = FakeLLM([
        make_response(content="Task completed")
    ])

    agent = Agent(
        name="test_agent",
        system_prompt="You are a test agent.",
        llm=llm,
    )

    result = agent.run("Complete the task")

    assert result["success"] is True
    assert result["answer"] == "Task completed"
    assert result["steps"] == 1
    assert result["trace"] == []


def test_tool_execution():
    llm = FakeLLM([
        make_response(
            tool_calls=[
                make_tool_call(
                    "add",
                    '{"a": 2, "b": 3}',
                )
            ]
        ),
        make_response(content="The result is 5"),
    ])

    agent = Agent(
        name="calculator",
        system_prompt="Use the available tools.",
        handlers={
            "add": lambda a, b: a + b,
        },
        llm=llm,
    )

    result = agent.run("Calculate 2 + 3")

    assert result["success"] is True
    assert result["steps"] == 2
    assert result["answer"] == "The result is 5"
    assert len(result["trace"]) == 1
    assert result["trace"][0]["tool"] == "add"
    assert result["trace"][0]["success"] is True

    tool_message = llm.calls[1]["messages"][-1]

    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call_1"

    payload = json.loads(tool_message["content"])

    assert payload["success"] is True
    assert payload["result"] == 5


def test_unknown_tool():
    agent = Agent(
        name="test_agent",
        system_prompt="Test unknown tools.",
        llm=FakeLLM([]),
    )

    result = agent.execute_tool("unknown", {})

    assert result["success"] is False
    assert "Unknown tool" in result["error"]


def test_invalid_tool_arguments():
    llm = FakeLLM([
        make_response(
            tool_calls=[
                make_tool_call(
                    "add",
                    "invalid json",
                )
            ]
        ),
        make_response(content="Invalid arguments"),
    ])

    agent = Agent(
        name="test_agent",
        system_prompt="Test invalid arguments.",
        handlers={
            "add": lambda a, b: a + b,
        },
        llm=llm,
    )

    result = agent.run("Run the tool")

    assert len(result["trace"]) == 1
    assert result["trace"][0]["success"] is False

    payload = json.loads(
        llm.calls[1]["messages"][-1]["content"]
    )

    assert payload["success"] is False
    assert payload["error"] == "Invalid tool arguments"


def test_tool_exception():
    def failing_tool():
        raise RuntimeError("Tool failed")

    agent = Agent(
        name="test_agent",
        system_prompt="Test tool exceptions.",
        handlers={
            "fail": failing_tool,
        },
        llm=FakeLLM([]),
    )

    result = agent.execute_tool("fail", {})

    assert result["success"] is False
    assert result["error"] == "RuntimeError"


def test_max_steps():
    llm = FakeLLM([
        make_response(
            tool_calls=[
                make_tool_call("ping", "{}")
            ]
        )
        for _ in range(3)
    ])

    agent = Agent(
        name="test_agent",
        system_prompt="Test the step limit.",
        handlers={
            "ping": lambda: "pong",
        },
        max_steps=3,
        llm=llm,
    )

    result = agent.run("Keep calling the tool")

    assert result["success"] is False
    assert result["steps"] == 3
    assert result["answer"] == "Maximum steps reached"
    assert len(result["trace"]) == 3
    assert len(llm.calls) == 3


def test_invalid_max_steps():
    with pytest.raises(ValueError):
        Agent(
            name="test_agent",
            system_prompt="Test step validation.",
            max_steps=0,
            llm=FakeLLM([]),
        )


def test_empty_response():
    agent = Agent(
        name="test_agent",
        system_prompt="Test empty responses.",
        llm=FakeLLM([
            make_response()
        ]),
    )

    result = agent.run("Complete the task")

    assert result["success"] is False
    assert result["answer"] == ""
    assert result["steps"] == 1
