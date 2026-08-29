import ast
import json

from tools.file_tools import resolve_safe_path


def calculate_complexity(node: ast.AST) -> int:
    """
    粗略计算圈复杂度。

    基础复杂度为 1。
    每出现一个分支/循环，复杂度增加。
    """

    complexity = 1

    for child in ast.walk(node):

        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.While,
                ast.ExceptHandler,
                ast.IfExp,
            ),
        ):
            complexity += 1

        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)

    return complexity


def analyze_python(root: str, path: str) -> str:
    """
    使用 Python AST 分析一个 Python 文件。
    """

    target_path = resolve_safe_path(root, path)

    if not target_path.exists():
        return f"File does not exist: {path}"

    if target_path.suffix != ".py":
        return f"Only Python files are supported: {path}"

    try:
        code = target_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        tree = ast.parse(code)

    except SyntaxError as e:
        return json.dumps(
            {
                "syntax_error": {
                    "line": e.lineno,
                    "message": e.msg,
                }
            },
            ensure_ascii=False,
            indent=2,
        )

    functions = []
    classes = []

    for node in ast.walk(tree):

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ):

            end_line = getattr(node, "end_lineno", node.lineno)

            functions.append(
                {
                    "name": node.name,
                    "start_line": node.lineno,
                    "end_line": end_line,
                    "length": end_line - node.lineno + 1,
                    "cyclomatic_complexity": calculate_complexity(node),
                }
            )

        elif isinstance(node, ast.ClassDef):

            classes.append(
                {
                    "name": node.name,
                    "line": node.lineno,
                }
            )

    result = {
        "file": path,
        "functions": functions,
        "classes": classes,
    }

    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    )