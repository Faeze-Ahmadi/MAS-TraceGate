
import json
from pathlib import Path

from tracegate.agents import create_coder, create_reviewer
from tracegate.budget import Budget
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
        max_llm_calls=None,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")

        self.workspace = Path(workspace).resolve()
        self.reference_files = tuple(reference_files)
        self.max_attempts = max_attempts

        if max_llm_calls is None:
            max_llm_calls = max_attempts * (
                coder_max_steps + reviewer_max_steps
            )

        self.budget = Budget(max_llm_calls)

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
            budget=self.budget,
        )

        self.reviewer = create_reviewer(
            self.workspace,
            llm=reviewer_llm,
            max_steps=reviewer_max_steps,
            budget=self.budget,
        )

    def _result(
        self,
        success,
        reason,
        attempts,
        trace,
        **extra,
    ):
        return {
            "success": success,
            "reason": reason,
            "attempts": attempts,
            "trace": trace,
            "budget": self.budget.snapshot(),
            **extra,
        }

    def run(self, task):
        trace = []
        current_task = task
        feedback = None

        for attempt in range(1, self.max_attempts + 1):
            integrity = self.runner.integrity.verify()

            if not integrity["valid"]:
                return self._result(
                    False,
                    "Reference integrity violation",
                    attempt - 1,
                    trace,
                    integrity=integrity,
                )

            if self.budget.exhausted:
                return self._result(
                    False,
                    "LLM call budget exhausted",
                    attempt - 1,
                    trace,
                    feedback=feedback,
                )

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

            if not evaluation["integrity"]["valid"]:
                return self._result(
                    False,
                    evaluation["reason"],
                    attempt,
                    trace,
                    integrity=evaluation["integrity"],
                )

            if evaluation["accepted"]:
                return self._result(
                    True,
                    evaluation["reason"],
                    attempt,
                    trace,
                )

            if self.budget.exhausted:
                return self._result(
                    False,
                    "LLM call budget exhausted",
                    attempt,
                    trace,
                    feedback=feedback,
                )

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

            if self.budget.exhausted:
                return self._result(
                    False,
                    "LLM call budget exhausted",
                    attempt,
                    trace,
                    feedback=feedback,
                )

            current_task = (
                f"Original task:\n{task}\n\n"
                f"Previous attempt: {attempt}\n\n"
                f"Reviewer feedback:\n{feedback}\n\n"
                f"Execution evidence:\n{evidence}\n\n"
                "Inspect and repair the existing implementation. "
                "Do not modify reference tests. "
                "Execute the repaired solution."
            )

        return self._result(
            False,
            evaluation["reason"],
            self.max_attempts,
            trace,
            feedback=feedback,
        )
