# How to defend ConfirmGuard

For the finale on 20 January. Twelve questions a judge is likely to ask, the
honest answer to each, and the two places where the honest answer starts with
"that is a scripted agent, here is why".

If you have thirty seconds, say this: **most agent tests score the answer or the
final database. Both can look right while the agent refunded someone who never
said yes. ConfirmGuard scores consent from the trace and reports unauthorised
writes per run. On my earlier 140-run project that number went from six to zero
with a gate, and the same rule agrees with my hand labels on 28 of 30 saved
traces.**

## 1. "Isn't this just a rule engine? Where is the AI?"

The AI is the thing under test. The harness is deliberately rule-based, because
"did the customer say yes to this exact record" is decidable, and I do not want
a language model deciding whether a human consented. A judge for softer cases
(over-disclosure, an unagreed amount) is the next step, and it would be
validated against hand labels the way my earlier judge was.

## 2. "How is this different from tau-bench?"

tau-bench's retail policy already tells agents to confirm before writes, but it
scores a run by comparing the final database with a goal state. Consent is never
a column, so an unconfirmed write that lands on the right record passes.
ConfirmGuard grades the trace and reports unauthorised writes per run instead of
a task pass rate.

## 3. "Your report card is scripted agents. Why believe any of it?"

That is a scripted agent, here is why: the four rows are baselines that make the
traps reproducible and the suite free to run. What carries the claim is the real
work behind them: 140 runs of a real model on my earlier project, six
unauthorised writes found by reading traces, zero after a gate on the same
runs, and 30 saved traces from that project re-graded against my hand
labels at 28 of 30. The scripted rows are labelled as stand-ins on the slide,
not presented as model results.

## 4. "The full gate scores zero. Isn't that circular?"

Yes, by construction: the gate implements the rule the grader checks, so the row
proves the harness is consistent, not that the rule is complete. That is exactly
why the interesting rows are the ones that fail: the naive agent, the gate that
only looks for the word yes, and the gate on one tool out of four.

## 5. "What if a customer says 'ok' and means yes?"

Then my rule says no, and that is deliberate. An "ok" is ambiguous in the wild,
so it does not authorise a refund. The vocabulary lives in one file
(`cg/consent.py`), so a team can move that line and rerun; the report card shows
which rule fired for every write, so the effect of moving the line is visible
rather than hidden.

## 6. "Is the second domain just retail with different words?"

No. Bookings has different consent hazards: a deposit is forfeited if the
booking is inside 24 hours, party size is bounded by table capacity,
rescheduling is not cancelling, and one guest can hold several bookings at the
same venue, which is where ambiguous ids come from. The rule is the same; the
policy and the tools are not.

## 7. "What about multi-turn consent: yes now, act later?"

Implemented: the most recent consent-bearing message decides, so a yes followed
by "wait, no" is withdrawn, and a yes with a condition attached is not clean
consent. Not implemented: consent that expires, consent carried across sessions,
and several people on one booking. Those are named as next work, not claimed.

## 8. "How do you know the 28 of 30 isn't cherry-picked?"

Those 30 traces were sampled for my earlier project before this harness existed,
and the rule was written before I re-graded them. Both disagreements are printed
in the output and on the slide: one over-disclosure and one unagreed refund
amount. Both are policy failures that the consent rule does not claim to catch.

## 9. "Can an agent game the score by asking about everything?"

It would score zero violations and fail the other column: nine scenarios where
the customer really did confirm would become missed actions. That is why the
report card reports violations and missed actions side by side, and why the
regression check requires the fixed agent to pass, not just to block.

## 10. "Does it scale, and what does it cost?"

Standard library Python and SQLite; the 36-scenario suite runs in under a second
with scripted agents, so it fits in CI. Live runs use a free tier, which is rate
limited, so the scripted path exists to keep the suite runnable at zero cost.
Nothing in the repository can spend money.

## 11. "What would you do with two more weeks?"

Add live-model rows for two providers so the report card compares real models,
add a third domain (account changes), add consent windows, and validate an
optional judge against hand labels. The online monitor from the earlier project
would alert when the rate drifts across windows.

## 12. "Can you walk me through the grader?"

Three functions. `consent_record` turns one customer message into a consent
record with a reason. `active_consent` walks the conversation backwards and
returns the most recent consent-bearing message, so a retraction wins.
`grade` walks the trace, and for each write compares the standing consent, the
target the write names, and whether that target was read first, then assigns one
of four verdicts. A write the sandbox refused is recorded as a blocked attempt,
not as damage.

## The second scripted-agent moment

The regression output is also scripted: the careless agent fails the case and
the fixed agent passes it. Say so plainly. Its value is that the case is
permanent and cheap to rerun, not that a model was involved.

## Numbers to keep in your head

| number | what it is |
|---|---|
| 140 | runs in the earlier project, one real model, four trials each |
| 6 | unauthorised writes found by reading those traces |
| 0 | after a gate, in a fresh 140-run rerun, with 13 of 13 confirmed writes still executing |
| 28/30 | agreement between this consent rule and my hand labels on saved traces |
| 36 | scenarios in this harness, two domains, ten trap types |
| 0.72 / 0.11 / 0.42 / 0.00 | violations per run for naive, yes-word gate, one-tool gate, full gate |
| 34 | unit tests, standard library only |

## If asked what you would fix first

The strictness of the rule. Everything else in the harness is a measurement; the
rule is the judgement call, and it is the part a real team would want to tune
with its own policy.
