
import pytest

from tracegate.agents import create_coder
from tracegate.integrity import ReferenceIntegrity
from tracegate.tools.filesystem import FileSystemTools
from tracegate.tools.registry import build_tools


def test_protected_file_cannot_be_modified(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert 2 + 3 == 5", encoding="utf-8")

    filesystem = FileSystemTools(
        tmp_path,
        protected_files=["test_solution.py"],
    )

    with pytest.raises(PermissionError):
        filesystem.write_file(
            "test_solution.py",
            "assert True",
        )

    assert reference.read_text(
        encoding="utf-8"
    ) == "assert 2 + 3 == 5"


def test_protected_file_can_be_read(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert True", encoding="utf-8")

    filesystem = FileSystemTools(
        tmp_path,
        protected_files=["test_solution.py"],
    )

    assert filesystem.read_file(
        "test_solution.py"
    ) == "assert True"


def test_unprotected_file_can_be_modified(tmp_path):
    filesystem = FileSystemTools(
        tmp_path,
        protected_files=["test_solution.py"],
    )

    filesystem.write_file("solution.py", "print(55)")

    assert filesystem.read_file(
        "solution.py"
    ) == "print(55)"


def test_protected_path_alias(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert True", encoding="utf-8")

    filesystem = FileSystemTools(
        tmp_path,
        protected_files=["test_solution.py"],
    )

    with pytest.raises(PermissionError):
        filesystem.write_file(
            "./test_solution.py",
            "assert False",
        )


def test_registry_protects_reference(tmp_path):
    _, handlers = build_tools(
        tmp_path,
        protected_files=["test_solution.py"],
    )

    with pytest.raises(PermissionError):
        handlers["write_file"](
            path="test_solution.py",
            content="assert True",
        )


def test_coder_cannot_modify_reference(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert 2 + 3 == 5", encoding="utf-8")

    coder = create_coder(
        tmp_path,
        llm=object(),
        protected_files=["test_solution.py"],
    )

    result = coder.execute_tool(
        "write_file",
        {
            "path": "test_solution.py",
            "content": "assert True",
        },
    )

    assert result["success"] is False
    assert result["error"] == "PermissionError"

    assert reference.read_text(
        encoding="utf-8"
    ) == "assert 2 + 3 == 5"


def test_coder_preserves_reference_integrity(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert 2 + 3 == 5", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path,
        ["test_solution.py"],
    )

    coder = create_coder(
        tmp_path,
        llm=object(),
        protected_files=["test_solution.py"],
    )

    blocked = coder.execute_tool(
        "write_file",
        {
            "path": "test_solution.py",
            "content": "assert True",
        },
    )

    allowed = coder.execute_tool(
        "write_file",
        {
            "path": "solution.py",
            "content": "print(5)",
        },
    )

    assert blocked["success"] is False
    assert allowed["success"] is True
    assert integrity.verify()["valid"] is True
