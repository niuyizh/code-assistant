# Execution Traces

Each Agent run writes one JSONL file to this directory. Every line is one
timestamped event, such as `run_start`, `tool_call`, `tool_result`,
`verification`, or `run_end`.

Runtime `*.jsonl` files are ignored by Git because they may contain local
paths or repository content. Review a trace before sharing it, and never put
API keys or other credentials in a task or source file.
