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
* **Verification Gate** that blocks completion after an unverified edit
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
├── trace_recorder.py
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
├── tests/
│   └── test_agent_runtime.py
│
├── traces/
│   └── README.md
│
├── datasets/
│   ├── README.md
│   ├── prepare_quixbugs_mini.py
│   └── quixbugs_mini/
│       ├── tasks.jsonl
│       └── workspaces/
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

Every run prints the path of its generated JSONL trace when it finishes.

### 6. Run the runtime tests

These tests use a fake LLM and do not require an API key:

```bash
python -m unittest discover -s tests -v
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

In addition to terminal output, every run is persisted as
`traces/<run-id>.jsonl`. The file contains timestamped events and a final
status such as `completed`, `verified_success`, `max_steps_exceeded`, or
`error`.

Example JSONL events:

```json
{"event":"run_start","task":"Fix the failing test"}
{"event":"tool_call","step":1,"tool":"edit_file","arguments":{"path":"calculator.py"}}
{"event":"tool_result","step":1,"tool":"edit_file","result":"Successfully edited calculator.py"}
{"event":"tool_call","step":2,"tool":"run_pytest","arguments":{"path":"."}}
{"event":"tool_result","step":2,"tool":"run_pytest","result":"Exit code: 0 ..."}
{"event":"verification","tool":"run_pytest","passed":true}
{"event":"run_end","status":"verified_success"}
```

Runtime traces are ignored by Git because they may contain local paths or
repository content. Review a trace before sharing it. Sensitive fields such
as API keys, passwords, secrets, and tokens are redacted automatically.

The same events remain visible in the terminal for interactive debugging:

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
* **Trace / Logging** — persists Tool Calls, arguments, observations, and outcomes as JSONL
* **Verification Gate** — after a successful edit, only a later successful pytest run unlocks completion

---

## Mini Evaluation Dataset

`datasets/quixbugs_mini/` contains ten isolated Python bug-fixing tasks derived
from the MIT-licensed QuixBugs benchmark. Every buggy baseline has at least one
failing test, and the corresponding upstream fix passes all tests. Correct
implementations are not included in the task workspaces.

See [`datasets/README.md`](datasets/README.md) for task selection, preparation,
and run instructions.

---

## 一次完整运行：修复 GCD

下面这次运行使用了 `quixbugs_mini` 中的 GCD 任务。Agent 面对的是一份有缺陷的实现和 6 个参数化测试，不会读取参考答案。

运行结果：

```text
初始测试：5 failed, 1 passed
代码修改：return gcd(a % b, b) → return gcd(b, a % b)
最终测试：6 passed
运行状态：verified_success
Agent 步数：7
工具调用：9
```

### Agent 实际做了什么

| 步骤 | 动作 | 从环境中得到的信息 | 下一步判断 |
| --- | --- | --- | --- |
| 1 | `list_files`、`run_pytest` | 找到源码和测试；确认基线为 5 失败、1 通过 | 需要同时查看实现与测试用例 |
| 2 | 两次 `read_file` | 递归调用把参数写成了 `gcd(a % b, b)` | 欧几里得算法的参数顺序有误 |
| 3 | `edit_file` | 将递归调用改为 `gcd(b, a % b)` | 检查这次修改 |
| 4 | `git_diff` | 返回 `No git diff changes` | 结果和预期不一致，需要确认 Git 状态 |
| 5 | `run_command git status` | `datasets/` 目录尚未被 Git 跟踪，所以普通 `git diff` 看不到修改 | 直接重新读取文件，并用测试验证真实状态 |
| 6 | `read_file`、`run_pytest` | 修改已经写入文件；6 个测试全部通过 | 满足验证条件 |
| 7 | 输出结论 | Runtime 确认修改之后存在一次成功测试 | 记录 `verified_success` 并结束 |

这条轨迹里，规划不是一份提前写死的步骤表。Model 每轮都会根据刚收到的观察决定下一步：先建立失败基线，再定位代码、修改、检查差异和运行测试。`git_diff` 没有给出预期结果时，它没有直接结束，而是转去查看 `git status`，随后重新读取文件并执行测试。

### Model、Runtime 和工具如何配合

Model 负责理解任务、选择工具和解释反馈。它生成的是结构化的工具请求，例如：

```json
{"name": "run_pytest", "arguments": {}}
```

Runtime 收到请求后，找到对应的 Python 工具函数，在当前工作区真正启动 `pytest`，再把标准输出、错误信息和退出码放回对话上下文。下一轮 Model 看到这些真实结果后，继续决定要读哪个文件、改哪一行或是否再次验证。

```text
Model 决定动作
    ↓
Runtime 校验并执行工具
    ↓
文件系统 / Git / pytest 返回结果
    ↓
Runtime 把观察写入 messages
    ↓
Model 根据新信息决定下一步
```

因此，“Runtime 负责真实执行”指的是：Model 提议动作，Runtime 才真正读写文件和启动进程。两者分工后，语言模型的判断能够落到一个可检查的环境中，工具权限、超时、循环限制和验证条件也由程序控制。

### 记忆、反思与环境反馈

一次运行中的短期记忆保存在 `messages`：用户任务、Model 的判断、工具参数和工具结果都会进入后续轮次。文件读取缓存会避免反复返回没有变化的内容；文件修改后，相应缓存会失效，让 Agent 重新读取最新版本。

这里没有单独命名为 `Reflection` 的模块。反思发生在连续决策里：Model 看到 `git_diff` 的异常反馈，重新判断原因，改用 `git status`，再通过读取文件和测试完成验证。这种调整来自 Model 对上下文的推理能力，也依赖 Runtime 持续把环境反馈送回给它。Runtime 还通过 Verification Gate 强制执行一条规则：修改代码后，必须有一次新的成功测试，Agent 才能报告完成。

每轮事件会同时写入 `traces/*.jsonl`。它记录了任务、Model 输出、工具调用、观察、验证结果和最终状态，适合课后复盘：哪一步获得了关键证据，哪一步遇到意外，Agent 又如何改变动作。轨迹文件是运行记录；当前实现不会在下一次任务开始时自动把旧轨迹加载成长期记忆。

这次运行也暴露了一个具体的数据准备问题：任务工作区处于未跟踪状态时，`git diff` 无法展示修改。正式批量评测前，可以先提交或暂存基线，让每个任务的补丁都能被 Git 稳定记录。其余 9 个任务可以沿用同样的字段统计成功率、工具调用数、步数和失败原因。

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
