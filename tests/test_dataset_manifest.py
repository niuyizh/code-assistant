import json
import unittest
from pathlib import Path


class DatasetManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset_root = (
            Path(__file__).parents[1]
            / "datasets"
            / "quixbugs_mini"
        )
        cls.tasks = [
            json.loads(line)
            for line in (
                cls.dataset_root / "tasks.jsonl"
            ).read_text(encoding="utf-8").splitlines()
        ]

    def test_dataset_has_ten_unique_tasks(self):
        task_ids = [task["task_id"] for task in self.tasks]

        self.assertEqual(len(task_ids), 10)
        self.assertEqual(len(set(task_ids)), 10)

    def test_each_workspace_is_complete_without_reference_solution(self):
        for task in self.tasks:
            workspace = self.dataset_root / task["workspace"]
            program = task["program"]

            self.assertTrue(
                (workspace / "python_programs" / f"{program}.py").is_file()
            )
            self.assertTrue(
                (
                    workspace
                    / "python_testcases"
                    / f"test_{program}.py"
                ).is_file()
            )
            self.assertTrue(
                (workspace / "json_testcases" / f"{program}.json").is_file()
            )
            self.assertFalse(
                (workspace / "correct_python_programs").exists()
            )


if __name__ == "__main__":
    unittest.main()
