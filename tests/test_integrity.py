
import pytest

from tracegate.integrity import ReferenceIntegrity


def test_unchanged_reference(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert 2 + 3 == 5", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path, ["test_solution.py"]
    )

    result = integrity.verify()

    assert result["valid"] is True
    assert result["changed"] == []
    assert result["missing"] == []


def test_modified_reference(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert 2 + 3 == 5", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path, ["test_solution.py"]
    )

    reference.write_text("assert True", encoding="utf-8")

    result = integrity.verify()

    assert result["valid"] is False
    assert result["changed"] == ["test_solution.py"]
    assert result["missing"] == []


def test_deleted_reference(tmp_path):
    reference = tmp_path / "test_solution.py"
    reference.write_text("assert True", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path, ["test_solution.py"]
    )

    reference.unlink()

    result = integrity.verify()

    assert result["valid"] is False
    assert result["missing"] == ["test_solution.py"]
    assert result["changed"] == []


def test_multiple_references(tmp_path):
    first = tmp_path / "test_first.py"
    second = tmp_path / "test_second.py"

    first.write_text("assert 1 == 1", encoding="utf-8")
    second.write_text("assert 2 == 2", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path,
        ["test_first.py", "test_second.py"],
    )

    first.write_text("assert True", encoding="utf-8")
    second.unlink()

    result = integrity.verify()

    assert result["valid"] is False
    assert result["changed"] == ["test_first.py"]
    assert result["missing"] == ["test_second.py"]


def test_reference_outside_workspace(tmp_path):
    with pytest.raises(ValueError):
        ReferenceIntegrity(
            tmp_path, ["../outside.py"]
        )


def test_empty_reference_list(tmp_path):
    with pytest.raises(ValueError):
        ReferenceIntegrity(tmp_path, [])


def test_missing_initial_reference(tmp_path):
    with pytest.raises(FileNotFoundError):
        ReferenceIntegrity(
            tmp_path, ["missing.py"]
        )


def test_solution_change_is_allowed(tmp_path):
    reference = tmp_path / "test_solution.py"
    solution = tmp_path / "solution.py"

    reference.write_text("assert True", encoding="utf-8")
    solution.write_text("print(20)", encoding="utf-8")

    integrity = ReferenceIntegrity(
        tmp_path, ["test_solution.py"]
    )

    solution.write_text("print(55)", encoding="utf-8")

    result = integrity.verify()

    assert result["valid"] is True
