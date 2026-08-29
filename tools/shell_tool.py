import subprocess
from pathlib import Path

from tools.file_tools import resolve_safe_path


FORBIDDEN_TOKENS = {
    "rm",
    "sudo",
    "apt",
    "curl",
    "wget",
    "bash",
    "sh",
    "chmod",
    "chown",
    "scp",
    "ssh",
}

SHELL_METACHARS = (
    "&&",
    "||",
    ";",
    "|",
    "`",
    "$(",
    ">",
    "<",
)

GIT_STATUS_ARGS = {
    "--short",
    "-s",
    "--porcelain",
    "--porcelain=v1",
    "--branch",
    "-b",
}

GIT_DIFF_ARGS = {
    "--",
    ".",
    "--stat",
    "--name-only",
    "--name-status",
}

PYTEST_FLAGS = {
    "-q",
    "-v",
    "-vv",
    "-s",
    "-x",
    "--disable-warnings",
}

PYTEST_TB_VALUES = {
    "auto",
    "long",
    "short",
    "line",
    "native",
    "no",
}


def _truncate_output(output: str, max_chars: int = 12000) -> str:
    if len(output) <= max_chars:
        return output

    return (
        "... output truncated ...\n"
        + output[-max_chars:]
    )


def _contains_forbidden_token(command: list[str]) -> bool:
    for token in command:
        lowered = token.lower()

        if lowered in FORBIDDEN_TOKENS:
            return True

        if any(meta in token for meta in SHELL_METACHARS):
            return True

    return False


def _is_safe_relative_target(root: str, value: str) -> bool:
    if not value or value.startswith("-"):
        return False

    path_part = value.split("::", 1)[0]

    if not path_part:
        return False

    try:
        resolve_safe_path(root, path_part)
    except Exception:
        return False

    return True


def _is_safe_pytest_arg(root: str, arg: str) -> bool:
    if arg in PYTEST_FLAGS:
        return True

    if arg.startswith("--maxfail="):
        value = arg.removeprefix("--maxfail=")
        return value.isdigit() and int(value) >= 1

    if arg.startswith("--tb="):
        value = arg.removeprefix("--tb=")
        return value in PYTEST_TB_VALUES

    return _is_safe_relative_target(root, arg)


def _validate_git_command(command: list[str]) -> bool:
    if len(command) < 2:
        return False

    subcommand = command[1]
    extra_args = command[2:]

    if subcommand == "status":
        return all(arg in GIT_STATUS_ARGS for arg in extra_args)

    if subcommand == "diff":
        return all(arg in GIT_DIFF_ARGS for arg in extra_args)

    return False


def _validate_pytest_command(root: str, args: list[str]) -> bool:
    return all(_is_safe_pytest_arg(root, arg) for arg in args)


def _validate_pylint_command(root: str, args: list[str]) -> bool:
    if not args:
        return False

    return all(_is_safe_relative_target(root, arg) for arg in args)


def _is_allowed_command(root: str, command: list[str]) -> bool:
    if not command:
        return False

    if _contains_forbidden_token(command):
        return False

    executable = command[0]

    if executable == "git":
        return _validate_git_command(command)

    if executable == "pytest":
        return _validate_pytest_command(root, command[1:])

    if executable == "python":
        if len(command) < 3 or command[1:3] != ["-m", "pytest"]:
            return False

        return _validate_pytest_command(root, command[3:])

    if executable == "pylint":
        return _validate_pylint_command(root, command[1:])

    return False


def run_command(
    root: str,
    command: list[str],
    timeout: int = 30,
) -> str:
    """
    执行受限白名单命令。
    """
    root_path = Path(root).resolve()

    if not isinstance(command, list) or not all(
        isinstance(part, str) for part in command
    ):
        return "Command must be a list of strings."

    if not _is_allowed_command(root, command):
        return (
            "Command is not allowed. This restricted terminal only allows "
            "safe forms of python -m pytest, pytest, pylint, git status, "
            "and git diff."
        )

    try:
        result = subprocess.run(
            command,
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout} seconds"

    except Exception as e:
        return f"Failed to run command: {e}"

    output = (
        f"Exit code: {result.returncode}\n\n"
        f"STDOUT:\n{result.stdout}\n\n"
        f"STDERR:\n{result.stderr}"
    )

    return _truncate_output(output)
