
from pathlib import Path
import re


class FileSystemTools:
    def __init__(self, workspace, protected_files=None):
        self.root = Path(workspace).resolve()
        self.max_read_chars = 12000
        self.max_matches = 50

        self.protected_files = frozenset(
            self._safe_path(path)
            for path in (protected_files or [])
        )

    def _safe_path(self, path: str) -> Path:
        target = (self.root / path).resolve()

        if not target.is_relative_to(self.root):
            raise ValueError("Access outside workspace is not allowed")

        return target

    def read_file(self, path: str) -> str:
        target = self._safe_path(path)

        if not target.is_file():
            raise FileNotFoundError(path)

        content = target.read_text(encoding="utf-8")

        if len(content) > self.max_read_chars:
            return content[:self.max_read_chars] + "\n[Content truncated]"

        return content

    def write_file(self, path: str, content: str) -> str:
        target = self._safe_path(path)

        if (
            Path(path).name.lower() == "conftest.py"
            or target.name.lower() == "conftest.py"
        ):
            raise ValueError("Modifying conftest.py is not allowed")

        if target in self.protected_files:
            raise PermissionError("Reference file is protected")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        return f"Written: {path}"

    def grep(self, pattern: str, path: str = ".") -> str:
        target = self._safe_path(path)
        regex = re.compile(pattern)
        results = []

        if target.is_file():
            files = [target]
        elif target.is_dir():
            files = (
                file
                for file in target.rglob("*")
                if file.is_file()
                and not any(
                    part in {".git", ".venv", "__pycache__"}
                    for part in file.parts
                )
            )
        else:
            raise FileNotFoundError(path)

        for file in files:
            try:
                if not file.resolve().is_relative_to(self.root):
                    continue

                if file.stat().st_size > 1_000_000:
                    continue

                content = file.read_text(encoding="utf-8")

                for line_number, line in enumerate(
                    content.splitlines(), 1
                ):
                    if regex.search(line):
                        relative = file.relative_to(self.root)
                        results.append(
                            f"{relative}:{line_number}: {line}"
                        )

                        if len(results) >= self.max_matches:
                            return "\n".join(results)

            except UnicodeDecodeError:
                continue

        return "\n".join(results) if results else "No matches found"
