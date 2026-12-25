
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tracegate.agent import Agent
from tracegate.tools.registry import build_tools


def main():
    with TemporaryDirectory(prefix="tracegate-") as directory:
        workspace = Path(directory)

        tools, handlers = build_tools(workspace)

        agent = Agent(
            name="coding_agent",
            system_prompt=(
                "You are a Python coding agent. "
                "Use the available tools to write and execute Python code. "
                "Report the actual execution result. "
                "Do not claim success without execution evidence."
            ),
            tools=tools,
            handlers=handlers,
            max_steps=6,
        )

        task = (
            "Create a Python file named solution.py "
            "that calculates the sum of integers from 1 to 10 "
            "and prints the result. "
            "Execute the file using run_python "
            "and report the actual output."
        )

        result = agent.run(task)

        print(json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        ))


if __name__ == "__main__":
    main()
