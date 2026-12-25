
from tracegate.tools.filesystem import FileSystemTools
from tracegate.tools.sandbox import DockerSandbox


def make_tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


def build_tools(workspace, protected_files=None):
    filesystem = FileSystemTools(
        workspace,
        protected_files=protected_files,
    )

    sandbox = DockerSandbox(workspace)

    def run_python(path):
        target = filesystem._safe_path(path)

        if target.suffix != ".py":
            raise ValueError("Only Python files are allowed")

        if not target.is_file():
            raise FileNotFoundError(path)

        relative = target.relative_to(
            filesystem.root
        ).as_posix()

        return sandbox.run(["python", "--", relative])

    tools = [
        make_tool(
            "read_file",
            "Read a file in the workspace.",
            {
                "path": {"type": "string"},
            },
            ["path"],
        ),
        make_tool(
            "write_file",
            "Write content to a file in the workspace.",
            {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            ["path", "content"],
        ),
        make_tool(
            "grep",
            "Search workspace files using a regular expression.",
            {
                "pattern": {"type": "string"},
                "path": {"type": "string"},
            },
            ["pattern"],
        ),
        make_tool(
            "run_python",
            "Execute a Python file in an isolated Docker sandbox.",
            {
                "path": {"type": "string"},
            },
            ["path"],
        ),
    ]

    handlers = {
        "read_file": filesystem.read_file,
        "write_file": filesystem.write_file,
        "grep": filesystem.grep,
        "run_python": run_python,
    }

    return tools, handlers
