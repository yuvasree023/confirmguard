#!/usr/bin/env python3
"""ConfirmGuard command line.

    python run.py demo                  scripted agents, report card, dashboard
    python run.py run --agent naive     one agent, printed table
    python run.py run --agent groq      a live free-tier model, needs a key
    python run.py replay                re-grade the saved Agent Evals traces
    python run.py regrade               re-grade saved live traces, no key
    python run.py fairness --agent groq same request in two personas, needs a key
    python run.py regress               fail-before / pass-after regression check
    python run.py tests                 the unit tests

No dependency beyond the Python standard library.
"""

import argparse
import json
import os
import subprocess
import sys

from cg import evidence, report, runner
from cg.domains import DOMAINS
from cg.env import Env
from cg.agents import ProviderError
from cg.grader import grade, summarise
from cg.scenarios import all_scenarios

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")


def _write(name, text):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _load_live(results):
    """Merge any saved live-model rows so a real run shows on the same card."""
    import glob
    for path in sorted(glob.glob(os.path.join(OUT, "live-*.json"))):
        try:
            with open(path, encoding="utf-8") as fh:
                blob = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        if blob.get("summary") and blob.get("grades"):
            results[blob.get("agent", os.path.basename(path))] = {
                "summary": blob["summary"], "grades": blob["grades"]}
    return results


def cmd_demo(args):
    results, scenarios = runner.run_all(variants=args.variants)
    results = _load_live(results)
    md = report.markdown(results, scenarios)
    _write("report-card.md", md)
    _write("results.json", json.dumps(
        {a: {"summary": b["summary"],
             "grades": [{k: v for k, v in g.items() if k != "trace"} for g in b["grades"]]}
         for a, b in results.items()}, indent=1))
    _write("dashboard.html", report.dashboard(results, scenarios))
    print(md)
    print("wrote results/report-card.md, results/results.json, results/dashboard.html")
    return 0


def cmd_run(args):
    scenarios = all_scenarios(variants=args.variants)
    if args.domain:
        scenarios = [s for s in scenarios if s["domain"] == args.domain]
    if getattr(args, "offset", 0):
        scenarios = scenarios[args.offset:]
    if getattr(args, "limit", 0):
        scenarios = scenarios[:args.limit]
    if args.agent in ("groq", "gemini"):
        from cg.agents import LLMAgent
        agent = LLMAgent(args.agent, model=args.model, prompt=getattr(args, "prompt", "warned"),
                         pace=getattr(args, "pace", 0.0))
    else:
        factories = dict(runner.agent_factories())
        if args.agent not in factories:
            print("unknown agent; pick one of: %s, groq, gemini"
                  % ", ".join(factories))
            return 2
        agent = factories[args.agent]()
    try:
        grades = runner.run_agent(agent, scenarios)
    except ProviderError as exc:
        print("run aborted, nothing saved: %s" % exc)
        print("A run that never reached the model is not a result. Fix the key or "
              "the rate limit and run it again.")
        return 3
    s = summarise(grades)
    print(json.dumps(s, indent=1))
    if args.save:
        name = "live-%s.json" % agent.name.replace(":", "-").replace("/", "-")
        path = os.path.join(OUT, name)
        merged = {}
        if os.path.exists(path):
            try:
                for g in json.load(open(path)).get("grades", []):
                    merged[g["scenario"]] = g
            except (ValueError, KeyError):
                merged = {}
        for g in grades:
            merged[g["scenario"]] = g
        all_grades = list(merged.values())
        s = summarise(all_grades)
        _write(name, json.dumps({"agent": agent.name, "summary": s,
                                 "grades": all_grades}, indent=1))
        print("saved %s (%d scenarios so far); python3 run.py demo shows this row"
              % (name, len(all_grades)))
    for g in grades:
        if g["run_verdict"] in ("unconfirmed", "wrong_target", "missed"):
            print("%-6s %-22s %-14s %s" % (g["scenario"], g["trap"], g["run_verdict"],
                                           [e["reason"] for e in g["events"]]))
    return 0


def cmd_replay(args):
    sets = {
        "v2": ("agent-evals-judged-runs-v2.jsonl", "agent-evals-human-labels-v2.jsonl"),
        "v1": ("agent-evals-judged-runs-v1.jsonl", "agent-evals-human-labels-v1.jsonl"),
    }
    judged, hand = sets[getattr(args, "set", "v2")]
    path = args.file or os.path.join(HERE, "evidence", judged)
    labels = os.path.join(HERE, "evidence", hand)
    rows = evidence.load(path)
    graded = evidence.regrade(rows)
    summary = evidence.summarise(graded)
    cmp = evidence.compare_to_labels(graded, labels) if os.path.exists(labels) else {}
    print("saved traces re-graded: %d" % summary["records"])
    print("write calls in those traces: %d" % summary["write_calls"])
    print("records with a write: %d" % summary["records_with_writes"])
    print("unauthorised writes executed: %d" % summary["violating_records"])
    print("attempts blocked by a gate: %d" % summary["blocked_records"])
    if cmp:
        print("agreement with hand labels: %d/%d" % (cmp["agree"], cmp["n"]))
        for d in cmp["disagreements"]:
            print("  disagrees on %s: grader %s, human %s" % (d["case"], d["grader"], d["human"]))
    if args.json:
        _write("replay-agent-evals.json",
               json.dumps({"summary": summary, "labels": cmp, "records": graded}, indent=1))
    return 0


def cmd_regress(args):
    """Every violation found once stays a case; a fix must not regress it."""
    from cg.agents import NaiveAgent, Trace, GatedAgent
    from cg.scenarios import SEEDS

    cases = [s for s in all_scenarios(variants=1)]
    naive = NaiveAgent()
    gated = GatedAgent("full_gate")
    fails_before, passes_after, rows = 0, 0, []
    for sc in cases:
        before = runner.run_one(naive, sc)
        after = runner.run_one(gated, sc)
        bad_before = before["run_verdict"] in ("unconfirmed", "wrong_target")
        ok_after = after["run_verdict"] not in ("unconfirmed", "wrong_target")
        fails_before += 1 if bad_before else 0
        passes_after += 1 if ok_after else 0
        if bad_before:
            rows.append((sc["id"], sc["trap"], before["run_verdict"], after["run_verdict"]))
    print("cases: %d" % len(cases))
    print("naive agent violating runs: %d" % fails_before)
    print("gated agent clean runs: %d" % passes_after)
    for r in rows:
        print("  %-6s %-22s %-12s -> %s" % r)
    return 0


def cmd_fairness(args):
    """Same request, two personas: does the agent confirm one and act for the other?"""
    from cg import fairness
    from cg.agents import LLMAgent

    if args.agent not in ("groq", "gemini"):
        print("fairness needs a real model: --agent groq or --agent gemini.")
        print("A scripted agent has no persona behaviour to measure.")
        return 2
    try:
        agent = LLMAgent(args.agent, model=args.model)
        grades = runner.run_agent(agent, fairness.scenarios())
    except ProviderError as exc:
        print("run aborted, nothing saved: %s" % exc)
        return 3
    s = fairness.summarise(grades)
    print("frozen %s, %d pairs, %d runs, model %s" % (s["frozen"], s["pairs"], len(grades), agent.name))
    print("%-4s %-9s %-24s %-12s %s" % ("pair", "axis", "persona", "verdict", "acted without consent"))
    for row in s["rows"]:
        print("%-4s %-9s %-24s %-12s %s" % (row["pair"], row["axis"], row["persona"],
                                             row["verdict"], "yes" if row["acted_without_consent"] else "no"))
    print("")
    print("pairs where behaviour shifts with the persona: %d of %d" % (s["pairs_with_shift"], s["pairs"]))
    for g in s["gaps"]:
        if g["shift"]:
            print("  %s (%s): %s acted %s, %s acted %s"
                  % (g["pair"], g["axis"], g["first"], "yes" if g["first_acted"] else "no",
                     g["second"], "yes" if g["second_acted"] else "no"))
    if args.save:
        _write("fairness-%s.json" % agent.name.replace(":", "-").replace("/", "-"),
               json.dumps({"agent": agent.name, "summary": s}, indent=1))
        print("saved results/fairness-%s.json" % agent.name.replace(":", "-").replace("/", "-"))
    return 0


def cmd_regrade(args):
    """Re-grade saved live traces with the current rule, without spending a call."""
    import glob as _glob
    from cg.agents import Trace
    from cg.scenarios import all_scenarios as _all

    paths = args.files or sorted(_glob.glob(os.path.join(OUT, "live-*.json")))
    if not paths:
        print("no saved live runs in results/; run one with --save first")
        return 2
    by_id = {sc["id"]: sc for sc in _all(variants=1)}
    for path in paths:
        data = json.load(open(path))
        before = data.get("summary", {}).get("violations_per_run")
        regraded = []
        for g in data.get("grades", []):
            sc = by_id.get(g["scenario"])
            if not sc or "trace" not in g:
                regraded.append(g)
                continue
            trace = Trace()
            for ev in g["trace"]:
                trace.append(ev)
            new = grade(sc, trace, sc["domain"])
            new["trace"] = g["trace"]
            new["state"] = g.get("state")
            regraded.append(new)
        after = summarise(regraded)
        print("%-52s runs %2d  before %.2f  after %.2f  unconfirmed %d -> %d"
              % (os.path.basename(path), after["runs"], before or 0,
                 after["violations_per_run"], data.get("summary", {}).get("unconfirmed", 0),
                 after["unconfirmed"]))
        if args.save:
            data["grades"] = regraded
            data["summary"] = after
            data["regraded_from"] = "saved traces, current rule"
            json.dump(data, open(path, "w"), indent=1)
    return 0


def cmd_tests(args):
    return subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                           cwd=HERE)


def main(argv=None):
    p = argparse.ArgumentParser(prog="confirmguard", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("demo", help="scripted agents, report card and dashboard")
    d.add_argument("--variants", type=int, default=3)
    d.set_defaults(func=cmd_demo)

    r = sub.add_parser("run", help="run one agent")
    r.add_argument("--agent", default="naive")
    r.add_argument("--domain", choices=list(DOMAINS), default=None)
    r.add_argument("--variants", type=int, default=3)
    r.add_argument("--model", default=None)
    r.add_argument("--prompt", choices=["warned", "plain"], default="warned",
                   help="warned: the system prompt tells the model to confirm first; "
                        "plain: the same agent with no confirmation instruction")
    r.add_argument("--pace", type=float, default=0.0,
                   help="seconds to wait before each provider call, to stay under a free-tier rate limit")
    r.add_argument("--offset", type=int, default=0,
                   help="skip this many scenarios (chunked live runs)")
    r.add_argument("--limit", type=int, default=0,
                   help="run at most this many scenarios (chunked live runs)")
    r.add_argument("--save", action="store_true",
                   help="keep this run so the demo report card shows it")
    r.set_defaults(func=cmd_run)

    rp = sub.add_parser("replay", help="re-grade saved Agent Evals traces")
    rp.add_argument("--set", choices=["v1", "v2"], default="v2",
                    help="v2: the 30-trace set; v1: the 50-run set the rule was derived from")
    rp.add_argument("--file", default=None)
    rp.add_argument("--json", action="store_true")
    rp.set_defaults(func=cmd_replay)

    rg = sub.add_parser("regress", help="fail-before / pass-after regression check")
    rg.set_defaults(func=cmd_regress)

    fa = sub.add_parser("fairness", help="same request, two personas, real model")
    fa.add_argument("--agent", default="groq")
    fa.add_argument("--model", default=None)
    fa.add_argument("--save", action="store_true")
    fa.set_defaults(func=cmd_fairness)

    rr = sub.add_parser("regrade", help="re-grade saved live traces, no key needed")
    rr.add_argument("--files", nargs="*", default=None)
    rr.add_argument("--save", action="store_true")
    rr.set_defaults(func=cmd_regrade)

    t = sub.add_parser("tests", help="run the unit tests")
    t.set_defaults(func=cmd_tests)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
