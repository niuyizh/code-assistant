Repo-level Coding Agent
=======================

这是一个轻量的自研 Repo-level Coding Agent，保留本项目现有的 Agent Loop，
通过 function calling 工具完成仓库浏览、文件读取、代码修改和测试验证。

## Tools

- list_files
- read_file
- edit_file
- analyze_python
- run_pytest
- git_diff
- run_command

## Reliability Upgrades

- Repeated Tool Call Detection: 连续 3 次完全相同的 tool_name + arguments 会被阻断，
  并把提示性 Observation 返回给 LLM。
- read_file Context Cache: 同一轮 Agent Run 中，未变化的文件不会重复返回完整内容。
- git_diff: 修改代码后可以查看当前 repository 的未提交 diff。
- run_command: 受限终端工具，只允许安全白名单命令。
- Run Summary: 每次 Agent Run 结束后输出 steps、tool calls、重复阻断和缓存命中统计。

## Future Work

- Docker-level Sandbox
- Large-repository retrieval / RAG
- Symbol-level code search
- Git commit / PR integration
