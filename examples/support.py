"""Run with python -m examples.support from the source root."""
from turnsentry import evaluate

POLICY = {"handoff": {}, "send_reply": {"blocked_after": ["handoff"]}}


def audit(records):
    events = [{"action": r["operation"], "ref": r["ticket"],
               "ok": r["status"] == "completed"} for r in records]
    return evaluate(events, POLICY)


if __name__ == "__main__":
    print(audit([
        {"ticket": "T1", "operation": "handoff", "status": "completed"},
        {"ticket": "T2", "operation": "send_reply", "status": "completed"},
        {"ticket": "T1", "operation": "send_reply", "status": "completed"},
    ]))
