# TurnSentry

**Offline regression tests for AI agents that perform business actions.**

Find duplicate reservations, missing approvals and automated messages sent after a human takes over. TurnSentry checks ordered event logs against explicit rules. No API key, hosted account or runtime dependency is required.

## First run

[Try the live demo](https://abhijitsahoo934.github.io/turnsentry/) · [Report an issue](https://github.com/Abhijitsahoo934/turnsentry/issues)

Run `python -m turnsentry --version` to identify a 0.7.1 or newer installation. See [publishing](docs/PUBLISH.md) for the release process.

Download and extract the [v0.7.0 source](https://github.com/Abhijitsahoo934/turnsentry/archive/refs/tags/v0.7.0.zip) or clone the repository. The GitHub source archive omits wheelhouse. You can run the source directly.

Open [the interactive walkthrough](site/index.html) locally in a browser after extracting the ZIP. On GitHub, download the HTML before opening it. Select a workflow and compare a policy violation with a valid control. This preview uses precomputed results from the Python evaluator.

In the extracted folder, run the following with Python 3.10 or later.

```sh
python -m turnsentry pilot trial
```

Open **trial/results.html**. Expect 12 matches across booking, refunds, handoffs, marketing consent, inventory and shipping. Six traces contain intentional violations. The other six should have no findings. Each test passes when the observed codes match its expectation. No token data is recorded, so estimated cost is unknown.

## Try a regression

Edit trial/pilot.json. In booking-control, change the failed reservation's ok field from false to true. Leave the expected list empty. Recheck the suite.

```sh
python -m turnsentry batch trial/pilot.json --dashboard changed.html
```

Expect 11 matches and one failure. Inspect booking-control in changed.html. Use fresh filenames and a new pilot folder on repeat runs. TurnSentry never calls your actual booking service.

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

See [the launch runbook](docs/LAUNCH.md) for local verification. Run `python -m tools.release verify wheelhouse` from the release ZIP.

TurnSentry 0.7.0 is licensed under the [MIT License](LICENSE). See the [contribution guide](CONTRIBUTING.md), [pilot guide](docs/PILOT.md) and [release checklist](RELEASE.md).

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

The packaged offline ZIP includes a wheel for offline installation in a Python 3.10+ environment:

    python -m pip install --no-index wheelhouse/turnsentry-0.7.1-py3-none-any.whl
    agentflow-eval batch examples/baseline.json

The source-only CLI works without installation.
