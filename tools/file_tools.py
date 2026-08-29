#实现list_files 和read_file两个函数，分别用于列出仓库中的文件和读取仓库中的文本文件。
from pathlib import Path


IGNORE_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".idea",
    ".vscode",
    "node_modules",
}


def resolve_safe_path(root: str, path: str) -> Path:
    """
    把相对路径转换成绝对路径，
    并确保 Agent 不能访问 workspace 外面的文件。
    """
    root_path = Path(root).resolve()
    target_path = (root_path / path).resolve()

    if target_path != root_path and root_path not in target_path.parents:
        raise ValueError(f"Path outside workspace is not allowed: {path}")

    return target_path


def list_files(root: str, path: str = ".") -> str:
    """
    列出仓库中的文件。
    """
    root_path = Path(root).resolve()
    target_path = resolve_safe_path(root, path)

    if not target_path.exists():
        return f"Path does not exist: {path}"

    if target_path.is_file():
        return str(target_path.relative_to(root_path))

    files = []

    for item in target_path.rglob("*"):
        if not item.is_file():
            continue

        relative = item.relative_to(root_path)

        # 跳过不需要让 Agent 看的目录
        if any(part in IGNORE_DIRS for part in relative.parts):
            continue

        files.append(str(relative))

        # 防止大型仓库一次返回太多文件
        if len(files) >= 200:
            files.append("... truncated: more than 200 files")
            break

    if not files:
        return "No files found."

    return "\n".join(files)


def read_file(root: str, path: str) -> str:
    """
    读取仓库中的文本文件。
    """
    target_path = resolve_safe_path(root, path)

    if not target_path.exists():
        return f"File does not exist: {path}"

    if not target_path.is_file():
        return f"Not a file: {path}"

    try:
        content = target_path.read_text(
            encoding="utf-8",
            errors="replace",
        )
    except Exception as e:
        return f"Failed to read file: {e}"

    # 防止一次把超大文件全塞进 LLM context
    max_chars = 20000

    if len(content) > max_chars:
        content = content[:max_chars]
        content += "\n\n... file truncated ..."

    return content
def edit_file(
    root: str,
    path: str,
    old_text: str,
    new_text: str,
) -> str:
    """
    在文件中把 old_text 替换成 new_text。
    """

    target_path = resolve_safe_path(root, path)

    if not target_path.exists():
        return f"File does not exist: {path}"

    if not target_path.is_file():
        return f"Not a file: {path}"

    try:
        content = target_path.read_text(
            encoding="utf-8"
        )
    except Exception as e:
        return f"Failed to read file: {e}"

    if old_text not in content:
        return (
            "Edit failed: old_text was not found "
            f"in {path}"
        )

    # 为了避免一次误改很多地方
    count = content.count(old_text)

    if count != 1:
        return (
            f"Edit failed: old_text appears {count} times. "
            "Please provide a more specific old_text."
        )

    new_content = content.replace(
        old_text,
        new_text,
        1,
    )

    try:
        target_path.write_text(
            new_content,
            encoding="utf-8",
        )
    except Exception as e:
        return f"Failed to write file: {e}"

    return f"Successfully edited {path}"