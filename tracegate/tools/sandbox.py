import subprocess
import uuid
from pathlib import Path


class DockerSandbox:
    def __init__(
        self,
        workspace,
        image="python:3.12-slim",
        timeout=30
    ):
        self.workspace = Path(workspace).resolve()
        self.image = image
        self.timeout = timeout

    def run(self, command):
        name = f"tracegate-{uuid.uuid4().hex}"

        args = [
            "docker", "run",
            "--rm",
            "--name", name,
            "--pull", "never",
            "--network", "none",
            "--memory", "256m",
            "--memory-swap", "256m",
            "--cpus", "1",
            "--pids-limit", "64",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--user", "1000:1000",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--mount",
            f"type=bind,source={self.workspace},target=/workspace,readonly",
            "-w", "/workspace",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            self.image,
            *command
        ]

        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout
            )

            return {
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "timed_out": False
            }

        except subprocess.TimeoutExpired:
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": "Execution timed out",
                "timed_out": True
            }

        finally:
            subprocess.run(
                ["docker", "rm", "-f", name],
                capture_output=True,
                timeout=15
            )