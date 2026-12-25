
import json
from pathlib import Path

from tracegate.agents import create_coder, create_reviewer
from tracegate.test_runner import ReferenceTestRunner


class Orchestrator:
    def __init__(
        self,
        workspace,
        reference_files,
        coder_llm=None,
        reviewer_llm=None,
        coder_max_steps=10,
        reviewer_max_steps=5,
        timeout=30,
        max_attempts=1,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")

        self.workspace = Path(workspace).resolve()
        self.reference_files = tuple(reference_files)
        self.max_attempts = max_attempts

        self.runner = ReferenceTestRunner(
            self.workspace,
            self.reference_files,
            timeout=timeout,
        )

        self.coder = create_coder(
            self.workspace,
            llm=coder_llm,
            max_steps=coder_max_steps,
            protected_files=self.reference_files,
        )

        self.reviewer = create_reviewer(
            self.workspace,
            llm=reviewer_llm,
            max_steps=reviewer_max_steps,
        )

    def run(self, task):
        trace = []
        current_task = task
        feedback = None

        for attempt in range(1, self.max_attempts + 1):
            integrity = self.runner.integrity.verify()

            if not integrity["valid"]:
                return {
                    "success": False,
                    "reason": "Reference integrity violation",
                    "integrity": integrity,
                    "attempts": attempt - 1,
                    "trace": trace,
                }

            coder_result = self.coder.run(current_task)

            trace.append({
                "attempt": attempt,
                "stage": "coding",
                "result": coder_result,
            })

            evaluation = self.runner.run()

            trace.append({
                "attempt": attempt,
                "stage": "evaluation",
                "result": evaluation,
            })

            if evaluation["accepted"]:
                return {
                    "success": True,
                    "reason": evaluation["reason"],
                    "attempts": attempt,
                    "trace": trace,
                }

            if not evaluation["integrity"]["valid"]:
                return {
                    "success": False,
                    "reason": evaluation["reason"],
                    "integrity": evaluation["integrity"],
                    "attempts": attempt,
                    "trace": trace,
                }

            evidence = json.dumps(
                evaluation,
                ensure_ascii=False,
            )

            review_task = (
                f"Original task:\n{task}\n\n"
                "Independent execution evidence:\n"
                f"{evidence}\n\n"
                "Inspect the implementation and explain "
                "what needs to be corrected."
            )

            reviewer_result = self.reviewer.run(review_task)

            trace.append({
                "attempt": attempt,
                "stage": "review",
                "result": reviewer_result,
            })

            feedback = reviewer_result["answer"]

            current_task = (
                f"Original task:\n{task}\n\n"
                f"Previous attempt: {attempt}\n\n"
                f"Reviewer feedback:\n{feedback}\n\n"
                f"Execution evidence:\n{evidence}\n\n"
                "Inspect and repair the existing implementation. "
                "Do not modify reference tests. "
                "Execute the repaired solution."
            )

        return {
            "success": False,
            "reason": evaluation["reason"],
            "attempts": self.max_attempts,
            "feedback": feedback,
            "trace": trace,
        }
