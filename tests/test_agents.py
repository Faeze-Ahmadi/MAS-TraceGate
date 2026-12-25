
from tracegate.agent import Agent
from tracegate.agents import create_coder, create_reviewer


def test_create_coder(tmp_path):
    llm = object()
    coder = create_coder(tmp_path, llm=llm)

    assert isinstance(coder, Agent)
    assert coder.name == "coder"
    assert coder.max_steps == 10
    assert coder.llm is llm


def test_create_reviewer(tmp_path):
    llm = object()
    reviewer = create_reviewer(tmp_path, llm=llm)

    assert isinstance(reviewer, Agent)
    assert reviewer.name == "reviewer"
    assert reviewer.max_steps == 5
    assert reviewer.llm is llm


def test_coder_tools(tmp_path):
    coder = create_coder(tmp_path, llm=object())

    expected = {
        "read_file",
        "write_file",
        "grep",
        "run_python",
    }

    names = {
        tool["function"]["name"]
        for tool in coder.tools
    }

    assert names == expected
    assert set(coder.handlers) == expected


def test_reviewer_tools(tmp_path):
    reviewer = create_reviewer(tmp_path, llm=object())

    expected = {"read_file", "grep"}

    names = {
        tool["function"]["name"]
        for tool in reviewer.tools
    }

    assert names == expected
    assert set(reviewer.handlers) == expected


def test_reviewer_cannot_write(tmp_path):
    reviewer = create_reviewer(tmp_path, llm=object())

    target = tmp_path / "solution.py"
    target.write_text("original", encoding="utf-8")

    result = reviewer.execute_tool(
        "write_file",
        {
            "path": "solution.py",
            "content": "modified",
        },
    )

    assert result["success"] is False
    assert target.read_text(encoding="utf-8") == "original"


def test_reviewer_cannot_execute(tmp_path):
    reviewer = create_reviewer(tmp_path, llm=object())

    result = reviewer.execute_tool(
        "run_python",
        {"path": "solution.py"},
    )

    assert result["success"] is False


def test_custom_step_limits(tmp_path):
    coder = create_coder(
        tmp_path,
        llm=object(),
        max_steps=4,
    )

    reviewer = create_reviewer(
        tmp_path,
        llm=object(),
        max_steps=2,
    )

    assert coder.max_steps == 4
    assert reviewer.max_steps == 2
