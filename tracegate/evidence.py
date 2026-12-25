
from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool

    @classmethod
    def from_result(cls, result):
        return cls(
            exit_code=result["exit_code"],
            stdout=result["stdout"],
            stderr=result["stderr"],
            timed_out=result["timed_out"],
        )


class EvidenceGate:
    def evaluate(self, evidence):
        if evidence.timed_out:
            return {
                "accepted": False,
                "reason": "Execution timed out",
            }

        if evidence.exit_code != 0:
            return {
                "accepted": False,
                "reason": "Execution failed",
            }

        return {
            "accepted": True,
            "reason": "Execution completed successfully",
        }
