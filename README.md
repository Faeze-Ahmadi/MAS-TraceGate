# MAS-TraceGate

### Evidence-Gated Multi-Agent System for Autonomous Code Generation and Repair

Developed by Faeze Ahmadi for the Multi-Agent Systems (MAS) course.

## 1. Introduction

MAS-TraceGate is a multi-agent system developed to investigate how large language models can autonomously generate, execute, evaluate, and repair Python code.

The main idea behind this project is that generating code and verifying its correctness are two different responsibilities. A language model may produce a reasonable implementation and confidently report that the task is complete, even when the generated code contains errors or fails to satisfy the original requirements.

I wanted to develop a system in which the final decision about a generated solution depends on observable execution evidence rather than the language model's own assessment.

The system therefore combines a coding agent, a reviewing agent, an independent test runner, and an evidence-based acceptance mechanism. It also includes reference test protection, execution tracing, resource restrictions, and computational budget management.

The project was developed incrementally. I first implemented and tested the individual components using relatively small programming tasks. After evaluating the interaction between these components, I applied the coding agent to the YOLO object detection task specified in the course assignment.

The development process included several unsuccessful experiments, API limitations, invalid tool calls, and difficulties preparing the local YOLO execution environment. These experiences influenced the final implementation and are documented in this README alongside the successful results.

## 2. Course Assignment

The original assignment required the development of an autonomous coding agent capable of receiving a natural language instruction, generating the corresponding Python implementation, and executing reference tests without manual modification of the generated solution.

The specific task was to create a Python file named `detect.py` containing the following function:

```python
detect(image_path)
```

The function was required to use YOLO to detect objects in an input image and return a list of dictionaries. Each dictionary needed to contain three fields:

| Field | Type | Description |
|---|---|---|
| `label` | `str` | Name of the detected object class |
| `confidence` | `float` | Detection confidence between 0 and 1 |
| `box` | `list` | Bounding box coordinates `[x1, y1, x2, y2]` in pixels |

The assignment also required the agent to execute reference tests, preserve the original reference test file, and provide a final message describing the generated implementation and the test results.

The assignment specified an isolated execution environment containing a sample image and reference tests.

Since the assignment document did not include the actual image or reference test file, I prepared these resources before running the agent. They were treated as fixed evaluation resources during the experiment.

The generated `detect.py` implementation was produced by the coding agent rather than manually written or corrected after generation.

In addition to the required coding agent, I developed a more general multi-agent architecture to investigate independent verification, reviewer-assisted repair, execution traceability, and computational budget management.

## 3. Project Objectives

The main objectives of MAS-TraceGate are:

- Generate Python implementations from natural language instructions.
- Allow the coding agent to inspect, create, and execute files through controlled tools.
- Evaluate generated solutions using independent execution evidence.
- Coordinate specialized coding and reviewing agents.
- Repair incorrect implementations using test results and reviewer feedback.
- Protect reference tests against modification.
- Restrict execution resources and workspace access.
- Track and limit logical LLM calls.
- Record agent interactions and experimental results.
- Investigate the benefits and limitations of a multi-agent coding architecture.

The objective was not to demonstrate that a multi-agent system always performs better than a single language model. Instead, the project investigates what additional mechanisms are needed to make autonomous code generation more observable, controlled, and verifiable.

## 4. Development Environment

The main system was developed locally on Windows 11 using Python 3.12.1, Visual Studio Code, PowerShell, WSL2, and Docker Desktop.

The language models were accessed remotely through the Groq API. This allowed the coding and reviewing agents to use large language models without loading their parameters into local memory.

The project uses the following technologies:

| Technology | Purpose |
|---|---|
| Python | Main implementation language |
| Groq API | Remote language model inference |
| GPT-OSS | Language models used by the agents |
| Docker | Restricted execution of generated Python code |
| WSL2 | Linux-based infrastructure for Docker on Windows |
| Pytest | Automated testing of system components |
| SHA-256 | Reference file integrity verification |
| JSON | Storage of execution traces and experimental results |
| Ultralytics YOLO | Object detection case study |
| PyTorch | YOLO inference backend |
| Google Colab | Execution environment for the final YOLO experiment |
| Git and GitHub | Version control and project documentation |

Most of the development and evaluation were performed locally. The final YOLO experiment was performed in Google Colab because preparing its heavier dependencies in the local Docker environment introduced additional practical difficulties.

The distinction between these execution environments is important and is discussed in detail later in this document.

## 5. System Architecture

The architecture separates code generation, execution, evaluation, and corrective feedback into different components.

The coding agent is responsible for producing and repairing the implementation. The reviewing agent examines failed solutions and provides corrective feedback. The orchestrator coordinates their interaction and uses an independent test runner to determine whether the generated implementation satisfies the reference tests.

```mermaid
flowchart TD
    A[Natural Language Task] --> B[Orchestrator]

    B --> C[Coder Agent]
    C --> D[Tool Registry]

    D --> E[File System Tools]
    D --> F[Docker Sandbox]

    E --> W[Workspace]
    F --> W

    C --> B
    B --> G[Independent Test Runner]

    W --> G
    G --> H[Evidence Gate]
    N[Reference Integrity] -.-> G

    H --> I{Accepted?}

    I -->|Yes| J[Final Result]
    I -->|No| K{Budget and Attempts Available?}

    K -->|Yes| L[Reviewer Agent]
    L --> M[Corrective Feedback]
    M --> B

    K -->|No| P[Rejected Result]

    Q[Shared LLM Budget] -.-> C
    Q -.-> L
```

The diagram represents the general Docker-based multi-agent architecture. The final Colab experiment uses a separate execution configuration, which is described in Section 12.

### 5.1. Coding Agent

The coding agent receives the original natural language task and interacts with the workspace through a predefined set of tools.

Its responsibilities include reading existing files, generating new implementations, executing Python scripts, inspecting execution results, and repairing errors when necessary.

The agent operates through an iterative interaction with the language model. At each step, the model receives the conversation history and the available tool definitions. It can either request a tool call or provide a final response.

When a tool is called, the system executes the corresponding operation and returns its result to the language model. The next decision is therefore based on the previous actions and their observed outcomes.

This process continues until the agent provides a final response, reaches its maximum number of steps, or exhausts the available LLM call budget.

An important distinction is that a successful final response from the coding agent does not automatically imply that the generated implementation has passed the reference tests.

The independent evaluation mechanism is responsible for that decision.

Implementation:

[`tracegate/agent.py`](tracegate/agent.py)

[`tracegate/agents.py`](tracegate/agents.py)

### 5.2. Reviewing Agent

The reviewing agent is responsible for examining unsuccessful implementations.

It receives the original task, the available source code, and the execution evidence produced by the independent test runner.

Its purpose is to identify the likely cause of failure and provide actionable feedback to the coding agent.

The reviewing agent has access to read-only tools. It cannot directly modify the generated implementation or the reference tests.

I intentionally separated reviewing from implementation so that corrective feedback and actual code modification remain different responsibilities.

The reviewing agent is invoked when independent evaluation rejects a solution and sufficient computational budget remains.

If the coding agent produces a correct implementation on its first attempt, the reviewing agent is not required.

### 5.3. Orchestrator

The orchestrator coordinates the complete multi-agent workflow.

It manages the coding agent, reviewing agent, independent test runner, reference integrity verification, repair attempts, and shared LLM call budget.

After the coding agent finishes an attempt, the orchestrator independently executes the reference tests.

If the evaluation succeeds and the reference files remain unchanged, the implementation is accepted.

If the evaluation fails, the orchestrator can send the execution evidence to the reviewing agent. The resulting feedback is included in the next coding attempt.

This creates a feedback loop between implementation, execution, evaluation, and repair.

The process terminates when the implementation is accepted, the reference integrity check fails, the maximum number of attempts is reached, or the computational budget is exhausted.

Implementation:

[`tracegate/orchestrator.py`](tracegate/orchestrator.py)

### 5.4. Independent Reference Test Runner

The coding agent can execute tests during its own development process. However, relying exclusively on these executions would leave the final acceptance decision dependent on the agent's behavior.

For this reason, I implemented a separate reference test runner.

The runner executes the reference test scripts independently of the coding agent's final response.

It records the process exit code, standard output, standard error, and timeout status.

Reference integrity is checked before and after execution.

The reference tests used in the project are executable Python scripts containing assertions. An unsuccessful assertion results in a nonzero process exit code, allowing the evidence gate to reject the implementation.

Implementation:

[`tracegate/test_runner.py`](tracegate/test_runner.py)

### 5.5. Evidence Gate

The evidence gate is one of the central components of MAS-TraceGate.

Its responsibility is to evaluate observable execution results using explicit rules rather than another language model.

The current implementation uses the following acceptance conditions:

| Execution condition | Decision |
|---|---|
| Process completed with exit code 0 | Accepted |
| Process completed with a nonzero exit code | Rejected |
| Execution exceeded its timeout | Rejected |

At the orchestration level, reference integrity must also remain valid before a solution is accepted.

The evidence gate does not independently prove that the generated algorithm is correct for every possible input. Its decision is limited to the available execution evidence and the quality of the reference tests.

This limitation is important because a weak or incomplete reference test may accept an incorrect implementation.

Implementation:

[`tracegate/evidence.py`](tracegate/evidence.py)

### 5.6. Reference Integrity Protection

Reference tests define the acceptance criteria for generated implementations. Allowing an autonomous coding agent to modify these tests would undermine the evaluation process.

I implemented two complementary protection mechanisms.

The first mechanism operates at the tool level. Reference files are registered as protected files, and the file-writing tool rejects attempts to modify them.

The second mechanism uses SHA-256 hashes. Before execution, the system records the original hashes of the reference files. Subsequent integrity checks compare the current files against this baseline.

The integrity report contains three fields:

```python
{
    "valid": True,
    "changed": [],
    "missing": []
}
```

The `valid` field indicates whether the reference files remain unchanged. The other fields identify modified or missing files.

This design allows the system to detect unexpected changes even when they occur outside the normal file-writing interface.

The reference integrity mechanism protects the evaluation resources within the implemented workflow. It should not be interpreted as a complete defense against every possible adversarial execution strategy.

Implementation:

[`tracegate/integrity.py`](tracegate/integrity.py)

[`tracegate/tools/filesystem.py`](tracegate/tools/filesystem.py)

### 5.7. Docker Sandbox

Executing code generated by a language model directly on the host operating system introduces unnecessary risks.

For the general coding experiments, I implemented a Docker-based execution environment with restricted resources and permissions.

The default sandbox configuration includes:

| Restriction | Configuration |
|---|---|
| Base image | `python:3.12-slim` |
| Network access | Disabled |
| Memory limit | 256 MB |
| Memory and swap limit | 256 MB |
| CPU allocation | 1 CPU |
| Process limit | 64 |
| Container filesystem | Read-only |
| Workspace mount | Read-only |
| Execution user | Non-root |
| Default timeout | 30 seconds |
| Temporary storage | Restricted temporary filesystem |

Linux capabilities are dropped, and privilege escalation is restricted.

The generated implementation is written through the controlled file system tools before execution. During execution, the workspace is mounted as read-only inside the container.

Containers are removed after execution, including timeout cases.

This configuration was suitable for the lightweight Python programming tasks used during the initial development and benchmark experiments.

However, the default configuration was not designed for memory-intensive machine learning libraries such as PyTorch and Ultralytics. The YOLO experiment therefore required a different environment.

Implementation:

[`tracegate/tools/sandbox.py`](tracegate/tools/sandbox.py)

### 5.8. Computational Budget Management

Autonomous agents may repeatedly request model responses, inspect files, execute unchanged code, or attempt unsuccessful repairs.

Without explicit limits, these interactions can increase execution time and API usage.

The budget manager tracks the number of logical LLM calls made by each agent and the total number of calls available to the system.

A typical budget report has the following structure:

```python
{
    "max_calls": 20,
    "used_calls": 8,
    "remaining": 12,
    "exhausted": False,
    "usage": {
        "coder": 8
    }
}
```

In the general multi-agent architecture, the coding and reviewing agents share the same budget.

The budget measures logical calls made by the application. It does not measure token consumption, monetary cost, GPU usage, or internal retries performed by the API client.

Implementation:

[`tracegate/budget.py`](tracegate/budget.py)

### 5.9. Execution Tracing

I wanted the system to preserve more than the final generated implementation.

Understanding how an agent reaches a solution is particularly useful when investigating failures, repeated actions, unnecessary tool calls, and repair behavior.

The tracing mechanism records information such as the agent step, requested tool, tool arguments, execution result, execution duration, and tool-call identifier.

At the orchestration level, traces also record coding attempts, independent evaluations, reviewer feedback, and computational budget usage.

Experimental traces are stored as JSON files in the `results` directory.

These files provide a more detailed record of system behavior than the final success or failure status alone.

### 5.10. Tool Error Recovery

Language models do not always follow the provided tool definitions correctly.

During the shortest-path benchmark, the model attempted to call a tool named `open_file`, although this tool was not registered in the system.

The Groq API rejected the request with a tool validation error.

Initially, this error interrupted the entire experiment.

I modified the agent to recognize this specific class of API error, record it in the execution trace, and provide corrective feedback containing the names of the available tools.

The agent then continues the original task if sufficient budget remains.

Other API errors are not automatically treated as recoverable tool validation errors.

This mechanism was introduced in response to an observed failure rather than as an assumption made before experimentation.

## 6. Available Tools

The agents interact with the workspace through explicitly registered tools.

| Tool | Description | Coder | Reviewer |
|---|---|---|---|
| `read_file` | Reads a permitted workspace file | Yes | Yes |
| `write_file` | Creates or modifies a permitted file | Yes | No |
| `grep` | Searches workspace files | Yes | Yes |
| `run_python` | Executes a Python script | Yes | No |

The file system tools resolve requested paths relative to the workspace and reject paths outside its permitted boundaries.

Protected reference files cannot be modified through the file-writing tool.

The Python execution tool uses Docker in the general local implementation. A different execution adapter was used for the Colab case study.

Implementation:

[`tracegate/tools/registry.py`](tracegate/tools/registry.py)

[`tracegate/tools/filesystem.py`](tracegate/tools/filesystem.py)

## 7. Development Process

I developed the system incrementally instead of implementing the entire multi-agent architecture at once.

This approach made it easier to identify whether an unexpected result originated from the language model, tool execution, reference tests, Docker configuration, or coordination logic.

### 7.1. Initial Coding Agent

The first stage focused on establishing communication with the Groq API and implementing a basic coding agent.

The agent needed to receive a task, request tools, execute the corresponding operations, and receive their results.

At this stage, the main objective was to verify that the complete interaction between the language model and the local execution tools worked correctly.

### 7.2. Controlled Execution

After implementing the initial agent, I added file system restrictions and Docker-based execution.

Preparing Docker on Windows required additional configuration and troubleshooting. I verified the Docker environment before continuing with experiments involving generated code.

This stage established a separation between the host environment and the execution of generated Python scripts.

### 7.3. Independent Evaluation

The next stage introduced reference test protection, SHA-256 integrity verification, and the evidence gate.

This changed the acceptance mechanism from relying on the agent's final response to relying on independently observed test execution.

### 7.4. Multi-Agent Coordination

After the coding and evaluation components were working, I added the reviewing agent and orchestrator.

The system could then use unsuccessful execution results to initiate a review and provide corrective feedback for another coding attempt.

This stage introduced explicit coordination between specialized agents rather than using multiple language model calls without distinct responsibilities.

### 7.5. Budget and Trace Management

I subsequently added computational budget management and detailed execution tracing.

These mechanisms were useful for identifying inefficient agent behavior and understanding why certain experiments required more steps than others.

### 7.6. Prompt Refinement

Early experiments showed that an agent could repeatedly execute unchanged code even after successful test execution.

In one prime-number experiment, the generated implementation passed the independent reference tests, but the coding agent continued interacting with its tools until it reached its maximum number of steps.

I refined the coding prompt to discourage unnecessary repeated execution and instruct the agent to provide a final response after obtaining successful test evidence.

The objective was to improve termination behavior without weakening independent verification.

### 7.7. Experimental Evaluation

After the main architecture was implemented, I evaluated it on several small programming tasks.

These tasks were selected to investigate code generation, repair, test execution, reviewer feedback, and resource usage before introducing the more complex YOLO dependency environment.

### 7.8. YOLO Case Study

The final development stage focused on the specific object detection task required by the course assignment.

Unlike the earlier programming tasks, this experiment required external machine learning libraries, pretrained model weights, image processing, and actual object detection inference.

It therefore introduced additional environmental challenges that were not present in the lightweight Python experiments.

## 8. Project Structure

```text
MAS-TraceGate/
├── tracegate/
│   ├── __init__.py
│   ├── agent.py
│   ├── agents.py
│   ├── budget.py
│   ├── evidence.py
│   ├── integrity.py
│   ├── llm.py
│   ├── orchestrator.py
│   ├── test_runner.py
│   └── tools/
│       ├── __init__.py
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
├── examples/
│   └── yolo_detection/
│       ├── Dockerfile
│       ├── detect.py
│       ├── task.txt
│       ├── test_detect.py
│       └── images/
│           └── street.jpg
├── notebooks/
│   └── MAS-TraceGate-YOLO.ipynb
├── docs/
│   └── figures/
│       └── yolo_detection_result.jpg
├── tests/
├── fixtures/
├── results/
├── .github/
├── .gitattributes
├── .gitignore
├── .env.example
├── pyproject.toml
└── README.md
```

The `tracegate` directory contains the main implementation.

The `scripts` directory contains demonstrations and experimental evaluation scripts.

The `tests` directory contains automated tests for the system components.

The `examples/yolo_detection` directory contains the resources and generated implementation associated with the course assignment.

The `notebooks` directory contains the recorded Colab experiment.

The `docs/figures` directory contains visual results used in this documentation.

The `results` directory contains selected experimental records and execution traces.

## 9. Installation and Usage

### 9.1. Requirements

The general Docker-based implementation requires:

- Python 3.12
- Docker
- Git
- A valid Groq API key

On Windows, Docker Desktop with WSL2 provides the Linux container environment.

### 9.2. Clone the Repository

```powershell
git clone https://github.com/Faeze-Ahmadi/MAS-TraceGate.git
cd MAS-TraceGate
```

### 9.3. Create a Virtual Environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project and testing dependencies:

```powershell
python -m pip install -e .
python -m pip install pytest
```

### 9.4. Configure the Language Model

Create the local environment configuration:

```powershell
Copy-Item .env.example .env
```

Set the required environment variables:

```env
GROQ_API_KEY=your_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

The actual API key should remain private.

The `.env` file is excluded from version control. The repository includes `.env.example` to document the required configuration without exposing credentials.

The API connection can be checked using:

```powershell
python -m scripts.check_groq
```

### 9.5. Prepare Docker

Ensure that Docker Desktop is running.

Download the base image:

```powershell
docker pull python:3.12-slim
```

Verify Docker availability:

```powershell
docker info
```

The standard sandbox uses a locally available Docker image and disables network access during generated code execution.

### 9.6. Run the Coding Agent

```powershell
python -m scripts.demo_agent
```

### 9.7. Run the Multi-Agent Orchestrator

```powershell
python -m scripts.demo_orchestrator
```

### 9.8. Run the Self-Repair Experiment

```powershell
python -m scripts.demo_self_repair
```

### 9.9. Run the Progressive Step Allocation Experiment

```powershell
python -m scripts.demo_adaptive_repair
```

These demonstrations use smaller programming tasks to illustrate the behavior of the system independently of the YOLO dependencies.

## 10. Automated Testing

The system was tested throughout development using Pytest.

The automated tests cover the coding agent, reviewing agent, tool registry, workspace access control, execution evidence, reference integrity, computational budget, orchestration, repair behavior, and execution tracing.

Run the test suite using:

```powershell
python -m pytest -q
```

The last recorded core test suite result was:

```text
108 passed
```

The recorded execution time for this run was approximately 98.53 seconds.

The number of passing tests increased as new components and protection mechanisms were introduced.

These tests evaluate the behavior of the MAS-TraceGate implementation itself. They are separate from the reference tests used to evaluate code generated by the agents.

The YOLO reference test is also a separate experiment and is not included in the reported count of 108 passing core tests.

## 11. Experimental Evaluation

The experimental evaluation was designed to investigate the behavior of the system rather than establish a general performance ranking between autonomous coding architectures.

I evaluated three configurations:

| Configuration | Description |
|---|---|
| Direct LLM | Generates an implementation using a single logical LLM call |
| Single Agent | Uses the coding agent with iterative tool interaction |
| MAS-TraceGate | Uses the coding agent, independent evaluation, reviewer feedback, and orchestration |

All three configurations were evaluated using reference tests.

The benchmark contains five custom programming tasks:

| Task | Category |
|---|---|
| Prime number detection | Code generation |
| Merge intervals | Code repair |
| Balanced parentheses | Code generation |
| Binary search | Code repair |
| Shortest path | Code generation |

The repair tasks included an existing implementation containing errors. The generation tasks required the system to produce a new implementation.

The tasks were deliberately kept relatively small so that the behavior of the agents and evaluation mechanisms could be examined without introducing unrelated dependency problems.

### 11.1. Running the Benchmark

Run all benchmark tasks:

```powershell
python -m scripts.benchmark --repeats 1
```

Run a selected task:

```powershell
python -m scripts.benchmark --tasks shortest_path --repeats 1
```

The benchmark stores results as JSON files in the `results` directory.

Recorded information includes success status, execution time, logical LLM calls, repair attempts, tool interactions, reference integrity, generated code, and detailed execution traces.

### 11.2. Initial Prime Number Experiment

The prime-number task was used during the development of the agent's execution and termination behavior.

An early experiment showed that the generated implementation could pass the independent reference tests while the coding agent continued requesting unnecessary tool executions.

The agent eventually reached its maximum number of steps instead of providing a successful final response.

After refining the coding prompt, the agent completed the task and provided a final response within the available step limit.

| Metric | Before prompt refinement | After prompt refinement |
|---|---:|---:|
| Independent reference tests | Passed | Passed |
| Successful agent completion | No | Yes |
| Logical LLM calls | 10 | 8 |
| Execution time (s) | 25.66 | 31.25 |

The refined prompt reduced the number of logical LLM calls in these recorded runs, but it did not reduce elapsed execution time.

This experiment illustrates that successful code generation and successful agent termination are separate aspects of autonomous coding behavior.

It also demonstrates why the orchestrator evaluates execution evidence independently of the coding agent's reported success status.

Experimental records:

- [Prime experiment before refinement](results/prime_before_optimization.json)
- [Prime experiment after refinement](results/prime_after_optimization.json)

### 11.3. Multi-Agent Self-Repair Experiment

The merge-intervals task was used to investigate repair behavior.

The initial implementation contained several logical errors, including incorrect handling of empty inputs, overlapping intervals, nested intervals, and input modification.

I evaluated different step allocation configurations to examine whether the available interaction budget affected the ability of the system to repair the implementation.

| Configuration | Result | LLM calls | Time (s) |
|---|---|---:|---:|
| Fixed 4 coder steps | Passed | 4 | 6.00 |
| Fixed 2 coder steps | Failed | 16 | 80.02 |
| Progressive step allocation with refined reviewer prompt | Passed | 9 | 18.11 |

The fixed four-step configuration repaired the implementation during its first coding attempt. Consequently, the reviewing agent was not required.

The fixed two-step configuration repeatedly failed to complete the repair within its restricted coding attempts, despite using more total LLM calls.

I then investigated progressive step allocation, in which the coding agent received a larger step allowance on subsequent attempts.

In the successful experiment with a refined reviewer prompt, the first coding attempt failed, the reviewing agent examined the available evidence, and the next coding attempt produced an implementation that passed the independent reference tests.

The successful run used six coding-agent calls and three reviewing-agent calls.

The progressive allocation strategy was implemented in the demonstration script. It should not be interpreted as a learned or feedback-optimized resource allocation algorithm.

The results also do not establish that reviewer-assisted repair is more efficient than single-agent repair. In this example, the fixed four-step configuration was faster and required fewer calls.

The main purpose of this experiment was to demonstrate that the system can coordinate a reviewing agent and a coding agent when the initial implementation is unsuccessful.

Experimental records:

- [Fixed two-step experiment](results/merge_intervals_2steps.json)
- [Fixed four-step experiment](results/merge_intervals_4steps.json)
- [Progressive step allocation experiment](results/merge_intervals_adaptive_v2.json)

### 11.4. Benchmark Results

The following table reports the successful runs from the final benchmark experiments.

The intended model configuration for these experiments was GPT-OSS-120B. Earlier development experiments also used GPT-OSS-20B.

The benchmark JSON format does not independently record the model identifier for every run. Therefore, the model configuration should be understood as the configured experimental setting rather than independently verified metadata for each result.

| Task | Direct LLM Calls | Direct Time (s) | Single Agent Calls | Single Time (s) | MAS Calls | MAS Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| Prime Number | 1 | 28.33 | 4 | 9.24 | 4 | 13.06 |
| Merge Intervals | 1 | 6.42 | 4 | 8.96 | 4 | 12.29 |
| Balanced Parentheses | 1 | 5.92 | 4 | 22.88 | 4 | 32.16 |
| Binary Search | 1 | 12.60 | 5 | 38.52 | 5 | 43.17 |
| Shortest Path | 1 | 7.54 | 4 | 33.34 | 6 | 32.30 |
| Mean | 1.0 | 12.16 | 4.2 | 22.59 | 4.6 | 26.60 |

Fourteen of the fifteen task-method combinations completed successfully before the final tool-error recovery modification.

The remaining combination, MAS-TraceGate on the shortest-path task, passed after the modification.

The table therefore combines successful results obtained before and after a system change. It is not a controlled comparison of fifteen runs using an identical implementation version.

The averages include only the reported successful runs. They exclude the time and computational cost of earlier unsuccessful API requests and repeated experiments.

Experimental records:

- [Prime number benchmark](results/benchmark_20261225_170340_801521.json)
- [Main benchmark results](results/benchmark_20261225_170543_077287.json)
- [Repeated shortest-path tool error](results/benchmark_20261225_171049_263573.json)
- [Shortest-path result after recovery modification](results/benchmark_20261225_172822_310667.json)

### 11.5. Shortest-Path Tool Error Recovery

The shortest-path experiment revealed a limitation in the initial handling of invalid tool calls.

The language model requested the following unavailable tool:

```text
open_file
```

The registered tool for reading a file was:

```text
read_file
```

The Groq API rejected the invalid request before the corresponding operation could be executed.

After observing the same failure in repeated experiments, I introduced the tool-error recovery mechanism described in Section 5.10.

The subsequent experiment recorded the validation error and continued the original task using the remaining computational budget.

The final implementation passed the independent reference tests.

| Metric | Result |
|---|---|
| Independent evaluation | Passed |
| Coding attempts | 1 |
| Logical LLM calls | 6 |
| Initial LLM call budget | 25 |
| Remaining budget | 19 |
| Reference integrity | Valid |
| Execution time | 32.30 seconds |

This result demonstrates recovery from the observed tool validation error.

It does not establish that the system can recover from every type of API failure or invalid model response.

### 11.6. API Limitations During Evaluation

Several early experiments were interrupted by Groq API limits.

These included restrictions related to token usage and the number of available requests.

The repeated interaction between an agent and its tools increases the conversation history sent to the language model. This can make iterative coding experiments more sensitive to API limits than single-call generation.

During development, I reduced the maximum completion token setting from 2048 to 1024 and adjusted the experimental configuration.

These changes allowed further experimentation, although a smaller completion limit also introduces the possibility of truncated model responses.

The project subsequently used GPT-OSS-120B for the intended final benchmark configuration and the recorded YOLO experiment.

API limits, remote inference latency, and model response variability should be considered when interpreting the reported execution times.

### 11.7. Discussion

The benchmark results show that direct LLM generation was sufficient for the selected small programming tasks.

It required fewer logical LLM calls than either agent-based configuration.

MAS-TraceGate introduced additional execution time and computational overhead because it supports iterative tool interaction, independent evaluation, coordination, and corrective feedback.

For tasks that are solved correctly on the first attempt, this additional architecture may provide limited practical benefit relative to its overhead.

Its main contribution in the current project is the separation of responsibilities and the availability of explicit verification and recovery mechanisms.

The self-repair and tool-error experiments illustrate situations in which these mechanisms become relevant.

However, the benchmark is too small to establish a general performance advantage for the multi-agent architecture.

## 12. YOLO Object Detection Case Study

The YOLO experiment represents the specific application required by the course assignment.

After developing and evaluating the general coding architecture, I used the coding agent to generate an object detection implementation from a natural language task.

This experiment differs from the earlier programming tasks because the generated implementation depends on an external pretrained machine learning model and an image processing environment.

### 12.1. Preparing the Task

The natural language instruction is stored in:

[`examples/yolo_detection/task.txt`](examples/yolo_detection/task.txt)

The task instructs the coding agent to create `detect.py`, implement `detect(image_path)` using YOLO, return the required output structure, and execute the reference tests before reporting completion.

The agent was not given a manually written solution to this task.

The objective was to observe whether the existing coding mechanism could produce an implementation that interacts correctly with an external machine learning library.

### 12.2. Preparing the Evaluation Resources

The course assignment described a sample street image and reference tests but did not provide the corresponding files.

I therefore prepared a sample street image and a reference test script before executing the coding agent.

These resources were used to evaluate the generated implementation.

The reference test was treated as a protected file, and its integrity was verified using the SHA-256 mechanism.

The sample image and reference test are available in the repository:

- [Sample street image](examples/yolo_detection/images/street.jpg)
- [Reference test script](examples/yolo_detection/test_detect.py)

The reference test is a project-prepared evaluation fixture. It is not an official hidden test supplied by the instructor.

### 12.3. Sample Input Image

The following image was used during the object detection experiment.

![Street image used as the YOLO input](examples/yolo_detection/images/street.jpg)

The image contains several recognizable objects, including people and a bus.

The experiment evaluates the ability of the generated implementation to use a pretrained detector and return the results in the required Python data structure.

It is not an evaluation of YOLO training performance or object detection accuracy across a dataset.
The sample image was used solely for the educational and functional evaluation of the generated implementation. Its original source and licensing information were not recorded during the experiment. No claim of ownership is made over the image.

### 12.4. Local Environment Difficulties

My initial intention was to execute the YOLO task using the same Docker-based environment as the earlier programming experiments.

However, the dependencies required by YOLO are considerably heavier than those required by the standard Python tasks.

The YOLO environment required PyTorch, Torchvision, Ultralytics, OpenCV, and pretrained model weights.

The original sandbox was configured with a small memory limit and a lightweight Python image. It was suitable for ordinary programming tasks but was not sufficient as an unchanged environment for this machine learning application.

I prepared a separate Dockerfile for the YOLO experiment and attempted to configure the required dependencies.

Preparing this environment on my local Windows and WSL2 setup introduced additional dependency installation, download, and resource-related difficulties.

The time required to prepare the environment became a practical obstacle to completing the experiment locally.

Rather than claim that the Docker-based YOLO execution had succeeded without obtaining the corresponding evidence, I transferred the final experiment to Google Colab.

The general MAS-TraceGate implementation and its Docker-based experiments remained in the original local environment.

### 12.5. YOLO Docker Environment

The attempted local environment configuration is retained in:

[`examples/yolo_detection/Dockerfile`](examples/yolo_detection/Dockerfile)

The Dockerfile specifies a Python 3.12 base image and CPU-oriented dependencies.

Its configuration includes:

| Dependency | Configured version |
|---|---|
| PyTorch | 2.5.1 |
| Torchvision | 0.20.1 |
| Ultralytics | 8.3.40 |
| NumPy | 1.26.4 |
| OpenCV | 4.10.0.84 |

It also includes a step intended to download the pretrained YOLOv8n weights during image preparation.

These versions describe the attempted Docker environment. They should not automatically be interpreted as the exact package versions used in the successful Colab run.

The Dockerfile is retained to document the local environment preparation and provide a starting point for future Docker-based reproduction.

A complete successful execution of the YOLO assignment using this Docker configuration was not established during the recorded experiment.

Additional integration work may be required to make the pretrained weights available to the generated implementation when the container network is disabled.

### 12.6. Transfer to Google Colab

Google Colab was used to provide a separate Linux-based environment in which the YOLO dependencies could be prepared and the experiment could be completed.

The project repository was made available in the Colab environment, and the existing coding agent, tool definitions, reference integrity mechanism, and computational budget manager were reused.

The coding agent continued to use the Groq API for language model inference.

The YOLO model itself was executed on CPU. The experiment did not require training or fine-tuning a detection model.

The execution mechanism was adapted to the Colab environment instead of using the original Docker sandbox.

This distinction is important. A Colab runtime provides separation from my personal computer, but the adapted execution mechanism does not provide the same network, filesystem, process, and resource restrictions as the original Docker sandbox.

Therefore, the successful Colab experiment demonstrates autonomous implementation generation, reference test execution, integrity verification, and independent evaluation. It does not demonstrate equivalent Docker-level isolation for the YOLO task.

The complete recorded notebook is available here:

[MAS-TraceGate-YOLO.ipynb](notebooks/MAS-TraceGate-YOLO.ipynb)

[Open the notebook in Google Colab](https://colab.research.google.com/github/Faeze-Ahmadi/MAS-TraceGate/blob/main/notebooks/MAS-TraceGate-YOLO.ipynb)

### 12.7. Agent Configuration

The coding agent was initialized using the following configuration:

| Parameter | Value |
|---|---|
| Language model | `openai/gpt-oss-120b` |
| Language model provider | Groq |
| Maximum coding steps | 15 |
| Initial LLM call budget | 20 |
| Detection model | YOLOv8n |
| Detection device | CPU |
| Execution environment | Google Colab |

The API key was entered through a password-style input using Python's `getpass` function rather than being written directly into the notebook source.

The environment variable containing the key was removed after initializing the language model client.

The experiment reused the coding agent from the main project rather than implementing a separate language model interaction loop specifically for YOLO.

### 12.8. Autonomous Code Generation

The coding agent received the natural language task and generated the required implementation through its available tools.

The generated file is preserved in:

[`examples/yolo_detection/detect.py`](examples/yolo_detection/detect.py)

The implementation uses the Ultralytics YOLO interface and the pretrained `yolov8n.pt` model.

It initializes the model when first needed and caches the resulting model object for subsequent calls within the same Python process.

For each input image, the function performs CPU inference and extracts the predicted object classes, confidence scores, and bounding box coordinates.

The extracted values are converted into ordinary Python data types and returned as a list of dictionaries.

The following diagram illustrates the generated function's main processing stages.

```mermaid
flowchart TD
    A[Input image path] --> B[Load or reuse YOLOv8n]
    B --> C[CPU inference]
    C --> D[YOLO detection results]
    D --> E[Extract class identifiers]
    D --> F[Extract confidence scores]
    D --> G[Extract pixel coordinates]
    E --> H[Convert class identifiers to labels]
    H --> I[Construct detection dictionaries]
    F --> I
    G --> I
    I --> J[Return list of detections]
```

The expected output format is illustrated below.

```python
[
    {
        "label": "person",
        "confidence": 0.90,
        "box": [100.0, 50.0, 220.0, 400.0]
    }
]
```

The numerical values in this example are illustrative. They are not reported measurements from the experimental image.

The actual generated implementation was retained without manual correction after the agent completed the task.

### 12.9. Coding Agent Results

The agent completed the task successfully.

The recorded execution results were:

| Metric | Result |
|---|---|
| Agent success | True |
| Generated file | `detect.py` |
| Generated file exists | True |
| Agent steps | 8 |
| Logical LLM calls | 8 |
| Initial LLM call budget | 20 |
| Remaining budget | 12 |
| Budget exhausted | False |
| Agent execution time | 30.12 seconds |
| Reference integrity | Valid |

The reported 30.12 seconds corresponds to the recorded coding-agent execution. It does not include the complete Colab setup, dependency installation, environment preparation, or subsequent independent evaluation.

The reviewing agent was not invoked during this case study because the coding agent produced an implementation that passed the reference tests.

Consequently, the YOLO experiment demonstrates the coding and evaluation components of MAS-TraceGate. Reviewer-assisted repair is demonstrated separately through the earlier merge-intervals experiments.

### 12.10. Agent Final Response

The coding agent returned the following final message:

> Implemented `detect.py` with a `detect(image_path)` function that loads the YOLOv8n model, runs CPU inference on the given image, and returns detections as a list of dictionaries containing `label`, `confidence`, and `box` coordinates. All reference tests now pass.

This response was generated by the coding agent.

It was subsequently checked against an independent execution of the reference test script.

### 12.11. Independent Reference Test Results

After the coding agent completed its work, the reference test was executed independently.

The recorded execution output was:

```text
Exit code: 0

image 1/1 /content/MAS-TraceGate/examples/yolo_detection/images/street.jpg:
640x480 4 persons, 1 bus, 1 stop sign, 156.1ms

Speed: 5.2ms preprocess, 156.1ms inference,
1.8ms postprocess per image at shape (1, 3, 640, 480)

All YOLO reference tests passed.

Detected objects: 6
Detected labels: ['bus', 'person', 'stop sign']

STDERR:

Timed out: False
```

The independent execution completed with exit code 0, did not exceed its timeout, and reported successful reference test execution.

The model detected six objects in the sample image.

| Object class | Number of detections |
|---|---:|
| Person | 4 |
| Bus | 1 |
| Stop sign | 1 |
| Total | 6 |

The reported inference time was 156.1 milliseconds.

This is the inference measurement reported by Ultralytics for the recorded execution. It should not be confused with the total coding-agent execution time or the total experiment preparation time.

### 12.12. Visual Detection Results

The following figure was exported from the YOLO visualization produced in Google Colab.

![YOLOv8n object detection result](docs/figures/yolo_detection_result.jpg)

*Figure 1. YOLOv8n object detection visualization for the sample street image, exported from the Colab experiment.*

The figure illustrates the predicted object locations and class labels.

The visualization was generated separately using the Ultralytics result plotting interface. It was not manually drawn or generated as an illustrative replacement for the actual experiment.

The figure provides a qualitative view of the object detection results. The reference test execution provides the corresponding programmatic evaluation of the generated function.

No claim about detection accuracy, precision, recall, or mean average precision is made based on this single image.

### 12.13. Reference Test Integrity

The reference test remained unchanged during the recorded experiment.

The integrity mechanism returned:

```python
{
    "valid": True,
    "changed": [],
    "missing": []
}
```

The SHA-256 hash recorded for the reference test file after transferring the experimental files back to the local repository was:

```text
5B78E663E5717771D31D06B3FA2D0F736701BA3B0CF4BEF189F983BFEA06211C
```

During the transfer from Colab to Windows, Git reported possible line-ending conversion from LF to CRLF.

Although line-ending conversion does not necessarily change the behavior of a Python script, it changes its byte representation and can affect SHA-256 verification.

I therefore added a Git attribute for the YOLO reference test to prevent automatic text normalization.

This was done to preserve the reference file's byte representation during version control operations.

### 12.14. Experimental Records

The complete execution report is available in:

[`results/yolo_detection_trace.json`](results/yolo_detection_trace.json)

The following resources are retained to support examination and reproduction of the experiment.

| Resource | Purpose |
|---|---|
| [task.txt](examples/yolo_detection/task.txt) | Original natural language instruction |
| [detect.py](examples/yolo_detection/detect.py) | Agent-generated implementation |
| [test_detect.py](examples/yolo_detection/test_detect.py) | Reference test script |
| [street.jpg](examples/yolo_detection/images/street.jpg) | Sample input image |
| [YOLO notebook](notebooks/MAS-TraceGate-YOLO.ipynb) | Recorded experimental workflow |
| [Execution trace](results/yolo_detection_trace.json) | Agent and evaluation results |
| [Detection visualization](docs/figures/yolo_detection_result.jpg) | Visual output |
| [Dockerfile](examples/yolo_detection/Dockerfile) | Attempted local YOLO environment |

### 12.15. Reproducing the YOLO Experiment

The Colab notebook is the primary record of the successful YOLO experiment.

To reproduce the autonomous generation process:

1. Open the notebook in Google Colab.
2. Connect to a new runtime.
3. Prepare the project repository and required dependencies using the notebook cells.
4. Prepare the sample image, reference test, and pretrained model weights.
5. Ensure that the coding workspace does not already contain the previously generated `detect.py`.
6. Initialize the coding agent using a valid Groq API key.
7. Execute the natural language task.
8. Inspect the generated implementation and agent trace.
9. Execute the independent reference test.
10. Verify the reference integrity report.

Starting without the previously generated implementation is important when reproducing autonomous code generation rather than simply testing an existing solution.

The notebook contains the recorded development and experimental workflow, including intermediate steps. It should be reviewed before rerunning all cells in a new runtime.

Since the experiment depends on a remotely hosted language model and external pretrained weights, repeated executions may produce different source code, tool interactions, execution times, or detection results.

The existing `detect.py` file and JSON trace preserve the implementation and results obtained during the reported experiment.

### 12.16. Assignment Requirements and Recorded Outcomes

| Assignment requirement | Recorded outcome |
|---|---|
| Receive a natural language coding task | Completed |
| Autonomously generate `detect.py` | Completed |
| Implement `detect(image_path)` | Completed |
| Use YOLO for object detection | Completed |
| Return the required dictionary structure | Passed reference evaluation |
| Execute reference tests | Completed |
| Preserve the reference test file | Integrity verified |
| Avoid manual correction of generated code | Completed |
| Provide a final agent summary | Completed |
| Execute within an isolated sandbox | Partially addressed through the Colab environment; Docker-equivalent isolation was not established for the final YOLO run |

The functional requirements of the YOLO task were demonstrated successfully using the prepared evaluation resources.

The execution environment remains the main qualification when comparing the recorded experiment with the original assignment specification.

## 13. Practical Challenges and Design Decisions

Several parts of the final system were influenced directly by problems encountered during development.

### 13.1. Local Resource and Environment Constraints

The project was developed on a personal computer rather than a dedicated machine learning server.

Using a remotely hosted language model avoided the need to run a large language model locally.

Docker provided a controlled execution environment for the general coding tasks.

However, preparing the additional machine learning dependencies required for YOLO introduced a different set of resource and environment requirements.

The transition to Colab allowed the functional experiment to be completed without removing or replacing the existing Docker-based architecture used for the earlier tasks.

### 13.2. Unnecessary Agent Interactions

Early agent runs demonstrated that successful execution does not necessarily cause a language model to terminate its tool interaction.

The agent could repeat an execution even when the implementation had not changed.

I addressed this behavior through prompt refinement and explicit step and call limits.

Independent evaluation was retained because prompt instructions alone do not guarantee correct agent behavior.

### 13.3. API Rate Limits

Repeated model calls introduced token and request limitations during development.

Some experiments were interrupted before a complete result could be obtained.

These limitations influenced the maximum completion token configuration, model selection, and computational budget settings.

The reported successful results should therefore be interpreted in the context of a remote API with variable availability and latency.

### 13.4. Invalid Tool Calls

The shortest-path experiment demonstrated that a language model may request an unavailable tool even when explicit tool definitions are provided.

The recovery mechanism was added after observing this failure.

This experience reinforced the importance of validating model-generated actions and recording unsuccessful interactions rather than assuming that the model will always follow the expected tool interface.

### 13.5. Reviewer Behavior

During early repair experiments, some reviewer responses were empty or insufficiently actionable.

I refined the reviewer prompt to request concise, specific, and nonempty feedback.

A subsequent experiment successfully demonstrated reviewer-assisted repair.

Nevertheless, the quality of reviewer feedback remains dependent on the language model. The presence of a second agent does not automatically guarantee better reasoning or more efficient repair.

### 13.6. Colab Session and Saving Problems

During the final YOLO experiment, Google Colab reported an automatic saving conflict.

Creating another notebook copy also introduced a session management issue because the original runtime was still active.

The experiment was continued in the existing runtime to avoid unnecessarily losing its prepared environment and intermediate results.

After completing the experiment, I downloaded the generated implementation, reference test, sample image, execution report, notebook, and visual detection result.

These files were transferred to the local project repository and committed to GitHub.

This ensured that the experimental evidence was retained independently of the temporary Colab runtime and its automatic saving behavior.

### 13.7. Preserving Experimental Evidence

I retained selected unsuccessful and successful experimental records because they explain why certain system modifications were introduced.

For example, the shortest-path tool validation failure provides the context for the recovery mechanism, while the self-repair experiments demonstrate how different step allocations affected the observed behavior.

Not every temporary or intermediate local result file was included in the repository.

The selected records are intended to document the main experimental findings and important development decisions rather than provide a complete archive of every API request.

## 14. Security Considerations

The project includes several mechanisms intended to reduce the risks associated with autonomous code execution.

These include workspace path restrictions, protected reference files, read-only reviewer tools, Docker resource restrictions, network isolation, execution timeouts, and SHA-256 integrity verification.

API credentials are excluded from the repository configuration. The Colab experiment uses password-style input instead of embedding the key directly in the notebook.

However, the current system should be considered an educational research prototype rather than a production-grade security platform.

Reference file hashing verifies the integrity of the reference files but does not prove that generated code cannot manipulate its own execution behavior.

For example, an adversarial implementation could attempt to terminate a test process prematurely or exploit weaknesses in the evaluation environment.

Similarly, the Colab execution adapter does not provide the same restrictions as the Docker sandbox.

Generated code should therefore not be treated as inherently trustworthy merely because it passes the available reference tests.

## 15. Limitations

The current implementation has several limitations.

### 15.1. Limited Benchmark Size

The experimental benchmark contains five custom programming tasks.

These tasks are useful for examining individual system behaviors, but they are insufficient for establishing general performance across autonomous software development problems.

### 15.2. Limited Experimental Repetitions

The reported benchmark contains one selected successful result for each task-method combination.

Multiple repetitions with identical configurations would be required to estimate variance and improve the reliability of the comparison.

### 15.3. Visible Reference Tests

The reference tests are available to the coding configurations.

Passing these tests demonstrates compliance with the provided evaluation cases, but it does not establish generalization to unseen inputs or hidden tests.

### 15.4. Mixed Implementation Versions

The final shortest-path result was obtained after introducing the tool-error recovery mechanism.

The benchmark table therefore includes results obtained using different implementation versions.

### 15.5. Model and API Variability

Language model responses and remote API latency are not fully deterministic.

Rate limits, token limits, and service availability can affect the outcome and duration of an experiment.

The benchmark records also do not independently preserve the model identifier for every run.

### 15.6. Computational Budget Definition

The budget manager measures logical LLM calls.

It does not account for the number of input or output tokens, internal API retries, monetary cost, or total computational resources.

### 15.7. Limited Security Guarantees

Docker isolation, controlled tools, and reference integrity verification reduce certain risks but do not provide complete adversarial security.

The acceptance mechanism depends on the reliability of the execution environment and the reference tests.

### 15.8. YOLO Evaluation Environment

The final YOLO experiment was performed in Google Colab rather than the original Docker sandbox.

Although the functional implementation and reference evaluation succeeded, equivalent Docker-level isolation was not established for this experiment.

### 15.9. Limited Object Detection Evaluation

The YOLO case study uses a single sample image and a pretrained detection model.

It does not evaluate detection performance across a dataset and does not include precision, recall, mAP, training, or fine-tuning experiments.

Its purpose is to evaluate autonomous implementation generation rather than develop or improve an object detection model.

### 15.10. Reference Test Coverage

The YOLO reference tests were prepared for this project because the assignment did not include the actual evaluation files.

They verify the selected functional requirements but cannot establish correctness against every possible instructor-defined or hidden test.

### 15.11. Reproducibility

The project retains its source code, selected traces, notebook, sample image, reference tests, and visual output.

However, exact reproduction depends on external model availability, API behavior, dependency versions, pretrained weights, and execution environment configuration.

The recorded notebook provides the experimental workflow, but a fully automated and version-locked YOLO reproduction pipeline remains future work.

## 16. Future Work

Several extensions would improve the system beyond the current course project.

A larger benchmark with more difficult tasks, hidden reference tests, and repeated experiments would provide a stronger basis for evaluating the multi-agent architecture.

The computational budget could be extended to account for token consumption, elapsed execution time, and estimated API cost.

The orchestration mechanism could allocate resources dynamically based on observed failures and the complexity of the remaining task rather than using predefined step limits.

The execution environment could be extended to support task-specific dependency configurations while preserving the original Docker restrictions.

In particular, completing and validating a dedicated Docker-based YOLO execution pipeline would address the main environmental limitation of the final case study.

Additional security mechanisms could also improve the separation between generated code and the independent evaluation process.

Finally, storing complete model identifiers, dependency versions, experimental seeds, and system configuration metadata alongside every trace would improve experimental reproducibility.

## 17. Conclusion

MAS-TraceGate was developed to investigate how autonomous code generation can be combined with independent execution evidence, specialized agent coordination, reference integrity protection, and controlled resource usage.

The project began with a basic coding agent and was gradually extended to include a reviewing agent, an orchestrator, a Docker execution environment, an evidence gate, computational budget management, and detailed execution tracing.

The automated core test suite reached 108 passing tests.

The programming experiments demonstrated successful code generation, independent evaluation, reviewer-assisted repair, and recovery from an observed invalid tool call.

The benchmark also showed that the additional multi-agent mechanisms introduce computational overhead. For the selected small tasks, direct language model generation required fewer logical LLM calls.

The final YOLO experiment demonstrated that the coding agent could generate the requested object detection implementation, execute the reference tests, preserve their integrity, and provide a successful final response.

The generated implementation detected six objects in the sample image and passed the independent reference tests.

Due to practical difficulties preparing the local YOLO dependency environment, this experiment was completed in Google Colab. The resulting difference in execution isolation is explicitly acknowledged.

The main outcome of this project is a functional educational prototype that separates code generation from evidence-based acceptance and preserves information about how an implementation was produced and evaluated.

The project does not establish that multi-agent coding is universally superior to direct language model generation. Instead, it demonstrates the implementation and practical behavior of mechanisms that support more controlled, observable, and verifiable autonomous coding.

## 18. Project Status

The core system implementation, automated testing, exploratory benchmark experiments, and functional YOLO case study have been completed.

The repository contains the generated YOLO implementation, reference tests, sample image, experimental notebook, execution trace, visual results, and selected records from the earlier experiments.

The main remaining technical extension is a fully validated Docker-based execution environment for the YOLO case study.

The current repository represents the completed recorded implementation and experimental work for the course project, subject to the limitations described in this document.

## 19. External Resources

The project uses the following external technologies and documentation:

- [Groq API Documentation](https://console.groq.com/docs)
- [Docker Documentation](https://docs.docker.com/)
- [Python Documentation](https://docs.python.org/3/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Ultralytics Documentation](https://docs.ultralytics.com/)
- [PyTorch Documentation](https://pytorch.org/docs/stable/)
- [Google Colab](https://colab.research.google.com/)

The pretrained YOLOv8n model is provided by Ultralytics. This project uses the existing model for inference and does not claim authorship of the model architecture or pretrained weights.
