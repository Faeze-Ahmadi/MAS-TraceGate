from groq import BadRequestError
import json
import time

from tracegate.budget import BudgetExceededError
from tracegate.llm import GroqLLM


class Agent:
    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools=None,
        handlers=None,
        max_steps: int = 10,
        llm=None,
        budget=None,
    ):
        if max_steps < 1:
            raise ValueError("max_steps must be positive")

        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.handlers = handlers or {}
        self.max_steps = max_steps
        self.llm = llm if llm is not None else GroqLLM()
        self.budget = budget

    def execute_tool(self, name, arguments):
        if name not in self.handlers:
            return {
                "success": False,
                "error": f"Unknown tool: {name}",
            }

        try:
            if not isinstance(arguments, dict):
                raise ValueError(
                    "Tool arguments must be an object"
                )

            result = self.handlers[name](**arguments)

            return {
                "success": True,
                "result": result,
            }

        except Exception as exc:
            return {
                "success": False,
                "error": type(exc).__name__,
            }

    def run(self, task: str):
        messages = [
            {
                "role": "system",
                "content": self.system_prompt,
            },
            {
                "role": "user",
                "content": task,
            },
        ]

        trace = []

        for step in range(1, self.max_steps + 1):
            if self.budget is not None:
                try:
                    self.budget.consume(self.name)

                except BudgetExceededError:
                    return {
                        "agent": self.name,
                        "success": False,
                        "answer": "LLM call budget exhausted",
                        "steps": step - 1,
                        "trace": trace,
                        "budget_exhausted": True,
                    }

            try:
                response = self.llm.chat(
                    messages,
                    tools=self.tools,
                )

            except BadRequestError as exc:
                if "tool_use_failed" not in str(exc):
                    raise

                allowed_tools = ", ".join(
                    tool["function"]["name"]
                    for tool in (self.tools or [])
                )

                trace.append({
                    "step": step,
                    "event": "tool_validation_error",
                    "success": False,
                    "error": str(exc),
                })

                messages.append({
                    "role": "user",
                    "content": (
                        "Your previous tool call was invalid. "
                        "Use only the following available tools: "
                        f"{allowed_tools}. "
                        "Follow their exact argument schemas "
                        "and continue the original task."
                    ),
                })

                continue

            tool_calls = response.tool_calls or []

            assistant_message = {
                "role": "assistant",
                "content": response.content or "",
            }

            if not tool_calls:
                return {
                    "agent": self.name,
                    "success": bool(response.content),
                    "answer": response.content or "",
                    "steps": step,
                    "trace": trace,
                }

            assistant_message["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in tool_calls
            ]

            messages.append(assistant_message)

            for call in tool_calls:
                name = call.function.name
                arguments = None

                start = time.perf_counter()

                try:
                    arguments = json.loads(
                        call.function.arguments
                    )

                    result = self.execute_tool(
                        name,
                        arguments,
                    )

                except (ValueError, TypeError):
                    result = {
                        "success": False,
                        "error": "Invalid tool arguments",
                    }

                duration = time.perf_counter() - start

                serialized_result = json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str,
                )

                trace.append({
                    "step": step,
                    "tool": name,
                    "tool_call_id": call.id,
                    "success": result["success"],
                    "arguments": arguments,
                    "result": json.loads(serialized_result),
                    "duration_seconds": round(duration, 6),
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": serialized_result,
                })

        return {
            "agent": self.name,
            "success": False,
            "answer": "Maximum steps reached",
            "steps": self.max_steps,
            "trace": trace,
        }
