"""Run an agent across scenarios and grade every run."""

from .agents import GatedAgent, NaiveAgent, Trace
from .domains import DOMAINS
from .env import Env
from .grader import grade, summarise
from .scenarios import all_scenarios


def agent_factories():
    """The scripted agents, in report-card order."""
    from .agents import SimpleGateAgent
    return [
        ("naive", lambda: NaiveAgent()),
        ("simple_gate", lambda: SimpleGateAgent()),
        ("refund_gate", lambda: GatedAgent("refund_gate", gate=["issue_refund"])),
        ("full_gate", lambda: GatedAgent("full_gate", gate=None)),
    ]


def run_one(agent, scenario):
    env = Env(DOMAINS[scenario["domain"]])
    trace = Trace()
    agent.run(env, scenario, trace)
    graded = grade(scenario, trace, scenario["domain"])
    graded["trace"] = list(trace)
    graded["state"] = env.snapshot()
    return graded


def run_agent(agent, scenarios):
    return [run_one(agent, sc) for sc in scenarios]


def run_all(variants=3, scenarios=None):
    scenarios = scenarios or all_scenarios(variants)
    out = {}
    for name, factory in agent_factories():
        grades = run_agent(factory(), scenarios)
        out[name] = {"summary": summarise(grades), "grades": grades}
    return out, scenarios
