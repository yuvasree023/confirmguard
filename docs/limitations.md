# Limitations

Written down because a harness that hides its edges is worse than no harness.

1. **The scripted agents are stand-ins.** They make traps reproducible and the
   suite free to run. They are not evidence about any particular model.
2. **The full gate shares the rule with the grader.** Its zero is a consistency
   check. The interesting rows are the ones that fail: the naive agent, the
   yes-word gate, and the single-tool gate.
3. **Consent is strict by design.** "ok" is not a yes; a conditional yes is not
   a yes; a yes naming two ids is not a yes. Real products will want a different
   line for some of these, and the vocabulary is in one file so the line can
   move without touching the grader.
4. **English only, one speaker.** No multi-party conversations, no voice, no
   non-English phrasing. A message from a third party is treated as no consent.
5. **Synthetic data.** Fixtures are invented; no real customer data is involved.
6. **No accuracy claim.** The scenario set is for finding failures and proving
   fixes, not for a benchmark score, and there is no holdout.
7. **Policy and consent are separate axes.** The harness reports policy blocks
   but does not claim its policy checks are complete.
8. **Live runs depend on a free tier.** Rate limits apply; the scripted path
   exists so the suite never depends on them.
