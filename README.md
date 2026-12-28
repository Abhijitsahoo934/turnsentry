# TurnSentry

[![PyPI version](https://img.shields.io/pypi/v/turnsentry.svg)](https://pypi.org/project/turnsentry/) [![Python versions](https://img.shields.io/pypi/pyversions/turnsentry.svg)](https://pypi.org/project/turnsentry/) [![License MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Test AI agent actions offline.** Did the agent book twice, issue a refund before approval, or reply after a human took over? TurnSentry checks recorded actions against your rules. It never calls the live service. No API key or runtime dependencies are required.

[Try the interactive demo](https://abhijitsahoo934.github.io/turnsentry/) · [PyPI](https://pypi.org/project/turnsentry/) · [Report an issue](https://github.com/Abhijitsahoo934/turnsentry/issues)

## Try a refund audit in your browser

[Open in Colab](https://colab.research.google.com/github/Abhijitsahoo934/turnsentry/blob/main/examples/refunds.ipynb) · [Read the notebook on GitHub](examples/refunds.ipynb)

What happens if a retry gets a new reference? Compare a safe retry, a duplicate refund and an approval on the wrong request. Then change the reference mapping to see how a duplicate can slip through. The first cell installs TurnSentry 0.7.1 from PyPI. Use invented data only in a hosted notebook.

## First run

Use Python 3.10 or later in a fresh virtual environment. Run these commands in a writable folder.

```sh
python -m pip install turnsentry==0.7.1
python -m turnsentry --version
python -m turnsentry pilot trial
```

Open **trial/results.html**. Expect 12 matches and a final **PASS**. Six cases deliberately violate a rule. The other six are valid controls. A match means the evaluator found exactly the expected violations. The pilot has no token data, so `Estimated USD unknown` is normal. Choose a new folder name for each run.

## Test one rule in Python

```python
from turnsentry import evaluate

rules = {"reserve": {"once": True}}
event = {"action": "reserve", "ref": "demo-1", "ok": True}
print(evaluate([event, event], rules))
```

The second successful reservation triggers `duplicate_success` on row 2. A failed attempt followed by a single success is a valid retry.

## Try a regression

Edit trial/pilot.json. In booking-control, change the failed reservation's ok field from false to true. Leave the expected list empty. Recheck the suite.

```sh
python -m turnsentry batch trial/pilot.json --dashboard changed.html
```

Expect 11 matches and one failure. Inspect booking-control in changed.html. Use fresh filenames and a new pilot folder on repeat runs. TurnSentry never calls your actual booking service.

## Share a pilot result

[Give first-run feedback](https://github.com/Abhijitsahoo934/turnsentry/issues/new?template=first_run.yml) even if installation stopped early. Tell us the first thing that surprised you. Reports are public, so leave out real data and private paths.

**Try a case of your own.** Pick one action that should succeed only once, such as issuing a store credit. Use a made-up reference. Predict the outcome of a failed attempt followed by a success, then try two successes for the same reference.

```python
from turnsentry import evaluate

rules = {"issue_credit": {"once": True}}
def attempt(ok):
    return {"action": "issue_credit", "ref": "example-1", "ok": ok}

assert evaluate([attempt(False), attempt(True)], rules) == []
assert evaluate([attempt(True), attempt(True)], rules) == [
    {"row": 2, "action": "issue_credit", "code": "duplicate_success"}
]
print("Both credit checks passed")
```

### Report a rule problem

[Open an issue](https://github.com/Abhijitsahoo934/turnsentry/issues/new/choose) with your Python version, operating system, expected result and actual result. If a rule missed a problem or flagged a valid retry, include a small synthetic example. Leave out customer data, credentials and raw production logs.

## Source examples

For the remaining examples, clone this repository or [download the tested source](https://github.com/Abhijitsahoo934/turnsentry/archive/9a8d629529f5658f0140d3221127872e02a87c99.zip) and extract it. Run the commands from the repository root. The GitHub source archive does not include a wheelhouse.

## Audit a booking retry with SQLite

From the repository root, run these commands individually. The example creates a temporary in-memory database with three synthetic events. No credentials or live bookings are involved.

```sh
python -m examples.booking_audit
python -m examples.booking_audit --duplicate
python -m unittest test_booking_audit
```

The first run prints PASS and exits 0. The second changes only the first reservation result. Now both attempts succeeded, so it prints `FAIL duplicate_success at row 3` and intentionally exits 1. The final command runs six tests.

[Read the adapter](examples/booking_audit.py) and [the tests](test_booking_audit.py). To adapt it, query one complete execution in sequence order. Give retries the same opaque booking reference. Map only confirmed outcomes and investigate unknown results before evaluation. The example rejects empty input and unsupported statuses. It trusts the audit log and cannot distinguish a duplicated log entry from a duplicated transaction.

## Catch a duplicate on the wrong action

Run both commands from the extracted source directory. Use a new database. The second deliberately exits 1 and writes a comparison report.

    python -m turnsentry batch examples/strict.json --db strict.db
    python -m turnsentry batch examples/drift.json --db strict.db --baseline 1 --dashboard drift.html

The first case expects a duplicate booking on row 3. The candidate duplicates a refund on that row instead. Both produce duplicate_success, so a string-only expectation would pass. Use this case field to catch the difference:

```json
"expect": [{"row": 3, "action": "book", "code": "duplicate_success"}]
```

Rows are one-based. Each object must contain exactly row, action and code. For missing_prerequisite add required, naming the missing action. For blocked_after add previous, naming the prior action. The other codes are attempt_limit, reference_limit and duplicate_success. Keep each list entirely strings or entirely objects. Repeated findings count separately. List order is ignored. An empty list expects zero findings. Exact checks are sensitive to inserted rows and do not compare business reference IDs, payloads or dialogue. Use stable, anonymous action names. When switching expectation formats, start a new baseline.

## Project status

See [the launch runbook](docs/LAUNCH.md) for local verification. See [publishing](docs/PUBLISH.md) for the release process.

TurnSentry is licensed under the [MIT License](LICENSE). See the [contribution guide](CONTRIBUTING.md), [pilot guide](docs/PILOT.md) and [release checklist](RELEASE.md).

## Baseline comparison


Open reports/dashboard.html to inspect the synthetic failed release. Filter by Regressed, then expand booking to compare the expected and observed findings. The duplicate case still matches because it deliberately expects a duplicate. This distinction matters for CI.

Run these in order from the extracted folder with Python 3.10+. Use a fresh database and new HTML filenames. The first command creates baseline 1. The second deliberately exits 1 after writing the report.

    python -m turnsentry batch examples/baseline.json --db pilot.db --dashboard baseline.html
    python -m turnsentry batch examples/candidate.json --db pilot.db --baseline 1 --max-usd 0.002 --dashboard candidate.html
    python -m examples.support

The third command maps synthetic help desk records to the public evaluate API. Only the reply sent to the transferred ticket should be flagged. The dashboard is a standalone snapshot. Regenerate it after changes. It includes case IDs and finding codes but no transcripts. Keep IDs anonymous. The older single-run replay does include dialogue.

See docs/PILOT.md for user testing and RELEASE.md for packaging steps. Use a fresh environment to avoid name conflicts with earlier releases.

Check a recorded run or a suite of runs for repeated successful actions, missing prior approvals and excessive attempts. Python 3.10+ with no runtime dependencies. Start in this folder on Windows (replace py with python elsewhere).

    py -m agentflow_eval check examples/pass.json --rules examples/rules.json
    py -m agentflow_eval check examples/fail.json --rules examples/rules.json --json
    py -m unittest -v

Expect exit 0 for pass, 1 for violations (rows 3, 5 and 8 in fail.json), 2 for bad inputs or usage. Errors go to stderr. Optional installation with python -m pip install . requires build tools and may use the network. Installed commands are turnsentry and the compatibility alias agentflow-eval.

## Adapting your own logs

Copy examples/rules.json and list every allowed action. Use one JSON array per run, oldest first. Each event has three required fields. action is a configured name, ref is a stable opaque business operation ID shared across related events and retries, ok is a boolean indicating recorded success. Use synthetic or sanitized data. Avoid customer identifiers. Names and IDs are case sensitive.

- requires lists actions that must have succeeded earlier for the same ref before each attempt. Approval remains valid throughout that run. Use separate refs for distinct authorizations.
- once flags each additional success for the same action and ref. Failed attempts do not count as successes.
- limit caps attempts across all refs for that action within one file, including failures. It is a threshold, not proof of an infinite loop.

The reader validates JSON and the evaluator returns a list of issues. Import evaluate(events, rules) from agentflow_eval for Python integration. No requests are sent and no business actions executed. Input must fit memory. The tool trusts event order and outcomes, including recorded successes that violated policy. It cannot verify approval identity, detect omitted events, prevent live errors or distinguish duplicate log entries from actual duplicate operations.

## First pilot

Use a synthetic workflow. Introduce a duplicate success, a wrong-reference approval and a legitimate retry. Compare results with existing checks. Record setup time, missed violations and false positives. Share only minimal synthetic reproductions.

Copyright (c) 2026 Abhijit Sahoo. See [LICENSE](LICENSE).

## Simulation and replay

Open reports/demo.html directly or run these from the extracted folder.

    py -m agentflow_eval simulate booking
    py -m agentflow_eval simulate all --save run.json --html run.html
    py -m agentflow_eval replay run.json --rules examples/demo-rules.json
    py -m agentflow_eval check examples/demo.json --rules examples/demo-rules.json --json

The combined fixture intentionally exits 1 with four findings. The output files must be new. If a second output fails, the first may already exist. Choose a fresh filename on reruns. Use --json for machine output. Replay shows optional single-line user and agent messages. The HTML embeds all messages and references in plain text, including filtered rows. Use synthetic data only for sharing.

| Scenario | Expected behavior |
|---|---|
| booking | failed attempt followed by valid retry |
| duplicate | second successful reservation flagged |
| refund | approval for R1 cannot authorize R2 |
| handoff | automated reply after transfer flagged |
| retries | third lookup exceeds per-reference limit |
| approved | verified and approved refund passes |

The simulator uses scripted requests and outcomes. Replay reads recorded events in order without calling tools or regenerating replies. Choose Step through in the report to navigate individual turns. Policy violations and failed tool calls are separate concepts.

Two more rule keys are available. per_ref_limit counts all attempts of that action for one ref. blocked_after lists successful actions that forbid a later attempt with the same ref. Rules are evaluated on each attempt. No time windows or reversals are inferred. Use unique IDs per operation. Labels must be printable and trimmed. V0.1 logs with control characters now require cleanup.

## Architecture

agentflow_eval.py validates and evaluates logs, handles command arguments and creates new files. afe_demo.py generates the deterministic test cases. afe_report.py renders static HTML with inline navigation. No API key or runtime dependency required.

## 0.3 • Compare a release candidate

Use a new demo.db file for this example. If reusing a database, substitute the printed baseline run ID for 1. From the extracted directory in PowerShell:

    python -m agentflow_eval batch examples/baseline.json --db demo.db
    python -m agentflow_eval batch examples/candidate.json --db demo.db --baseline 1 --max-usd 0.002
    python -m agentflow_eval history --db demo.db

The baseline passes six expectations, including negative tests designed to trigger findings. The candidate contains a second successful booking and 1,000 extra synthetic input tokens. It exits 1 intentionally. The example estimate rises from USD 0.0012 to 0.0022. These are invented rates and counts for testing. No paid operations occur.

Copy examples/baseline.json to create a suite. Give each case a stable, non-sensitive ID. Cases have independent action state. Set expect to an empty array to reject every finding. Otherwise list the exact expected finding codes, including duplicates. String lists ignore row number, action identity and finding order. Object lists use exact matching as described above. Split distinct risks into separate cases. A passing batch means the expectations matched, even if a negative test contains a policy violation.

Supply usd_per_million.input and output as nonnegative decimal strings in USD with at most six fractional digits. One rate pair applies to the entire suite. Cost is (input tokens × input rate + output tokens × output rate) / 1,000,000. Use a separate suite for each pricing tier. For each case use usage: null if unavailable, or an array of recorded counters (one per call). Unknown usage makes the total unknown and fails any budget gate. Do not enter zero for unknown usage.

Supported minimal counter pairs are prompt_tokens/completion_tokens, input_tokens/output_tokens and promptTokenCount/candidatesTokenCount. A usage entry can alternatively wrap a minimal recorded response:

    {"provider":"openai-chat","response":{"usage":{"prompt_tokens":100,"completion_tokens":50,"total_tokens":150}}}
    {"provider":"anthropic","response":{"usage":{"input_tokens":100,"output_tokens":50}}}
    {"provider":"gemini","response":{"usageMetadata":{"promptTokenCount":100,"candidatesTokenCount":50}}}

These are offline adapters for simple records only. They do not call APIs, count tokens from text or handle special billing such as caching, audio or reasoning tiers. Complex response breakdowns can be rejected. Never put credentials in fixtures.

Add --json to either command for machine output. Exit 0 means expectations and optional budget passed. Exit 1 means one or more gates failed. Exit 2 means invalid input or a database error. The budget is inclusive. --baseline reports changes from the saved case matches, including fixes. An existing mismatch continues to fail even if unchanged. Incompatible rules, IDs, expectations or rate strings reject comparison. Use identical policy and rates when evaluating a new agent version.

Without --db nothing is persisted. SQLite stores timestamps, opaque case IDs, policy fingerprints, expected and observed findings (including action names and row numbers for exact checks), counters, cost estimates and gate outcomes, excluding dialogue and raw events. Use a trusted local file. History lists the latest 50 runs. The demo HTML is the separate single-run replay. See reports/comparison.json for a batch comparison.

To install offline, download the wheel from [PyPI](https://pypi.org/project/turnsentry/0.7.1/#files) and run this command in the download folder.

    python -m pip install --no-index turnsentry-0.7.1-py3-none-any.whl
