"""Build the standalone pilot from actual Python evaluator results."""
import json
from pathlib import Path
from afe_pilot import PAIRS, RULES, events
from turnsentry import evaluate

ROOT = Path(__file__).resolve().parents[1]


def build():
    data = []
    for title, code, problem, fixed, bad, good in PAIRS:
        pair = []
        for trace, note, expected in [(bad, problem, [code]), (good, fixed, [])]:
            log = events(trace)
            issues = evaluate(log, RULES)
            if [i["code"] for i in issues] != expected:
                raise ValueError(title)
            pair.append(dict(log=log, issues=issues, note=note))
        data.append(dict(title=title, runs=pair))
    payload = json.dumps(data).replace("<",r"\u003c")
    return (ROOT/"site/template.html").read_text(encoding="utf-8").replace("__RUNS__",payload)


if __name__ == "__main__":
    (ROOT/"site/index.html").write_text(build(),encoding="utf-8")
