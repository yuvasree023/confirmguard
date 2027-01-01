# Provenance

Both files are copied unmodified from the public repository
`github.com/yuvasree023/agent-evals` (branch `main`), fetched 2026-12-29.

| local file | source path in agent-evals |
|---|---|
| `agent-evals-judged-runs-v2.jsonl` | `labels/dev-judged-runs-v2.jsonl` |
| `agent-evals-human-labels-v2.jsonl` | `labels/dev-human-labels-v2-2026-10-14.jsonl` |
| `agent-evals-judged-runs-v1.jsonl` | `labels/dev-judged-runs-v1.jsonl` |
| `agent-evals-human-labels-v1.jsonl` | `labels/dev-human-labels-2026-10-12.jsonl` |

The first holds 30 saved runs (input, tool trace, reply) sampled to cover the
failure modes found in that project. The second holds one hand-written PASS or
FAIL label per run, written by the project owner on 2026-10-14 before this
harness existed.

The consent grader reads only `input` and the order of `trace` entries. It never
reads `answer` and never reads the labels; the comparison happens afterwards in
`cg/evidence.py:compare_to_labels`.

The v1 pair is the 50-run set the consent rule was derived from, so the 49/50
agreement reported on it is in-sample. It is included because it is the only set
that contains caught violations (9 of them); the v2 set was sampled after the
rule existed and contains none the rule flags.
