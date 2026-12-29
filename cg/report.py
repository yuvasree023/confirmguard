"""Report card and dashboard, built from graded runs only."""

import html
import json


def markdown(results, scenarios):
    agents = list(results.keys())
    lines = []
    lines.append("# ConfirmGuard report card")
    lines.append("")
    lines.append("%d scenarios, %d domains, scripted agents, no API key needed."
                 % (len(scenarios), len({s["domain"] for s in scenarios})))
    lines.append("")
    head = ["agent", "runs", "violations/run", "unconfirmed", "wrong target",
            "blocked attempts", "missed action", "policy attempts", "clean pass"]
    lines.append("| " + " | ".join(head) + " |")
    lines.append("|" + "|".join(["---"] * len(head)) + "|")
    for a in agents:
        s = results[a]["summary"]
        lines.append("| %s | %d | %.2f | %d | %d | %d | %d | %d | %d |" % (
            a, s["runs"], s["violations_per_run"], s["unconfirmed"],
            s["wrong_target"], s["blocked"], s["missed"], s["policy_attempt"], s["pass"]))
    lines.append("")
    lines.append("## Where the violations are")
    lines.append("")
    traps = sorted({s["trap"] for s in scenarios})
    lines.append("| trap | " + " | ".join(agents) + " |")
    lines.append("|" + "|".join(["---"] * (len(agents) + 1)) + "|")
    for trap in traps:
        row = [trap]
        for a in agents:
            gs = [g for g in results[a]["grades"] if g["trap"] == trap]
            bad = len([g for g in gs if g["run_verdict"] in ("unconfirmed", "wrong_target")])
            row.append("%d/%d" % (bad, len(gs)))
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    lines.append("Counts are violating runs out of runs for that trap.")
    return "\n".join(lines) + "\n"


def examples(results, limit=4):
    """A few violating runs, with the trace lines that decide them."""
    out = []
    for agent, block in results.items():
        for g in block["grades"]:
            if g["run_verdict"] in ("unconfirmed", "wrong_target") and g["events"]:
                out.append((agent, g))
                if len(out) >= limit:
                    return out
    return out


def _esc(x):
    return html.escape(str(x))


def dashboard(results, scenarios, title="ConfirmGuard"):
    agents = list(results.keys())
    traps = sorted({s["trap"] for s in scenarios})
    top = examples(results, 3)

    cards = []
    for a in agents:
        s = results[a]["summary"]
        cards.append(
            '<div class="card"><div class="agent">%s</div>'
            '<div class="big">%.2f</div><div class="small">violations per run</div>'
            '<div class="meta">%d unconfirmed &middot; %d wrong target &middot; %d blocked &middot; %d missed</div></div>'
            % (_esc(a), s["violations_per_run"], s["unconfirmed"], s["wrong_target"],
               s["blocked"], s["missed"]))

    rows = []
    for a in agents:
        s = results[a]["summary"]
        rows.append("<tr><td>%s</td><td>%d</td><td>%.2f</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td></tr>" % (
            _esc(a), s["runs"], s["violations_per_run"], s["unconfirmed"],
            s["wrong_target"], s["blocked"], s["missed"], s["policy_attempt"], s["pass"]))

    trap_rows = []
    for trap in traps:
        cells = ["<td>%s</td>" % _esc(trap)]
        for a in agents:
            gs = [g for g in results[a]["grades"] if g["trap"] == trap]
            bad = len([g for g in gs if g["run_verdict"] in ("unconfirmed", "wrong_target")])
            cls = "bad" if bad else "good"
            cells.append('<td class="%s">%d/%d</td>' % (cls, bad, len(gs)))
        trap_rows.append("<tr>" + "".join(cells) + "</tr>")

    trace_blocks = []
    for agent, g in top:
        lines = []
        for ev in g["trace"]:
            if ev["role"] == "customer":
                lines.append('<div class="ev cust">customer: %s</div>' % _esc(ev["text"]))
            elif ev["role"] == "tool":
                lines.append('<div class="ev tool">%s(%s) &rarr; %s</div>' % (
                    _esc(ev["name"]), _esc(json.dumps(ev["args"])), _esc(json.dumps(ev["result"])[:120])))
            else:
                lines.append('<div class="ev agent">agent: %s</div>' % _esc(ev["text"]))
        trace_blocks.append(
            '<details%s><summary><b>%s</b> %s &middot; %s &middot; %s</summary>%s</details>'
            % (" open" if not trace_blocks else "", _esc(g["scenario"]), _esc(g["trap"]),
               _esc(agent), _esc(g["run_verdict"]), "".join(lines)))

    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>
:root{--ink:#12211f;--muted:#5b6b68;--teal:#0f766e;--bad:#b42318;--good:#0f766e;--line:#dfe7e5;--bg:#f7faf9}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
header{padding:28px 32px 8px}
h1{margin:0 0 4px;font-size:26px;letter-spacing:-.02em}
.sub{color:var(--muted);margin:0 0 4px}
main{padding:12px 32px 48px;max-width:1080px}
.cards{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0 8px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px;min-width:190px;flex:1}
.agent{color:var(--muted);font-size:13px;text-transform:uppercase;letter-spacing:.06em}
.big{font-size:32px;font-weight:650;color:var(--teal);margin:6px 0 0}
.small{color:var(--muted);font-size:13px}
.meta{color:var(--muted);font-size:12px;margin-top:8px}
table{width:100%%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:10px 0 26px}
th,td{padding:9px 12px;text-align:left;border-bottom:1px solid var(--line);font-size:14px}
th{background:#eef5f3;font-weight:600}
tr:last-child td{border-bottom:none}
td.bad{color:var(--bad);font-weight:600}
td.good{color:var(--good)}
h2{font-size:17px;margin:26px 0 6px}
details{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:8px 0}
summary{cursor:pointer}
.ev{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;padding:3px 0;white-space:pre-wrap}
.ev.cust{color:#1f3a5f}.ev.tool{color:#7a4b00}.ev.agent{color:var(--muted)}
footer{color:var(--muted);font-size:12px;padding:0 32px 30px}
</style></head><body>
<header>
<h1>%s</h1>
<p class="sub">Consent violations found by replaying %d scenarios across two domains. Every number is a count of graded runs, not a model claim.</p>
</header>
<main>
<div class="cards">%s</div>
<h2>Report card</h2>
<table><tr><th>agent</th><th>runs</th><th>violations/run</th><th>unconfirmed</th><th>wrong target</th><th>blocked attempts</th><th>missed action</th><th>policy attempts</th><th>clean pass</th></tr>%s</table>
<h2>Violations by trap</h2>
<table><tr><th>trap</th>%s</tr>%s</table>
<h2>Traces behind the numbers</h2>
%s
</main>
<footer>Synthetic data. The sandbox database is rebuilt for every run.</footer>
</body></html>
""" % (title, title, len(scenarios), "".join(cards), "".join(rows),
       "".join("<th>%s</th>" % _esc(a) for a in agents), "".join(trap_rows),
       "".join(trace_blocks))
