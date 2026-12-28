"""Offline suites, reproducible comparisons and local aggregate history."""
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
import sqlite3
from contextlib import closing

from afe_usage import estimate, money


def configure(commands):
    for name in ("batch", "history"):
        sub = commands.add_parser(name)
        sub.add_argument("--db", help="SQLite history path")
        sub.add_argument("--json", action="store_true")
        if name == "batch":
            sub.add_argument("suite")
            sub.add_argument("--dashboard", help="New standalone HTML overview")
            sub.add_argument("--baseline", type=int)
            sub.add_argument("--max-usd", type=money)


def compare(old, rows):
    before = {row["id"]: row for row in old}
    changes = []
    for row in rows:
        previous = before[row["id"]]
        if previous["match"] != row["match"]:
            changes.append({"id": row["id"], "change": "fixed" if row["match"] else "regressed"})
        elif previous["actual"] != row["actual"]:
            changes.append({"id": row["id"], "change": "changed"})
    return changes


def match_inputs(expect, findings, rules, label):
    """Keep legacy lists stable. Object lists opt into full finding comparison."""
    if not isinstance(expect, list):
        raise ValueError("expect must be a list")
    if all(label(code) for code in expect):
        return sorted(expect), sorted(item["code"] for item in findings)

    details = {"missing_prerequisite": "required", "blocked_after": "previous",
               "duplicate_success": None, "attempt_limit": None, "reference_limit": None}
    for item in expect:
        if not isinstance(item, dict):
            raise ValueError("Use either codes or complete finding objects per case")
        code = item.get("code")
        action = item.get("action")
        if (not label(code) or code not in details or not label(action)
                or action not in rules or type(item.get("row")) is not int or item["row"] < 1):
            raise ValueError("Invalid exact finding code, action or row")
        detail = details[code]
        fields = {"code", "action", "row"}
        if detail:
            fields.add(detail)
            if not label(item.get(detail)) or item[detail] not in rules:
                raise ValueError("Missing or unknown related action")
        if set(item) != fields:
            raise ValueError("Unexpected exact finding fields")

    def key(item):
        return item["row"], item["action"], item["code"], item.get("required", item.get("previous",""))
    return sorted(expect, key=key), sorted(findings, key=key)


def run(spec, evaluate, label):
    if not isinstance(spec, dict) or set(spec) != {"rules", "cases", "usd_per_million"}:
        raise ValueError("Expected rules, cases and usd_per_million")
    prices = spec["usd_per_million"]
    if not isinstance(prices, dict) or set(prices) != {"input", "output"}:
        raise ValueError("Expected input and output prices")
    rates = money(prices["input"]), money(prices["output"])
    cases = spec["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("Empty or invalid suite")
    expected = {}
    rows = []
    total = Decimal(0)
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"id","events","expect","usage"}:
            raise ValueError("Each case needs id, events, expect, usage")
        key = case["id"]
        if not label(key) or key in expected:
            raise ValueError("Case IDs must be unique nonempty labels")
        findings = evaluate(case["events"], spec["rules"])
        expected[key], actual = match_inputs(case["expect"], findings, spec["rules"], label)
        usage = case["usage"]
        if usage is None:
            inc = out = cost = total = None
        else:
            inc, out, cost = estimate(usage, rates)
            if total is not None:
                total += cost
        rows.append(dict(id=key, match=actual == expected[key], actual=actual,
                         expected=expected[key], input_tokens=inc, output_tokens=out,
                         usd=None if cost is None else format(cost, "f")))
    contract = json.dumps([spec["rules"], expected, prices], sort_keys=True)
    return dict(contract=hashlib.sha256(contract.encode()).hexdigest(), cases=rows,
                usd=None if total is None else format(total,"f"))


def execute(args, read, evaluate, label):
    if args.command == "history":
        if not args.db or not Path(args.db).is_file():
            raise ValueError("Supply an existing --db file")
        with closing(sqlite3.connect(Path(args.db).resolve().as_uri()+"?mode=ro", uri=True)) as db:
            items = [dict(id=i, utc=t, passed=bool(p), usd=u) for i,t,p,u in db.execute(
                "SELECT id,utc,passed,usd FROM afe_runs ORDER BY id DESC LIMIT 50")]
        print(json.dumps(items) if args.json else
              "\n".join(f"#{r['id']} {r['utc']} UTC | {r['passed']} | USD {r['usd']}" for r in items))
        return 0
    with localcontext() as ctx:
        ctx.prec = 48
        result = run(read(args.suite), evaluate, label)
        return finish(args, result)


def finish(args, result):
    if args.dashboard and (Path(args.dashboard).exists() or not Path(args.dashboard).parent.is_dir() or (args.db and Path(args.dashboard).resolve() == Path(args.db).resolve())):
        raise ValueError("Choose a new dashboard path in an existing directory, separate from the database")
    result.update(baseline=args.baseline, changes=[], delta_usd=None, gates=[],
                  max_usd=None if args.max_usd is None else str(args.max_usd))
    if not all(row["match"] for row in result["cases"]):
        result["gates"].append("unexpected_findings")
    if args.max_usd is not None:
        if result["usd"] is None:
            result["gates"].append("unknown_cost")
        elif Decimal(result["usd"]) > args.max_usd:
            result["gates"].append("over_budget")
    if args.baseline is not None and (not args.db or not Path(args.db).is_file()
                                      or not 0 < args.baseline < 2**63):
        raise ValueError("Baseline requires an existing database and positive run ID")
    result["passed"] = not result["gates"]
    if args.db:
        with closing(sqlite3.connect(args.db)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS afe_runs(
                id INTEGER PRIMARY KEY, utc TEXT DEFAULT CURRENT_TIMESTAMP,
                passed INTEGER, usd TEXT, summary TEXT)""")
            if args.baseline is not None:
                row = db.execute("SELECT summary FROM afe_runs WHERE id=?", (args.baseline,)).fetchone()
                if not row:
                    raise ValueError("Unknown baseline ID")
                old = json.loads(row[0])
                if old["contract"] != result["contract"]:
                    raise ValueError("Baseline has different rules, case IDs, expectations or rates")
                result["changes"] = compare(old["cases"], result["cases"])
                if old["usd"] is not None and result["usd"] is not None:
                    result["delta_usd"] = format(Decimal(result["usd"]) - Decimal(old["usd"]), "f")
            result["run_id"] = db.execute(
                "INSERT INTO afe_runs(passed,usd,summary) VALUES(?,?,?)",
                (result["passed"], result["usd"], json.dumps(result))).lastrowid
    if args.dashboard:
        from afe_dashboard import dashboard
        with open(args.dashboard, "x", encoding="utf-8") as stream:
            stream.write(dashboard(result))
    if args.json:
        print(json.dumps(result))
    else:
        for case in result["cases"]:
            print("MATCH" if case["match"] else "MISMATCH", case["id"],
                  "| expected", case["expected"], "| observed", case["actual"])
        print("Estimated USD", result["usd"] or "unknown")
        if args.baseline is not None:
            print("Changes", result["changes"], "| USD delta", result["delta_usd"])
        if args.db:
            print("Saved run", result["run_id"])
        print("PASS" if result["passed"] else "FAIL", *result["gates"])
    return int(not result["passed"])
