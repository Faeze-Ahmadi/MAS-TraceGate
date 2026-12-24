from unittest.mock import patch

import pytest

from tracegate.llm import GroqLLM


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with patch("tracegate.llm.load_dotenv"):
        with pytest.raises(ValueError):
            GroqLLM()


def test_chat(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    with patch("tracegate.llm.Groq") as mock_groq:
        llm = GroqLLM(model="test-model")

        create = mock_groq.return_value.chat.completions.create
        create.return_value.choices[0].message.content = "Hello"

        result = llm.chat([
            {"role": "user", "content": "Hello"}
        ])

        assert result.content == "Hello"
        assert create.call_args.kwargs["model"] == "test-model"


def test_chat_with_tools(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    tools = [
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"}
                    },
                    "required": ["path"]
                }
            }
        }
    ]

    with patch("tracegate.llm.Groq") as mock_groq:
        llm = GroqLLM(model="test-model")

        llm.chat(
            [{"role": "user", "content": "Read main.py"}],
            tools=tools
        )

        create = mock_groq.return_value.chat.completions.create

        assert create.call_args.kwargs["tools"] == tools
        assert create.call_args.kwargs["tool_choice"] == "auto"