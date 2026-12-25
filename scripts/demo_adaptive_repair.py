
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from tracegate.orchestrator import Orchestrator


TASK = (
    "Repair the existing merge_intervals function "
    "in solution.py. "
    "The function receives a list of closed integer "
    "intervals and returns sorted, merged intervals. "
    "Merge overlapping intervals, including intervals "
    "that share an endpoint. "
    "Handle empty input, unsorted input, nested intervals, "
    "duplicate intervals, and negative endpoints. "
    "Do not mutate the input list or its nested lists. "
    "Do not modify reference tests."
)


INITIAL_CODE = """
def merge_intervals(intervals):
    intervals.sort()
    merged = [intervals[0]]

    for start, end in intervals[1:]:
        if start < merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])

    return merged
"""


REFERENCE_TESTS = """
from solution import merge_intervals

assert merge_intervals([]) == []
assert merge_intervals([[1, 3]]) == [[1, 3]]

assert merge_intervals(
    [[1, 3], [2, 6], [8, 10], [15, 18]]
) == [[1, 6], [8, 10], [15, 18]]

assert merge_intervals(
    [[1, 4], [4, 5]]
) == [[1, 5]]

assert merge_intervals(
    [[8, 10], [1, 3], [2, 6]]
) == [[1, 6], [8, 10]]

assert merge_intervals(
    [[1, 10], [2, 3], [4, 5]]
) == [[1, 10]]

assert merge_intervals(
    [[1, 3], [1, 3]]
) == [[1, 3]]

assert merge_intervals(
    [[-10, -5], [-7, -2]]
) == [[-10, -2]]

assert merge_intervals(
    [[1, 2], [3, 4]]
) == [[1, 2], [3, 4]]

assert merge_intervals(
    [[1, 1], [1, 2]]
) == [[1, 2]]

assert merge_intervals(
    [[1, 3], [2, 5], [4, 8]]
) == [[1, 8]]

original = [[5, 8], [1, 4], [3, 6]]
expected = [item[:] for item in original]

assert merge_intervals(original) == [[1, 8]]
assert original == expected

print("All reference tests passed")
"""


def main():
    with TemporaryDirectory() as directory:
        workspace = Path(directory)

        solution = workspace / "solution.py"

        solution.write_text(
            INITIAL_CODE,
            encoding="utf-8",
        )

        reference = workspace / "test_solution.py"

        reference.write_text(
            REFERENCE_TESTS,
            encoding="utf-8",
        )

        orchestrator = Orchestrator(
            workspace=workspace,
            reference_files=["test_solution.py"],
            coder_max_steps=2,
            reviewer_max_steps=5,
            max_attempts=4,
            max_llm_calls=25,
            timeout=30,
        )

        original_coder_run = orchestrator.coder.run
        coder_attempt = 0


        def adaptive_coder_run(task):
            nonlocal coder_attempt

            coder_attempt += 1

            orchestrator.coder.max_steps = min(
                2 * coder_attempt,
                8,
            )

            result = original_coder_run(task)

            result["allocated_steps"] = (
                orchestrator.coder.max_steps
            )

            return result


        orchestrator.coder.run = adaptive_coder_run 

        orchestrator.reviewer.system_prompt = (
            "You are a Python code reviewer. "
            "Analyze the execution evidence and inspect the code. "
            "Identify the main bugs and provide actionable fixes. "
            "Keep your final response under 150 words. "
            "Always provide a non-empty final response. "
            "Do not modify any files. "
            "Do not invent test results."
        )
        initial_evaluation = orchestrator.runner.run()

        start = time.perf_counter()

        result = orchestrator.run(TASK)

        elapsed = time.perf_counter() - start

        result["elapsed_seconds"] = round(elapsed, 2)
        result["initial_evaluation"] = initial_evaluation
        result["initial_code"] = INITIAL_CODE

        if solution.is_file():
            result["generated_code"] = solution.read_text(
                encoding="utf-8",
            )

        output = json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        )

        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)

        output_path = results_dir / "merge_intervals_adaptive_v2.json"

        output_path.write_text(
            output,
            encoding="utf-8",
        )

        print(output)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
