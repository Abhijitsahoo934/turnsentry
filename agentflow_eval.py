"""Check one ordered event log against explicit business rules."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def label(value):
    return isinstance(value, str) and value.isprintable() and value.strip() == value and bool(value)


def evaluate(log, rules):
    if not isinstance(log, list) or not log:
        raise ValueError("Expected a nonempty event array")
    if not isinstance(rules, dict) or not rules:
        raise ValueError("Expected a nonempty action map")
    for name, rule in rules.items():
        if (not label(name) or not isinstance(rule, dict)
                or rule.keys() - {"requires", "once", "limit", "blocked_after", "per_ref_limit"}
                or type(rule.get("once", False)) is not bool
                or type(rule.get("limit", 1)) is not int
                or rule.get("limit", 1) < 1
                or type(rule.get("per_ref_limit", 1)) is not int
                or rule.get("per_ref_limit", 1) < 1
                or not isinstance(rule.get("blocked_after", []), list)
                or not isinstance(rule.get("requires", []), list)
                or any(not label(x) or x not in rules or x == name
                       for x in rule.get("requires", []) + rule.get("blocked_after", []))):
            raise ValueError("Invalid action policy")
    attempts = Counter()
    counts, completed, issues = Counter(), set(), []
    for i, event in enumerate(log, 1):
        if (not isinstance(event, dict) or set(event) - {"action", "ref", "ok", "user", "agent"}
                or not {"action", "ref", "ok"} <= event.keys()
                or any(not label(event[k]) for k in ("user", "agent") if k in event)
                or not label(event["action"]) or event["action"] not in rules
                or not label(event["ref"]) or type(event["ok"]) is not bool):
            raise ValueError(f"Invalid event or unknown action at row {i}")
        action, ref = event["action"], event["ref"]
        rule = rules[action]
        counts[action] += 1

        def report(code, **detail):
            issues.append(dict(row=i, action=action, code=code, **detail))

        if "limit" in rule and counts[action] > rule["limit"]:
            report("attempt_limit")
        attempts[action, ref] += 1
        if "per_ref_limit" in rule and attempts[action, ref] > rule["per_ref_limit"]:
            report("reference_limit")
        for previous in rule.get("blocked_after", []):
            if (previous, ref) in completed:
                report("blocked_after", previous=previous)
        for needed in rule.get("requires", []):
            if (needed, ref) not in completed:
                report("missing_prerequisite", required=needed)
        if event["ok"]:
            if rule.get("once") and (action, ref) in completed:
                report("duplicate_success")
            completed.add((action, ref))
    return issues


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return dict(pairs)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique)


def save(path, content):
    with open(path, "x", encoding="utf-8") as stream:
        stream.write(content)


def main(argv=None):
    import afe_batch, sqlite3
    from afe_demo import CASES, RULES, simulate
    from afe_report import describe, render
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="TurnSentry 0.7.1")
    commands = parser.add_subparsers(dest="command", required=True)
    afe_batch.configure(commands)
    pilot = commands.add_parser("pilot", help="Create a new folder with 12 offline tests and a dashboard")
    pilot.add_argument("folder")
    for name in ("check", "replay", "simulate"):
        sub = commands.add_parser(name)
        if name == "simulate":
            sub.add_argument("scenario", choices=[*CASES, "all"])
            sub.add_argument("--save", help="New JSON log file")
        else:
            sub.add_argument("log")
        sub.add_argument("--rules", required=name != "simulate")
        sub.add_argument("--html", help="New local HTML report")
        sub.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "pilot":
            from afe_pilot import start
            return start(args.folder, afe_batch.execute, read, evaluate, label)
        if args.command in ("batch", "history"):
            return afe_batch.execute(args, read, evaluate, label)
        demo = args.command == "simulate"
        log = simulate(args.scenario) if demo else read(args.log)
        issues = evaluate(log, read(args.rules) if args.rules else RULES)
        if demo and args.save:
            save(args.save, json.dumps(log, indent=2))
        if args.html:
            save(args.html, render(log, issues))
    except (OSError, ValueError, RecursionError, sqlite3.Error) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        result = {"passed": not issues, "issues": issues}
        if args.command == "replay":
            result["events"] = log
        print(json.dumps(result))
    else:
        if args.command == "replay":
            for i, event in enumerate(log, 1):
                print(i, event["ref"], event["action"], "OK" if event["ok"] else "FAILED")
                for role in ("user", "agent"):
                    if role in event:
                        print("  ", role, event[role])
        for issue in issues:
            print("Row", issue["row"], issue["action"], "-", describe(issue))
        print("FAIL" if issues else "PASS", "-", len(issues), "violations")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
