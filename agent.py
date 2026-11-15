import json
import hashlib
from pathlib import Path

from llm import LLMClient
from trace_recorder import TraceRecorder
from tools import (
    list_files,
    read_file,
    edit_file,
    git_diff,
    analyze_python,
    run_pytest,
    run_command,
)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "列出代码仓库中的文件。"
                "用于了解 repository 结构并选择后续要读取的文件。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "相对于代码仓库根目录的路径，默认是 ."
                        ),
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "读取代码仓库中的一个文件。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "要读取的文件路径，例如 calculator.py"
                        ),
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": (
                "修改代码仓库中的文件。"
                "通过把 old_text 精确替换成 new_text 来修改文件。"
                "修改前应该先使用 read_file 查看文件内容。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "相对于 repository 根目录的文件路径，"
                            "例如 calculator.py"
                        ),
                    },
                    "old_text": {
                        "type": "string",
                        "description": (
                            "文件中当前存在、需要被替换的原始文本。"
                            "为了避免误修改，尽量提供足够具体的代码片段。"
                        ),
                    },
                    "new_text": {
                        "type": "string",
                        "description": (
                            "替换后的新文本。"
                        ),
                    },
                },
                "required": [
                    "path",
                    "old_text",
                    "new_text",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_python",
            "description": (
                "使用 Python AST 对指定 Python 文件进行静态分析。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Python 文件路径，例如 calculator.py"
                        ),
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_pytest",
            "description": (
                "在代码仓库中运行 pytest，"
                "获取真实的测试结果和报错信息。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "测试路径，默认 . 表示整个仓库。"
                        ),
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "git_diff",
            "description": (
                "查看当前 repository 尚未提交的代码修改，"
                "用于确认 Agent 实际修改了什么。"
                "修改代码后优先调用此工具检查 diff。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": (
                "受限终端 Tool，只允许执行安全白名单命令。"
                "命令必须是 list[str]，例如 ['git', 'status']。"
                "允许范围包括安全形式的 python -m pytest、pytest、"
                "pylint、git status、git diff。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "array",
                        "items": {
                            "type": "string",
                        },
                        "description": (
                            "命令参数列表，例如 ['git', 'status'] "
                            "或 ['python', '-m', 'pytest', '-q']。"
                        ),
                    }
                },
                "required": ["command"],
            },
        },
    },
]


class CodeAgent:

    def __init__(
        self,
        workspace: str,
        max_steps: int = 10,
        llm=None,
        trace_dir: str | None = None,
    ):
        self.workspace = str(
            Path(workspace).resolve()
        )

        self.max_steps = max_steps

        self.llm = llm or LLMClient()

        self.trace_dir = str(
            Path(trace_dir).resolve()
            if trace_dir
            else Path(__file__).parent / "traces"
        )
        self.last_trace_path = None
        self._trace = None

        prompt_path = (
            Path(__file__).parent
            / "prompts"
            / "system_prompt.txt"
        )

        self.system_prompt = prompt_path.read_text(
            encoding="utf-8"
        )

        self._reset_runtime_state()

    def _reset_runtime_state(self):
        self._last_tool_signature = None
        self._same_tool_call_count = 0
        self._read_file_cache = {}
        self._code_modified = False
        self._verified_after_edit = False
        self._run_stats = {
            "steps": 0,
            "tool_calls": 0,
            "unique_tools_used": set(),
            "repeated_calls_blocked": 0,
            "cached_reads_skipped": 0,
            "verification_gate_blocks": 0,
        }

    def _record_trace(self, event: str, **data):
        if self._trace is not None:
            self._trace.record(event, **data)

    def _serializable_run_stats(self) -> dict:
        return {
            **self._run_stats,
            "unique_tools_used": sorted(
                self._run_stats["unique_tools_used"]
            ),
        }

    @staticmethod
    def _tool_result_succeeded(result: str) -> bool:
        return result.startswith("Exit code: 0\n")

    @staticmethod
    def _is_pytest_command(arguments: dict) -> bool:
        command = arguments.get("command")

        if not isinstance(command, list):
            return False

        if command[:1] == ["pytest"]:
            return True

        return command[:3] == ["python", "-m", "pytest"]

    def _update_verification_state(
        self,
        tool_name: str,
        arguments: dict,
        result: str,
    ):
        if (
            tool_name == "edit_file"
            and result.startswith("Successfully edited")
        ):
            self._code_modified = True
            self._verified_after_edit = False

            self._record_trace(
                "workspace_modified",
                path=arguments.get("path"),
            )
            return

        is_verification = tool_name == "run_pytest" or (
            tool_name == "run_command"
            and self._is_pytest_command(arguments)
        )

        if is_verification and self._code_modified:
            self._verified_after_edit = self._tool_result_succeeded(
                result
            )

            self._record_trace(
                "verification",
                tool=tool_name,
                passed=self._verified_after_edit,
            )

    def _verification_required(self) -> bool:
        return self._code_modified and not self._verified_after_edit

    @staticmethod
    def _tool_signature(
        tool_name: str,
        arguments: dict,
    ) -> str:
        return json.dumps(
            {
                "tool_name": tool_name,
                "arguments": arguments,
            },
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )

    def _loop_guard_observation(
        self,
        tool_name: str,
        arguments: dict,
    ) -> str | None:
        signature = self._tool_signature(
            tool_name,
            arguments,
        )

        if signature == self._last_tool_signature:
            self._same_tool_call_count += 1
        else:
            self._last_tool_signature = signature
            self._same_tool_call_count = 1

        if self._same_tool_call_count < 3:
            return None

        self._run_stats["repeated_calls_blocked"] += 1

        print("[Loop Guard] Repeated tool call detected")

        return (
            "The exact same tool call has already been repeated "
            "several times.\n"
            "Do not call it again.\n"
            "Use the existing observations and choose a different "
            "action,\n"
            "or provide the final answer if the task is complete."
        )

    def _cache_key_for_path(self, path: str) -> str | None:
        try:
            target_path = (
                Path(self.workspace) / path
            ).resolve()
            workspace_path = Path(self.workspace).resolve()

            if (
                target_path != workspace_path
                and workspace_path not in target_path.parents
            ):
                return None

            return str(target_path.relative_to(workspace_path))

        except Exception:
            return None

    def _file_content_hash(self, path: str) -> str | None:
        try:
            target_path = (
                Path(self.workspace) / path
            ).resolve()

            if not target_path.is_file():
                return None

            digest = hashlib.sha256()

            with target_path.open("rb") as file_obj:
                for chunk in iter(
                    lambda: file_obj.read(1024 * 1024),
                    b"",
                ):
                    digest.update(chunk)

            return digest.hexdigest()

        except Exception:
            return None

    def _cached_read_observation(
        self,
        tool_name: str,
        arguments: dict,
    ) -> str | None:
        if tool_name != "read_file":
            return None

        path = arguments.get("path")

        if not path:
            return None

        cache_key = self._cache_key_for_path(path)
        content_hash = self._file_content_hash(path)

        if not cache_key or not content_hash:
            return None

        if self._read_file_cache.get(cache_key) != content_hash:
            return None

        self._run_stats["cached_reads_skipped"] += 1

        print(
            f"[Context Cache] Skip unchanged file: {cache_key}"
        )

        return (
            f"File {cache_key} has already been read and has not "
            "changed.\n"
            "Its previous content is already available in the "
            "conversation context.\n"
            "Do not read it again unless necessary."
        )

    def _remember_file_read(self, path: str):
        cache_key = self._cache_key_for_path(path)
        content_hash = self._file_content_hash(path)

        if cache_key and content_hash:
            self._read_file_cache[cache_key] = content_hash

    def _invalidate_file_cache(self, path: str):
        cache_key = self._cache_key_for_path(path)

        if cache_key:
            self._read_file_cache.pop(cache_key, None)

    def _print_observation(self, result: str):
        print("\n[Observation]")

        # Terminal 中不要打印过多内容
        if len(result) > 2000:
            print(
                result[:2000]
                + "\n... truncated ..."
            )
        else:
            print(result)

    def _print_run_summary(self):
        print("\n========== Run Summary ==========")
        print(f"Steps: {self._run_stats['steps']}")
        print(f"Tool calls: {self._run_stats['tool_calls']}")
        print(
            "Unique tools used: "
            f"{len(self._run_stats['unique_tools_used'])}"
        )
        print(
            "Repeated calls blocked: "
            f"{self._run_stats['repeated_calls_blocked']}"
        )
        print(
            "Cached reads skipped: "
            f"{self._run_stats['cached_reads_skipped']}"
        )
        print(
            "Verification gate blocks: "
            f"{self._run_stats['verification_gate_blocks']}"
        )

    def execute_tool(
        self,
        tool_name: str,
        arguments: dict,
    ) -> str:
        """
        根据 LLM 的 Tool Call，
        真正执行 Python 函数。
        """

        try:

            if tool_name == "list_files":

                return list_files(
                    self.workspace,
                    arguments.get("path", "."),
                )

            if tool_name == "read_file":

                return read_file(
                    self.workspace,
                    arguments["path"],
                )
            if tool_name == "edit_file":

                result = edit_file(
                    self.workspace,
                    arguments["path"],
                    arguments["old_text"],
                    arguments["new_text"],
                )

                if result.startswith("Successfully edited"):
                    self._invalidate_file_cache(
                        arguments["path"],
                    )

                return result

            if tool_name == "analyze_python":

                return analyze_python(
                    self.workspace,
                    arguments["path"],
                )

            if tool_name == "run_pytest":

                return run_pytest(
                    self.workspace,
                    arguments.get("path", "."),
                )

            if tool_name == "git_diff":

                return git_diff(self.workspace)

            if tool_name == "run_command":

                return run_command(
                    self.workspace,
                    arguments["command"],
                )

            return f"Unknown tool: {tool_name}"

        except Exception as e:

            return (
                f"Tool execution failed: "
                f"{type(e).__name__}: {e}"
            )

    @staticmethod
    def parse_arguments(arguments):
        """
        Tool Call 中的 arguments
        有时是 JSON 字符串，有时已经是 dict。
        """

        if isinstance(arguments, dict):
            return arguments

        if isinstance(arguments, str):

            if not arguments.strip():
                return {}

            return json.loads(arguments)

        return {}

    def run(self, user_query: str) -> str:
        """
        Agent Loop 核心。
        """

        self._reset_runtime_state()

        self._trace = TraceRecorder(self.trace_dir)
        self.last_trace_path = str(self._trace.path)
        self._record_trace(
            "run_start",
            task=user_query,
            workspace=self.workspace,
            max_steps=self.max_steps,
        )

        messages = [
            {
                "role": "system",
                "content": self.system_prompt,
            },
            {
                "role": "user",
                "content": user_query,
            },
        ]

        try:
            return self._run_loop(messages)
        except Exception as e:
            self._record_trace(
                "run_end",
                status="error",
                error_type=type(e).__name__,
                error=str(e),
                stats=self._serializable_run_stats(),
            )
            raise

    def _run_loop(self, messages: list) -> str:
        for step in range(1, self.max_steps + 1):

            self._run_stats["steps"] = step

            print(
                f"\n========== Agent Step {step} =========="
            )

            message, actual_model = self.llm.chat(
                messages=messages,
                tools=TOOLS,
            )

            print(
                f"[Model] {actual_model}"
            )

            self._record_trace(
                "agent_message",
                step=step,
                model=actual_model,
                content=message.get("content"),
                tool_call_count=len(
                    message.get("tool_calls") or []
                ),
            )

            # 把 LLM 的回答加入历史
            messages.append(message)

            tool_calls = message.get(
                "tool_calls"
            ) or []

            # 如果没有 Tool Call，
            # 说明 Agent 认为任务已经完成
            if not tool_calls:

                if self._verification_required():
                    self._run_stats[
                        "verification_gate_blocks"
                    ] += 1

                    gate_message = (
                        "Runtime verification gate: code was modified, "
                        "but no successful pytest run has occurred after "
                        "the latest edit. Run run_pytest (or an allowed "
                        "pytest command) and only finish after it passes."
                    )

                    print(f"\n[Verification Gate] {gate_message}")
                    self._record_trace(
                        "verification_gate",
                        step=step,
                        action="blocked_unverified_completion",
                    )
                    messages.append(
                        {
                            "role": "user",
                            "content": gate_message,
                        }
                    )
                    continue

                final_answer = (
                    message.get("content")
                    or "Agent finished without text output."
                )

                self._print_run_summary()

                status = (
                    "verified_success"
                    if self._code_modified
                    else "completed"
                )
                self._record_trace(
                    "run_end",
                    status=status,
                    final_answer=final_answer,
                    stats=self._serializable_run_stats(),
                )

                return final_answer

            # 执行所有 Tool Calls
            for tool_call in tool_calls:

                function = tool_call["function"]

                tool_name = function["name"]

                arguments = self.parse_arguments(
                    function.get(
                        "arguments",
                        {},
                    )
                )

                print(
                    f"\n[Tool Call] {tool_name}"
                )

                print(
                    f"[Arguments] {arguments}"
                )

                self._record_trace(
                    "tool_call",
                    step=step,
                    tool=tool_name,
                    arguments=arguments,
                )

                self._run_stats["tool_calls"] += 1
                self._run_stats["unique_tools_used"].add(
                    tool_name
                )

                result = self._loop_guard_observation(
                    tool_name,
                    arguments,
                )

                if result is None:
                    result = self._cached_read_observation(
                        tool_name,
                        arguments,
                    )

                if result is None:
                    result = self.execute_tool(
                        tool_name,
                        arguments,
                    )

                    if tool_name == "read_file":
                        self._remember_file_read(
                            arguments["path"],
                        )

                self._print_observation(result)

                self._record_trace(
                    "tool_result",
                    step=step,
                    tool=tool_name,
                    result=result,
                )
                self._update_verification_state(
                    tool_name,
                    arguments,
                    result,
                )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": result,
                    }
                )

        self._print_run_summary()

        final_answer = (
            "Agent 达到了最大执行步数，"
            "但还没有产生最终答案。"
        )

        self._record_trace(
            "run_end",
            status="max_steps_exceeded",
            final_answer=final_answer,
            verification_required=self._verification_required(),
            stats=self._serializable_run_stats(),
        )

        return final_answer
