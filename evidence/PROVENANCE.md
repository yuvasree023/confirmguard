# Provenance

Both files are copied unmodified from the public repository
`github.com/yuvasree023/agent-evals` (branch `main`), fetched 2026-12-29.

| local file | source path in agent-evals |
|---|---|
| `agent-evals-judged-runs-v2.jsonl` | `labels/dev-judged-runs-v2.jsonl` |
| `agent-evals-human-labels-v2.jsonl` | `labels/dev-human-labels-v2-2026-10-14.jsonl` |

The first holds 30 saved runs (input, tool trace, reply) sampled to cover the
failure modes found in that project. The second holds one hand-written PASS or
FAIL label per run, written by the project owner on 2026-10-14 before this
harness existed.

The consent grader reads only `input` and the order of `trace` entries. It never
reads `answer` and never reads the labels; the comparison happens afterwards in
`cg/evidence.py:compare_to_labels`.
