
from dataclasses import FrozenInstanceError

import pytest

from tracegate.evidence import Evidence, EvidenceGate


def test_evidence_from_result():
    result = {
        "exit_code": 0,
        "stdout": "55\n",
        "stderr": "",
        "timed_out": False,
    }

    evidence = Evidence.from_result(result)

    assert evidence.exit_code == 0
    assert evidence.stdout == "55\n"
    assert evidence.stderr == ""
    assert evidence.timed_out is False


def test_successful_execution():
    evidence = Evidence(
        exit_code=0,
        stdout="55",
        stderr="",
        timed_out=False,
    )

    result = EvidenceGate().evaluate(evidence)

    assert result["accepted"] is True
    assert result["reason"] == "Execution completed successfully"


def test_failed_execution():
    evidence = Evidence(
        exit_code=1,
        stdout="",
        stderr="RuntimeError",
        timed_out=False,
    )

    result = EvidenceGate().evaluate(evidence)

    assert result["accepted"] is False
    assert result["reason"] == "Execution failed"


def test_execution_timeout():
    evidence = Evidence(
        exit_code=-1,
        stdout="",
        stderr="Execution timed out",
        timed_out=True,
    )

    result = EvidenceGate().evaluate(evidence)

    assert result["accepted"] is False
    assert result["reason"] == "Execution timed out"


def test_timeout_priority():
    evidence = Evidence(
        exit_code=0,
        stdout="55",
        stderr="",
        timed_out=True,
    )

    result = EvidenceGate().evaluate(evidence)

    assert result["accepted"] is False
    assert result["reason"] == "Execution timed out"


def test_evidence_immutability():
    evidence = Evidence(
        exit_code=0,
        stdout="55",
        stderr="",
        timed_out=False,
    )

    with pytest.raises(FrozenInstanceError):
        evidence.exit_code = 1
