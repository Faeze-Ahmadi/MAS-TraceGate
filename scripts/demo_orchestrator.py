
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from tracegate.orchestrator import Orchestrator


TASK = (
    "Create a file named solution.py containing "
    "a function is_prime(n) that returns True "
    "if n is a prime integer and False otherwise. "
    "Handle negative integers, zero, and one correctly. "
    "Do not modify the reference tests."
)


REFERENCE_TESTS = """
from solution import is_prime

assert is_prime(-7) is False
assert is_prime(0) is False
assert is_prime(1) is False
assert is_prime(2) is True
assert is_prime(3) is True
assert is_prime(4) is False
assert is_prime(9) is False
assert is_prime(17) is True
assert is_prime(25) is False
assert is_prime(97) is True
assert is_prime(121) is False
assert is_prime(997) is True

print("All reference tests passed")
"""


def main():
    with TemporaryDirectory() as directory:
        workspace = Path(directory)

        reference = workspace / "test_solution.py"

        reference.write_text(
            REFERENCE_TESTS,
            encoding="utf-8",
        )

        orchestrator = Orchestrator(
            workspace=workspace,
            reference_files=["test_solution.py"],
            coder_max_steps=10,
            reviewer_max_steps=5,
            max_attempts=3,
            max_llm_calls=20,
            timeout=30,
        )

        start = time.perf_counter()

        result = orchestrator.run(TASK)

        elapsed = time.perf_counter() - start

        result["elapsed_seconds"] = round(elapsed, 2)

        solution = workspace / "solution.py"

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

        output_path = results_dir / "prime_enhanced_trace.json"

        output_path.write_text(
            output,
            encoding="utf-8",
        )

        print(output)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
