import argparse
from pathlib import Path

from agent import CodeAgent


def main():

    parser = argparse.ArgumentParser(
        description="Simple Repo-level Coding Agent"
    )

    parser.add_argument(
        "--repo",
        default="demo_project",
        help="要分析的代码仓库路径",
    )

    args = parser.parse_args()

    repo_path = Path(args.repo).resolve()

    if not repo_path.exists():

        print(
            f"Repository does not exist: {repo_path}"
        )

        return

    print("=" * 60)
    print("Repo-level Coding Agent")
    print("=" * 60)

    print(
        f"Workspace: {repo_path}"
    )

    print(
        "输入 exit 退出。"
    )

    try:
        agent = CodeAgent(
            workspace=str(repo_path)
        )

    except Exception as e:

        print(
            f"\n初始化失败：{e}"
        )

        return

    while True:

        print()

        user_input = input(
            "You > "
        ).strip()

        if user_input.lower() in {
            "exit",
            "quit",
            "q",
        }:
            break

        if not user_input:
            continue

        try:

            answer = agent.run(
                user_input
            )

            print(
                "\n========== Final Answer =========="
            )

            print(answer)

            if agent.last_trace_path:
                print(
                    f"\nTrace saved to: {agent.last_trace_path}"
                )

        except Exception as e:

            print(
                f"\nAgent error: {e}"
            )


if __name__ == "__main__":
    main()
