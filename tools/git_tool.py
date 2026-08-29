import subprocess
from pathlib import Path


def _truncate_output(output: str, max_chars: int = 12000) -> str:
    if len(output) <= max_chars:
        return output

    return (
        "... output truncated ...\n"
        + output[-max_chars:]
    )


def git_diff(root: str) -> str:
    """
    查看当前 workspace 中尚未提交的代码修改。
    """
    root_path = Path(root).resolve()

    try:
        repo_check = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=20,
        )

    except subprocess.TimeoutExpired:
        return "git diff is unavailable because git repository check timed out."

    except Exception as e:
        return f"git diff is unavailable: {e}"

    if repo_check.returncode != 0:
        return (
            "git diff is unavailable because the workspace "
            "is not a Git repository."
        )

    try:
        result = subprocess.run(
            ["git", "diff", "--", "."],
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=20,
        )

    except subprocess.TimeoutExpired:
        return "git diff timed out after 20 seconds"

    except Exception as e:
        return f"Failed to run git diff: {e}"

    output = (
        f"Exit code: {result.returncode}\n\n"
        f"STDOUT:\n{result.stdout}\n\n"
        f"STDERR:\n{result.stderr}"
    )

    if result.returncode == 0 and not result.stdout.strip():
        output = (
            "Exit code: 0\n\n"
            "STDOUT:\nNo git diff changes.\n\n"
            f"STDERR:\n{result.stderr}"
        )

    return _truncate_output(output)
