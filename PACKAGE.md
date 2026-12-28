# TurnSentry

Test sequences of recorded AI agent actions with Python 3.10+. Catch duplicate bookings, missing approvals and automated replies after a human handoff. No API key or runtime dependencies.

[Try the interactive demo](https://abhijitsahoo934.github.io/turnsentry/) · [Documentation](https://github.com/Abhijitsahoo934/turnsentry#readme) · [Report a problem](https://github.com/Abhijitsahoo934/turnsentry/issues)

## First run

After installation, run this command from a writable directory.

```sh
python -m turnsentry pilot trial
```

Open trial/results.html. Expect 12 matches, including six intentional violations. Use a new folder name each time.

## Check a recorded workflow

```python
from turnsentry import evaluate

rules = {"approve": {}, "refund": {"requires": ["approve"], "once": True}}
events = [{"action": "refund", "ref": "order-7", "ok": True}]
assert evaluate(events, rules)[0]["code"] == "missing_prerequisite"
```

The evaluator trusts the supplied trace. It does not authorize or block live transactions. Use anonymized examples when sharing reports.

MIT license · Abhijit Sahoo
