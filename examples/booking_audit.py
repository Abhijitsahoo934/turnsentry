"""SQLite booking audit. Run from the repository root with python -m examples.booking_audit."""
import sqlite3
import sys
from contextlib import closing

from turnsentry import evaluate


def audit(db):
    """Read one ordered execution. Keep the same reference across retries."""
    events = []
    for action, ref, result in db.execute(
        "SELECT operation, booking_ref, result FROM audit_log ORDER BY sequence"
    ):
        if action not in ("pay", "reserve") or result not in ("success", "failed"):
            raise ValueError("Unknown operation or result")
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError("Missing booking reference")
        events.append({"action": action, "ref": ref, "ok": result == "success"})
    if not events:
        raise ValueError("No audit rows")
    return evaluate(events, {"pay": {}, "reserve": {"once": True, "requires": ["pay"]}})


def fixture(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE audit_log(sequence INTEGER PRIMARY KEY, "
                   "operation TEXT, booking_ref TEXT, result TEXT)")
        db.executemany("INSERT INTO audit_log VALUES (?, ?, ?, ?)", rows)
        return audit(db)


def main():
    if sys.argv[1:] not in ([], ["--duplicate"]):
        print("Usage: python -m examples.booking_audit [--duplicate]", file=sys.stderr)
        return 2
    first = "success" if "--duplicate" in sys.argv else "failed"
    rows = [(1, "pay", "B7", "success"), (2, "reserve", "B7", first),
            (3, "reserve", "B7", "success")]
    findings = fixture(rows)
    for row in rows:
        print(*row)
    for item in findings:
        print("FAIL", item["code"], "at row", item["row"])
    if not findings:
        print("PASS")
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
