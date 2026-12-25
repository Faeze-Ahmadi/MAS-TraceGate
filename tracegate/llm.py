import os

from dotenv import load_dotenv
from groq import Groq


class GroqLLM:
    def __init__(self, model=None):
        load_dotenv()

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing")

        self.model = model or os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        )

        self.client = Groq(
            api_key=api_key,
            timeout=30.0,
            max_retries=2
        )

    def chat(self, messages, tools=None):
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_completion_tokens": 1024
        }

        if tools:
            params["tools"] = tools
            params["tool_choice"] = "auto"

        response = self.client.chat.completions.create(
            **params
        )

        return response.choices[0].message
