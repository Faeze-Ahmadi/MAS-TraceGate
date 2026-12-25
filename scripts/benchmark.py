
import argparse
import json
import re
import sys
import time

from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.benchmark_tasks import TASKS
from tracegate.agents import create_coder
from tracegate.budget import Budget
from tracegate.llm import GroqLLM
from tracegate.orchestrator import Orchestrator
from tracegate.test_runner import ReferenceTestRunner


MAX_LLM_CALLS = 25
TIMEOUT = 30

METHODS = [
    "direct_llm",
    "single_agent",
    "mas_tracegate",
]

REVIEWER_PROMPT = (
    "You are a Python code reviewer. "
    "Analyze the execution evidence and inspect the code. "
    "Identify the main bugs and provide actionable fixes. "
    "Keep your final response under 150 words. "
    "Always provide a non-empty final response. "
    "Do not modify any files. "
    "Do not invent test results."
)


def extract_code(text):
    text = (text or "").strip()

    match = re.search(
        r"```(?:python|py)?\s*\n(.*?)```",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    if match:
        return match.group(1).strip()

    return text


def prepare_workspace(workspace, task):
    (workspace / "solution.py").write_text(
        task["initial_code"],
        encoding="utf-8",
    )

    (workspace / "test_solution.py").write_text(
        task["tests"],
        encoding="utf-8",
    )


def run_direct_llm(workspace, task):
    budget = Budget(1)
    llm = GroqLLM()

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
        timeout=TIMEOUT,
    )

    prompt = (
        f"Task:\n{task['task']}\n\n"
        f"Initial code:\n{task['initial_code']}\n\n"
        f"Reference tests:\n{task['tests']}\n\n"
        "Return only the complete Python implementation "
        "for solution.py. Do not return the tests."
    )

    budget.consume("direct_llm")

    response = llm.chat([
        {
            "role": "system",
            "content": "You are a Python coding assistant.",
        },
        {
            "role": "user",
            "content": prompt,
        },
    ])

    code = extract_code(response.content)

    (workspace / "solution.py").write_text(
        code,
        encoding="utf-8",
    )

    evaluation = runner.run()

    return {
        "success": evaluation["accepted"],
        "reason": evaluation["reason"],
        "attempts": 1,
        "budget": budget.snapshot(),
        "trace": [],
        "evaluation": evaluation,
        "raw_response": response.content,
    }


def run_single_agent(workspace, task):
    budget = Budget(MAX_LLM_CALLS)

    runner = ReferenceTestRunner(
        workspace,
        ["test_solution.py"],
        timeout=TIMEOUT,
    )

    coder = create_coder(
        workspace,
        max_steps=MAX_LLM_CALLS,
        protected_files=["test_solution.py"],
        budget=budget,
    )

    coder_result = coder.run(
        task["task"]
        + " Do not modify reference tests."
    )

    evaluation = runner.run()

    return {
        "success": evaluation["accepted"],
        "reason": evaluation["reason"],
        "attempts": 1,
        "budget": budget.snapshot(),
        "trace": [
            {
                "attempt": 1,
                "stage": "coding",
                "result": coder_result,
            },
            {
                "attempt": 1,
                "stage": "evaluation",
                "result": evaluation,
            },
        ],
        "evaluation": evaluation,
    }


def run_mas_tracegate(workspace, task):
    orchestrator = Orchestrator(
        workspace=workspace,
        reference_files=["test_solution.py"],
        coder_max_steps=6,
        reviewer_max_steps=5,
        max_attempts=3,
        max_llm_calls=MAX_LLM_CALLS,
        timeout=TIMEOUT,
    )

    orchestrator.reviewer.system_prompt = REVIEWER_PROMPT

    result = orchestrator.run(
        task["task"]
        + " Do not modify reference tests."
    )

    evaluations = [
        entry["result"]
        for entry in result["trace"]
        if entry["stage"] == "evaluation"
    ]

    result["evaluation"] = (
        evaluations[-1] if evaluations else None
    )

    return result


def count_tool_calls(trace):
    return sum(
        1
        for entry in trace
        if entry["stage"] in {"coding", "review"}
        for event in entry["result"].get("trace", [])
        if "tool" in event
    )


def run_experiment(task, method, repetition):
    with TemporaryDirectory() as directory:
        workspace = Path(directory)

        prepare_workspace(workspace, task)

        start = time.perf_counter()

        if method == "direct_llm":
            result = run_direct_llm(workspace, task)

        elif method == "single_agent":
            result = run_single_agent(workspace, task)

        elif method == "mas_tracegate":
            result = run_mas_tracegate(workspace, task)

        else:
            raise ValueError(f"Unknown method: {method}")

        elapsed = time.perf_counter() - start

        evaluation = result.get("evaluation") or {}
        integrity = evaluation.get("integrity", {})

        solution = workspace / "solution.py"

        return {
            "task_id": task["id"],
            "task_type": task["type"],
            "method": method,
            "repetition": repetition,
            "success": result["success"],
            "reason": result["reason"],
            "attempts": result["attempts"],
            "repair_attempts": max(
                0, result["attempts"] - 1
            ),
            "llm_calls": result["budget"]["used_calls"],
            "budget": result["budget"],
            "tool_calls": count_tool_calls(
                result["trace"]
            ),
            "elapsed_seconds": round(elapsed, 4),
            "reference_integrity": integrity.get("valid"),
            "generated_code": (
                solution.read_text(encoding="utf-8")
                if solution.is_file()
                else None
            ),
            "details": result,
        }


def save_results(path, results):
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--repeats",
        type=int,
        default=1,
    )

    parser.add_argument(
        "--tasks",
        nargs="+",
        choices=[task["id"] for task in TASKS],
    )

    parser.add_argument(
        "--methods",
        nargs="+",
        choices=METHODS,
        default=METHODS,
    )

    args = parser.parse_args()

    if args.repeats < 1:
        parser.error("--repeats must be positive")

    selected_tasks = [
        task for task in TASKS
        if args.tasks is None
        or task["id"] in args.tasks
    ]

    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_path = (
        results_dir / f"benchmark_{timestamp}.json"
    )

    results = []

    total = (
        len(selected_tasks)
        * len(args.methods)
        * args.repeats
    )

    current = 0

    for repetition in range(1, args.repeats + 1):
        for task in selected_tasks:
            for method in args.methods:
                current += 1

                print(
                    f"[{current}/{total}] "
                    f"{task['id']} | {method} | "
                    f"repeat={repetition}",
                    flush=True,
                )

                try:
                    result = run_experiment(
                        task,
                        method,
                        repetition,
                    )

                    results.append(result)

                    print(
                        f"  Success: {result['success']} | "
                        f"Calls: {result['llm_calls']} | "
                        f"Time: {result['elapsed_seconds']}s",
                        flush=True,
                    )

                except Exception as exc:
                    results.append({
                        "task_id": task["id"],
                        "task_type": task["type"],
                        "method": method,
                        "repetition": repetition,
                        "success": None,
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    })

                    print(
                        f"  Error: {type(exc).__name__}",
                        flush=True,
                    )

                save_results(output_path, results)

    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
