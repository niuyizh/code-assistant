import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


SOURCE_URL = "https://github.com/jkoppel/QuixBugs.git"
SOURCE_COMMIT = "4257f44b0ff1181dedaedee6a447e133219fcebf"

PROGRAMS = (
    "gcd",
    "get_factors",
    "hanoi",
    "is_valid_parenthesization",
    "max_sublist_sum",
    "mergesort",
    "next_palindrome",
    "powerset",
    "quicksort",
    "to_base",
)

TASK_TEMPLATE = (
    "The repository contains one buggy Python algorithm. "
    "Run the test suite, locate the defect, make the smallest necessary "
    "change, and rerun the tests. Only report success after all tests pass."
)

TASK_TEMPLATE_ZH = (
    "当前仓库包含一个有缺陷的 Python 算法。请先运行测试，定位根因，"
    "进行最小必要修改，然后重新运行测试。只有全部测试通过后才能报告成功。"
)


def run_git(*args: str, cwd: Path | None = None):
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )


def clone_source(destination: Path) -> Path:
    run_git("clone", "--no-checkout", SOURCE_URL, str(destination))
    run_git("fetch", "--depth", "1", "origin", SOURCE_COMMIT, cwd=destination)
    run_git("checkout", "--detach", SOURCE_COMMIT, cwd=destination)
    return destination


def validate_source(source: Path):
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=source,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    if revision != SOURCE_COMMIT:
        raise ValueError(
            "QuixBugs checkout is at "
            f"{revision}, expected pinned commit {SOURCE_COMMIT}."
        )

    required = [
        source / "LICENSE",
        source / "conftest.py",
        source / "python_testcases" / "load_testdata.py",
    ]

    for program in PROGRAMS:
        required.extend(
            [
                source / "python_programs" / f"{program}.py",
                source / "python_testcases" / f"test_{program}.py",
                source / "json_testcases" / f"{program}.json",
            ]
        )

    missing = [str(path) for path in required if not path.is_file()]

    if missing:
        raise FileNotFoundError(
            "QuixBugs source is missing required files:\n"
            + "\n".join(missing)
        )


def prepare_task(source: Path, output: Path, program: str) -> dict:
    task_dir = output / "workspaces" / program
    program_dir = task_dir / "python_programs"
    test_dir = task_dir / "python_testcases"
    data_dir = task_dir / "json_testcases"

    program_dir.mkdir(parents=True)
    test_dir.mkdir()
    data_dir.mkdir()

    shutil.copy2(source / "LICENSE", task_dir / "LICENSE")
    shutil.copy2(source / "conftest.py", task_dir / "conftest.py")
    shutil.copy2(
        source / "python_programs" / f"{program}.py",
        program_dir / f"{program}.py",
    )
    shutil.copy2(
        source / "python_testcases" / "load_testdata.py",
        test_dir / "load_testdata.py",
    )
    shutil.copy2(
        source / "python_testcases" / f"test_{program}.py",
        test_dir / f"test_{program}.py",
    )
    shutil.copy2(
        source / "json_testcases" / f"{program}.json",
        data_dir / f"{program}.json",
    )

    (program_dir / "__init__.py").touch()

    metadata = {
        "task_id": f"quixbugs-{program}",
        "program": program,
        "workspace": f"workspaces/{program}",
        "task": TASK_TEMPLATE,
        "task_zh": TASK_TEMPLATE_ZH,
        "test_command": "python -m pytest -q",
        "source_url": SOURCE_URL,
        "source_commit": SOURCE_COMMIT,
        "license": "MIT",
    }
    (task_dir / "task.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return metadata


def prepare_dataset(source: Path, output: Path, force: bool):
    validate_source(source)

    if output.exists():
        if not force:
            raise FileExistsError(
                f"Output already exists: {output}. Use --force to replace it."
            )

        shutil.rmtree(output)

    output.mkdir(parents=True)
    tasks = [prepare_task(source, output, name) for name in PROGRAMS]
    manifest_path = output / "tasks.jsonl"
    manifest_path.write_text(
        "".join(
            json.dumps(task, ensure_ascii=False) + "\n"
            for task in tasks
        ),
        encoding="utf-8",
    )
    print(f"Prepared {len(tasks)} tasks in {output}")
    print(f"Manifest: {manifest_path}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prepare 10 isolated QuixBugs Python workspaces."
    )
    parser.add_argument(
        "--source",
        type=Path,
        help="Existing QuixBugs checkout; otherwise clone the pinned commit.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).parent / "quixbugs_mini",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace the exact output directory if it already exists.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    output = args.output.resolve()

    if args.source:
        prepare_dataset(args.source.resolve(), output, args.force)
        return

    with tempfile.TemporaryDirectory(prefix="quixbugs-source-") as temp_dir:
        source = clone_source(Path(temp_dir) / "QuixBugs")
        prepare_dataset(source, output, args.force)


if __name__ == "__main__":
    main()
