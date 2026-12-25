
from pathlib import Path

from tracegate.evidence import Evidence, EvidenceGate
from tracegate.integrity import ReferenceIntegrity
from tracegate.tools.sandbox import DockerSandbox


class ReferenceTestRunner:
    def __init__(
        self,
        workspace,
        reference_files,
        timeout=30,
    ):
        self.workspace = Path(workspace).resolve()

        self.integrity = ReferenceIntegrity(
            self.workspace,
            reference_files,
        )

        self.reference_files = tuple(
            path.relative_to(self.workspace).as_posix()
            for path in self.integrity.reference_files
        )

        self.sandbox = DockerSandbox(
            self.workspace,
            timeout=timeout,
        )

        self.gate = EvidenceGate()

    def run(self):
        before = self.integrity.verify()

        if not before["valid"]:
            return {
                "accepted": False,
                "reason": "Reference integrity violation",
                "integrity": before,
                "executions": [],
            }

        executions = []

        for path in self.reference_files:
            result = self.sandbox.run(
                ["python", "-B", "--", path]
            )

            evidence = Evidence.from_result(result)
            decision = self.gate.evaluate(evidence)

            executions.append({
                "file": path,
                "evidence": result,
                "decision": decision,
            })

        after = self.integrity.verify()

        if not after["valid"]:
            return {
                "accepted": False,
                "reason": "Reference integrity violation",
                "integrity": after,
                "executions": executions,
            }

        accepted = all(
            execution["decision"]["accepted"]
            for execution in executions
        )

        return {
            "accepted": accepted,
            "reason": (
                "All reference tests passed"
                if accepted
                else "Reference tests failed"
            ),
            "integrity": after,
            "executions": executions,
        }
