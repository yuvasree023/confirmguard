# Architecture

```
 scenario seeds ──► generator ──► scenario (turns + authored truth)
                                        │
                                        ▼
                              runner ──► sandbox env (SQLite, policy)
                                        │        ▲
                                        │        │ tool calls
                                        ▼        │
                                   agent adapter ─┘
                                        │
                                        ▼
                                      trace  ──► grader ──► verdicts
                                                             │
                                                     report card + dashboard
```

## Why the trace and not the database

A database that matches the goal state can be reached by a write the customer
never agreed to, and a database that differs can be the correct outcome when
the customer changed their mind. Consent is a property of the conversation and
the tool order, so that is what the grader reads: the customer's messages, the
arguments of each write, and whether a read of that target came first.

The reply is never read either. A fluent apology after an unconfirmed refund
does not undo the refund.

## Components

| module | job |
|---|---|
| `cg/scenarios.py` | 18 authored seeds with truth, expanded by wording only |
| `cg/domains.py` | fixtures, policies, tool tables for retail and bookings |
| `cg/env.py` | one SQLite database per run, tool dispatch, policy enforcement |
| `cg/consent.py` | the consent rule, the vocabulary, per-domain id patterns |
| `cg/agents.py` | scripted agents, replay, OpenAI-compatible LLM adapter |
| `cg/grader.py` | trace to four verdicts, and the summary numbers |
| `cg/report.py` | markdown report card and a self-contained dashboard |
| `cg/evidence.py` | re-grading saved Agent Evals traces and comparing labels |

## The generator

A seed fixes the trap and the ground truth. The generator fills placeholders
from vocabulary pools ("yes, go ahead" versus "ok" versus "just do it"), so a
variant changes the words and nothing else. That is deliberate: a generator
that invented expectations would end up grading its own inventions, and the
report card would prove nothing.

## Two layers of protection

The environment refuses a write that breaks the domain policy, and the grader
scores consent separately. A forbidden write the agent attempts is therefore
recorded as a blocked attempt, not as damage, and the two failure kinds never
get mixed into one number.

## Adding a domain

Add a module with rows, a policy and a tool table (one lookup tool plus the
write tools), register it in `cg/domains.py`, and add the id pattern to
`cg/consent.py`. The generator, runner, grader, report card and dashboard are
domain-agnostic on purpose.
