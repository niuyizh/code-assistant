# Mini Bug-Fixing Dataset

The first dataset is a 10-task subset of
[QuixBugs](https://github.com/jkoppel/QuixBugs), pinned to commit
`4257f44b0ff1181dedaedee6a447e133219fcebf`.

QuixBugs is a good fit for this educational Agent because its Python programs
contain small defects and have executable pytest suites. Each generated task is
an isolated workspace containing only one buggy program, its tests, test data,
metadata, and the upstream MIT license. Correct reference implementations are
intentionally excluded to prevent answer leakage.

The selected programs are:

1. `gcd`
2. `get_factors`
3. `hanoi`
4. `is_valid_parenthesization`
5. `max_sublist_sum`
6. `mergesort`
7. `next_palindrome`
8. `powerset`
9. `quicksort`
10. `to_base`

Baseline validation:

| Task | Buggy baseline | Upstream fix |
| --- | ---: | ---: |
| `gcd` | 5 failed, 1 passed | 6 passed |
| `get_factors` | 10 failed, 1 passed | 11 passed |
| `hanoi` | 7 failed, 1 passed | 8 passed |
| `is_valid_parenthesization` | 1 failed, 2 passed | 3 passed |
| `max_sublist_sum` | 4 failed, 2 passed | 6 passed |
| `mergesort` | 13 failed, 1 passed | 14 passed |
| `next_palindrome` | 1 failed, 4 passed | 5 passed |
| `powerset` | 4 failed, 1 passed | 5 passed |
| `quicksort` | 1 failed, 12 passed | 13 passed |
| `to_base` | 7 failed, 3 passed | 10 passed |

## Prepare

```bash
python datasets/prepare_quixbugs_mini.py
```

To prepare from an existing QuixBugs checkout at the pinned commit without
network access:

```bash
python datasets/prepare_quixbugs_mini.py --source /path/to/QuixBugs
```

The command creates `datasets/quixbugs_mini/tasks.jsonl` and ten directories
under `datasets/quixbugs_mini/workspaces/`.

## Run one task

First confirm that its buggy baseline fails:

```bash
python -m pytest -q datasets/quixbugs_mini/workspaces/gcd
```

Then run the Agent against an isolated workspace:

```bash
python main.py --repo datasets/quixbugs_mini/workspaces/gcd
```

Paste the English `task` field or Chinese `task_zh` field from that workspace's
`task.json` as the user request.
Use a fresh generated workspace for every evaluation run so earlier fixes do
not leak into later runs.

## Why not start with SWE-bench?

[SWE-bench Lite](https://www.swebench.com/lite) is a stronger real-world
follow-up benchmark, but each task requires restoring a specific repository
revision and reproducing project-specific dependencies and tests. It is better
suited to the next stage after the Agent has Docker-based isolation and a more
general shell tool.

## License and attribution

The generated task code and tests come from QuixBugs and retain its MIT license
inside every workspace. The preparation script and task metadata are original
parts of this project rather than files copied from QuixBugs.
