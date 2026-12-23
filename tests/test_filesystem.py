import pytest

from tracegate.tools.filesystem import FileSystemTools

@pytest.fixture
def workspace(tmp_path):
    return FileSystemTools(tmp_path)

def test_read_file(workspace):
    (workspace.root / "sample.py").write_text(
        "print('hello')",
        encoding="utf-8"
    )

    result = workspace.read_file("sample.py")

    assert result == "print('hello')"

def test_write_file(workspace):
    result = workspace.write_file(
        "src/main.py",
        "print('hello')"
    )

    assert result == "Written: src/main.py"
    assert (workspace.root / "src/main.py").exists()

def test_write_creates_directories(workspace):
    workspace.write_file("a/b/c.py", "x = 10")

    assert (workspace.root / "a/b/c.py").read_text(
        encoding="utf-8"
    ) == "x = 10"

def test_prevent_path_traversal(workspace):
    with pytest.raises(ValueError):
        workspace.read_file("../outside.py")

def test_prevent_conftest_modification(workspace):
    with pytest.raises(ValueError):
        workspace.write_file("conftest.py", "pass")

def test_grep(workspace):
    (workspace.root / "main.py").write_text(
        "def calculate():\n    return 42",
        encoding="utf-8"
    )

    result = workspace.grep("calculate")

    assert "main.py:1" in result

def test_grep_no_matches(workspace):
    (workspace.root / "main.py").write_text(
        "x = 10",
        encoding="utf-8"
    )

    assert workspace.grep("not_found") == "No matches found"