# MAS-TraceGate

### Evidence-Gated Multi-Agent System for Autonomous Code Generation and Repair

A project developed for the Multi-Agent Systems (MAS) course.

## Overview

MAS-TraceGate is a multi-agent system designed to generate, execute, evaluate, and repair Python code based on natural language instructions.

The system combines a coding agent, a reviewing agent, and an independent evaluation mechanism. Generated solutions are accepted based on reference test results rather than the language model's own assessment.

## Objectives

- Autonomous Python code generation and repair
- Coordination between specialized agents
- Evidence-based solution acceptance
- Reference test integrity protection
- Controlled computational budget
- Traceable agent interactions and execution results

## System Architecture

```mermaid
flowchart TD
    A[User Task] --> B[Orchestrator]
    B --> C[Coder Agent]
    C --> D[Tool Registry]
    D --> E[File System Tools]
    D --> F[Docker Sandbox]
    C --> G[Independent Test Runner]
    G --> H[Evidence Gate]
    H --> I{Accepted?}
    I -->|Yes| J[Final Solution]
    I -->|No| K[Reviewer Agent]
    K --> L[Corrective Feedback]
    L --> B
    M[Shared LLM Budget] -.-> C
    M -.-> K
    N[Reference Integrity] -.-> G
```

### Coder Agent

Generates and repairs Python implementations using file system and execution tools.

### Reviewer Agent

Inspects the implementation and execution evidence, identifies errors, and provides corrective feedback. The reviewer has read-only access to the workspace.

### Orchestrator

Coordinates agent interactions, independent evaluation, repair attempts, and computational budget allocation.

### Evidence Gate

Accepts or rejects execution results based on the process exit code and timeout status.

### Reference Integrity

Uses SHA-256 hashes to detect changes to reference test files. Reference files are also protected against modification through the available file-writing tools.

### Docker Sandbox

Executes generated Python code in an isolated container with restricted network access, memory, CPU resources, and filesystem permissions.

### Budget Management

Tracks logical LLM calls across agents and prevents execution from exceeding the configured call budget.

### Tool Error Recovery

Handles invalid tool calls rejected by the LLM provider. Corrective feedback is returned to the model within the remaining execution budget.

## Available Tools

| Tool | Description |
|---|---|
| `read_file` | Reads workspace files |
| `write_file` | Creates or modifies permitted files |
| `grep` | Searches workspace files |
| `run_python` | Executes Python scripts inside Docker |

## Technologies

- Python
- Groq API
- GPT-OSS language models
- Docker
- Pytest
- SHA-256
- JSON
- Git and GitHub

## Project Structure

```text
MAS-TraceGate/
├── tracegate/
│   ├── agent.py
│   ├── agents.py
│   ├── budget.py
│   ├── evidence.py
│   ├── integrity.py
│   ├── llm.py
│   ├── orchestrator.py
│   ├── test_runner.py
│   └── tools/
│       ├── filesystem.py
│       ├── registry.py
│       └── sandbox.py
├── scripts/
│   ├── benchmark.py
│   ├── benchmark_tasks.py
│   ├── check_groq.py
│   ├── demo_agent.py
│   ├── demo_orchestrator.py
│   ├── demo_self_repair.py
│   └── demo_adaptive_repair.py
├── tests/
├── results/
├── .env.example
├── pyproject.toml
└── README.md
```

## Installation

### Requirements

- Python 3.12
- Docker
- Git
- Groq API key

Create and activate a virtual environment on Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project:

```powershell
python -m pip install -e .
python -m pip install pytest
```

Prepare the environment configuration:

```powershell
Copy-Item .env.example .env
```

Set the following environment variables in `.env`:

```env
GROQ_API_KEY=your_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Prepare the Docker image:

```powershell
docker pull python:3.12-slim
```

Verify Docker availability:

```powershell
docker info
```

## Usage

Run the coding agent:

```powershell
python -m scripts.demo_agent
```

Run the multi-agent orchestrator:

```powershell
python -m scripts.demo_orchestrator
```

Run the self-repair experiment:

```powershell
python -m scripts.demo_self_repair
```

Run the progressive step allocation experiment:

```powershell
python -m scripts.demo_adaptive_repair
```

## Testing

Run the automated test suite:

```powershell
python -m pytest -q
```

Latest test result:

```text
108 passed
```

The test suite covers agent behavior, tool execution, access control, reference integrity, evidence evaluation, orchestration, self-repair, budget management, and execution tracing.

## Experimental Evaluation

Three configurations were evaluated:

1. Direct LLM generation
2. Single coding agent
3. MAS-TraceGate

The benchmark includes five programming tasks:

- Prime number detection
- Merge intervals
- Balanced parentheses
- Binary search
- Shortest path

Run the benchmark:

```powershell
python -m scripts.benchmark --repeats 1
```

Run a selected task:

```powershell
python -m scripts.benchmark --tasks shortest_path --repeats 1
```

Results are saved as JSON files in the `results` directory.

### Benchmark Results

The following table reports the number of logical LLM calls and elapsed execution time for successful runs using GPT-OSS-120B.

| Task | Direct LLM Calls | Direct Time (s) | Single Agent Calls | Single Time (s) | MAS Calls | MAS Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| Prime Number | 1 | 28.33 | 4 | 9.24 | 4 | 13.06 |
| Merge Intervals | 1 | 6.42 | 4 | 8.96 | 4 | 12.29 |
| Balanced Parentheses | 1 | 5.92 | 4 | 22.88 | 4 | 32.16 |
| Binary Search | 1 | 12.60 | 5 | 38.52 | 5 | 43.17 |
| Shortest Path | 1 | 7.54 | 4 | 33.34 | 6 | 32.30 |
| Mean | 1.0 | 12.16 | 4.2 | 22.59 | 4.6 | 26.60 |

Fourteen task-method combinations passed before the final tool-error recovery modification. The remaining shortest-path experiment passed after the modification.

Two earlier shortest-path runs encountered invalid tool-call errors. These errors are retained as part of the experimental record.

The reported averages describe successful runs and do not include the time or computational cost of previous failed API requests.

### Tool Error Recovery

During the final shortest-path experiment, the language model attempted to call an unavailable tool named `open_file`.

The system recorded the validation error and provided corrective feedback. The solution subsequently passed the reference tests within the same coding attempt.

- LLM calls: 6
- Remaining budget: 19
- Reference integrity: Valid
- Execution time: 32.30 seconds

### Discussion

The experiments demonstrate the implementation of independent verification, agent coordination, controlled execution, iterative repair, and tool-error recovery.

The direct LLM configuration required fewer model calls on the selected tasks. MAS-TraceGate introduced additional computational overhead in exchange for its verification, coordination, and recovery mechanisms.

The current results do not establish a general performance advantage for the multi-agent architecture.

## Limitations

- The benchmark contains five custom programming tasks.
- Each task-method combination has one reported successful run.
- Reference tests are visible to the coding configurations.
- Passing reference tests does not guarantee correctness for all possible inputs.
- The final shortest-path result was obtained after a tool-error recovery modification.
- API rate limits and model behavior affect execution time.
- The computational budget measures logical LLM calls rather than token consumption or monetary cost.
- Docker isolation and reference hashing do not constitute a complete adversarial security guarantee.

## Project Status

Implementation and exploratory evaluation completed.

The project includes a functional multi-agent architecture, independent evidence-based evaluation, iterative repair, execution tracing, computational budget management, and tool-error recovery.