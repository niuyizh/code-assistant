import subprocess
import sys
from pathlib import Path

from tools.file_tools import resolve_safe_path


def run_pytest(
    root: str,
    path: str = ".",
    timeout: int = 30,
) -> str:
    """
    在当前仓库中执行 pytest。
    """

    root_path = Path(root).resolve()
    target_path = resolve_safe_path(root, path)

    command = [
        sys.executable,
        "-m",
        "pytest",
        str(target_path),
        "-q",
    ]

    try:
        result = subprocess.run(
            command,
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    except subprocess.TimeoutExpired:
        return f"pytest timed out after {timeout} seconds"

    except Exception as e:
        return f"Failed to run pytest: {e}"

    output = (
        f"Exit code: {result.returncode}\n\n"
        f"STDOUT:\n{result.stdout}\n\n"
        f"STDERR:\n{result.stderr}"
    )

    # 防止测试输出太长
    max_chars = 12000

    if len(output) > max_chars:
        output = (
            "... output truncated ...\n"
            + output[-max_chars:]
        )

    return output