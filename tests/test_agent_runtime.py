import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from agent import CodeAgent
from trace_recorder import TraceRecorder


def tool_message(call_id: str, name: str, arguments: dict) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments),
                },
            }
        ],
    }


def final_message(content: str) -> dict:
    return {
        "role": "assistant",
        "content": content,
    }


class FakeLLM:
    def __init__(self, messages: list[dict]):
        self.messages = list(messages)
        self.histories = []

    def chat(self, messages: list, tools: list):
        del tools
        self.histories.append(deepcopy(messages))

        if not self.messages:
            raise AssertionError("FakeLLM ran out of responses")

        return self.messages.pop(0), "fake-model"


class StubCodeAgent(CodeAgent):
    def __init__(self, *args, tool_results: dict, **kwargs):
        self.tool_results = tool_results
        super().__init__(*args, **kwargs)

    def execute_tool(self, tool_name: str, arguments: dict) -> str:
        del arguments
        result = self.tool_results[tool_name]

        if isinstance(result, list):
            if not result:
                raise AssertionError(
                    f"No remaining result for tool {tool_name}"
                )
            return result.pop(0)

        return result


class AgentRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.workspace = self.root / "workspace"
        self.trace_dir = self.root / "traces"
        self.workspace.mkdir()

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def read_events(path: str) -> list[dict]:
        return [
            json.loads(line)
            for line in Path(path).read_text(
                encoding="utf-8"
            ).splitlines()
        ]

    def test_unmodified_task_can_finish_without_pytest(self):
        llm = FakeLLM([final_message("Explanation complete")])
        agent = StubCodeAgent(
            workspace=str(self.workspace),
            llm=llm,
            trace_dir=str(self.trace_dir),
            tool_results={},
        )

        answer = agent.run("Explain the repository")
        events = self.read_events(agent.last_trace_path)

        self.assertEqual(answer, "Explanation complete")
        self.assertEqual(events[-1]["status"], "completed")

    def test_unverified_completion_is_blocked_until_pytest_passes(self):
        llm = FakeLLM(
            [
                tool_message(
                    "call-edit",
                    "edit_file",
                    {
                        "path": "calculator.py",
                        "old_text": "a + b",
                        "new_text": "a - b",
                    },
                ),
                final_message("Fixed without verification"),
                tool_message(
                    "call-test",
                    "run_pytest",
                    {"path": "."},
                ),
                final_message("Fixed and verified"),
            ]
        )
        agent = StubCodeAgent(
            workspace=str(self.workspace),
            llm=llm,
            trace_dir=str(self.trace_dir),
            tool_results={
                "edit_file": "Successfully edited calculator.py",
                "run_pytest": (
                    "Exit code: 0\n\nSTDOUT:\n4 passed\n\nSTDERR:\n"
                ),
            },
        )

        answer = agent.run("Fix the failing test")
        events = self.read_events(agent.last_trace_path)
        event_names = [event["event"] for event in events]

        self.assertEqual(answer, "Fixed and verified")
        self.assertIn("verification_gate", event_names)
        self.assertEqual(events[-1]["status"], "verified_success")
        self.assertEqual(
            events[-1]["stats"]["verification_gate_blocks"],
            1,
        )
        self.assertIn(
            "Runtime verification gate",
            llm.histories[2][-1]["content"],
        )

    def test_failed_pytest_cannot_unlock_completion(self):
        llm = FakeLLM(
            [
                tool_message(
                    "call-edit",
                    "edit_file",
                    {
                        "path": "calculator.py",
                        "old_text": "a + b",
                        "new_text": "a - b",
                    },
                ),
                tool_message(
                    "call-test",
                    "run_pytest",
                    {"path": "."},
                ),
                final_message("Tests still fail, but done"),
            ]
        )
        agent = StubCodeAgent(
            workspace=str(self.workspace),
            max_steps=3,
            llm=llm,
            trace_dir=str(self.trace_dir),
            tool_results={
                "edit_file": "Successfully edited calculator.py",
                "run_pytest": (
                    "Exit code: 1\n\nSTDOUT:\n1 failed\n\nSTDERR:\n"
                ),
            },
        )

        answer = agent.run("Fix the failing test")
        events = self.read_events(agent.last_trace_path)

        self.assertIn("最大执行步数", answer)
        self.assertEqual(events[-1]["status"], "max_steps_exceeded")
        self.assertTrue(events[-1]["verification_required"])


class TraceRecorderTests(unittest.TestCase):
    def test_sensitive_fields_are_redacted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            recorder = TraceRecorder(temp_dir)
            recorder.record(
                "example",
                arguments={
                    "api_key": "should-not-appear",
                    "path": "src/app.py",
                },
            )
            payload = json.loads(
                recorder.path.read_text(encoding="utf-8")
            )

        self.assertEqual(
            payload["arguments"]["api_key"],
            "[REDACTED]",
        )
        self.assertNotIn("should-not-appear", str(payload))


if __name__ == "__main__":
    unittest.main()
