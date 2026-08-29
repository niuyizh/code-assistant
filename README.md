# Repo-level Coding Agent

A lightweight **repo-level Coding Agent** built from scratch to explore the core mechanics behind modern coding agents:

**LLM + Tool Calling + Agent Runtime + Environment Feedback**

Unlike a standard code chatbot that simply follows:

```text
Prompt → LLM → Answer
```

this project implements a multi-step agent loop:

```text
Goal
→ LLM Decision
→ Tool Call
→ Environment Observation
→ Code Modification
→ Verification
→ Final Answer
```

The agent can inspect a repository, run real tests, locate bugs, modify files, inspect code diffs, and verify whether the fix actually works.

---

## Architecture

<p align="center">
  <img src="assets/architecture.png" width="1000" alt="Repo-level Coding Agent Architecture">
</p>

The core loop is:

```text
LLM
 ↓
Tool Call
 ↓
Agent Runtime
 ↓
Tool Execution
 ↓
Observation
 ↓
LLM
```

---

## Features

* **Repository inspection** with file listing and file reading
* **Real test execution** using `pytest`
* **Automatic code modification**
* **Git diff inspection** after code changes
* **Restricted terminal execution**
* **Python AST analysis**
* **Loop Guard** for repeated Tool Calls
* **Context Cache** for unchanged files
* **Retry / Timeout** for unstable API requests
* **Workspace Boundary** for repository-level file safety
* **Execution Trace** for debugging Agent behavior
* **Max Steps** to prevent infinite Agent loops

---

## Tools

| Tool               | Description                               |
| ------------------ | ----------------------------------------- |
| `list_files`     | Inspect repository structure              |
| `read_file`      | Read source files                         |
| `analyze_python` | Perform basic Python AST analysis         |
| `run_pytest`     | Run pytest and collect real test feedback |
| `edit_file`      | Modify repository files                   |
| `git_diff`       | Inspect uncommitted code changes          |
| `run_command`    | Execute restricted allowlisted commands   |

---

## Typical Workflow

For a bug-fixing task, the Agent may autonomously execute:

```text
list_files
   ↓
run_pytest
   ↓
read_file
   ↓
edit_file
   ↓
git_diff
   ↓
run_pytest
   ↓
Final Answer
```

Example environment feedback:

```text
Before Fix:
1 failed, 3 passed

After Fix:
4 passed
```

The Agent only reports success after verifying the modification against the real execution environment.

---

## Project Structure

```text
code_assistant/
├── README.md
├── main.py
├── agent.py
├── llm.py
│
├── assets/
│   └── architecture.png
│
├── prompts/
│   └── system_prompt.txt
│
├── tools/
│   ├── __init__.py
│   ├── file_tools.py
│   ├── ast_tool.py
│   ├── test_tool.py
│   ├── git_tool.py
│   └── shell_tool.py
│
└── demo_project/
    ├── calculator.py
    └── test_calculator.py
```

---

## Quick Start

### 1. Create the environment

```bash
conda create -n code_assistant python=3.11 pip -y
conda activate code_assistant
```

### 2. Install dependencies

```bash
python -m pip install requests pytest pylint
```

### 3. Configure the SiliconFlow API Key

Do not hard-code the API key into the source code.

```bash
read -s SILICONFLOW_API_KEY
```

Paste your API key and press Enter, then:

```bash
export SILICONFLOW_API_KEY
```

Check that the environment variable is available:

```bash
python -c "import os; print(bool(os.getenv('SILICONFLOW_API_KEY')))"
```

Expected output:

```text
True
```

### 4. Run the demo tests

```bash
python -m pytest demo_project -q
```

The demo repository intentionally contains a bug, so the initial result should include:

```text
1 failed, 3 passed
```

### 5. Start the Agent

```bash
python main.py --repo demo_project
```

Since `demo_project` is the default repository, this also works:

```bash
python main.py
```

---

## Demo Prompt

A recommended prompt is:

```text
请修复当前代码仓库中导致 pytest 失败的问题。请自主检查项目、定位根因并进行最小必要修改。修改后必须重新运行测试验证；只有相关测试全部通过后才能认为任务完成。不要修改与问题无关的代码。
```

A shorter version for demonstration:

```text
修复当前 repository 中的测试失败，并验证修复结果。
```

The user specifies **what** should be achieved.

The Agent decides **how** to achieve it.

---

## Example Trace

```text
========== Agent Step 1 ==========

[Tool Call] list_files
[Observation]
calculator.py
test_calculator.py

[Tool Call] run_pytest
[Observation]
1 failed, 3 passed


========== Agent Step 2 ==========

[Tool Call] read_file
[Arguments]
{"path": "calculator.py"}


========== Agent Step 3 ==========

[Tool Call] edit_file
[Observation]
Successfully edited calculator.py

[Tool Call] git_diff
[Observation]
-return a + b
+return a - b


========== Agent Step 4 ==========

[Tool Call] run_pytest
[Observation]
4 passed


========== Final Answer ==========

The bug has been fixed and all tests pass.
```

---

## Reliability Mechanisms

The project includes several lightweight runtime mechanisms to make the Agent more reliable:

* **Loop Guard** — blocks repeated identical Tool Calls
* **Context Cache** — avoids repeatedly returning unchanged file contents
* **Retry / Timeout** — handles network failures and slow LLM API responses
* **Workspace Boundary** — prevents file access outside the target repository
* **Max Steps** — prevents uncontrolled infinite execution
* **Trace / Logging** — records Tool Calls, arguments, and observations

---

## Current Limitations

This project is currently an educational MVP.

It:

* primarily targets Python repositories;
* uses `pytest` as the main execution feedback;
* uses lightweight text-based code editing;
* does not yet execute untrusted code inside a full Docker sandbox;
* does not yet include large-repository retrieval or RAG;
* does not automatically create Git commits or Pull Requests.

---

## Future Work

* Docker-level execution sandbox
* Repository code search
* Symbol-level retrieval
* RAG for large repositories
* Git commit / Pull Request integration
* Stronger code-quality and security evaluators

---

## Core Idea

A practical Coding Agent is more than an LLM with a few functions attached.

It is a system composed of:

```text
Model
+
Tools
+
Agent Runtime
+
Environment
+
Context
+
Evaluation
+
Reliability Infrastructure
```

The LLM decides the next action, the runtime executes it, and the environment provides real feedback for the next decision.
