
from tracegate.agent import Agent
from tracegate.tools.registry import build_tools



CODER_PROMPT = (
    "You are a Python coding agent. "
    "Generate or repair Python code according to the task. "
    "Use the available tools to inspect, write, and execute code. "
    "Use execution feedback to improve your solution. "
    "Do not modify reference tests. "
    "Run the reference test script when it is available. "
    "Executing a file that only defines functions does not "
    "verify their correctness. "
    "Do not repeat an execution unless the implementation "
    "has changed or there is a specific reason to rerun it. "
    "When the available tests pass, stop calling tools "
    "and provide a concise final response. "
    "Do not claim success without execution evidence."
)



REVIEWER_PROMPT = (
    "You are a Python code reviewer. "
    "Inspect the implementation and available execution evidence. "
    "Identify bugs, logical errors, and missing requirements. "
    "Provide specific and actionable feedback. "
    "Do not modify any files. "
    "Do not invent test results."
)


def create_coder(
    workspace,
    llm=None,
    max_steps=10,
    protected_files=None,
    budget=None,
):
    tools, handlers = build_tools(
        workspace,
        protected_files=protected_files,
    )

    return Agent(
        name="coder",
        system_prompt=CODER_PROMPT,
        tools=tools,
        handlers=handlers,
        max_steps=max_steps,
        llm=llm,
        budget=budget,
    )


def create_reviewer(
    workspace,
    llm=None,
    max_steps=5,
    budget=None,
):
    tools, handlers = build_tools(workspace)

    allowed = {"read_file", "grep"}

    reviewer_tools = [
        tool
        for tool in tools
        if tool["function"]["name"] in allowed
    ]

    reviewer_handlers = {
        name: handler
        for name, handler in handlers.items()
        if name in allowed
    }

    return Agent(
        name="reviewer",
        system_prompt=REVIEWER_PROMPT,
        tools=reviewer_tools,
        handlers=reviewer_handlers,
        max_steps=max_steps,
        llm=llm,
        budget=budget,
    )
