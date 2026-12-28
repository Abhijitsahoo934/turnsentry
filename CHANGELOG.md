# TurnSentry 0.7.1 • distribution preview

Adds a package-specific description, a version command, a wheel smoke test and a manually gated trusted publishing workflow.

# TurnSentry 0.7.0 • exact findings

Batch cases can now verify the action, row, code and related prerequisite or blocking action. String expectations keep their existing behavior. New fixtures demonstrate a wrong-action regression. Dashboard and history reflect structured findings.

# TurnSentry 0.6.0 • pilot

This build supports independent trials. It adds package integrity checks, a separate static site export, a manual release rehearsal for GitHub Actions and explicit packaging rules for examples and reports. The command from 0.5 remains available.

## Try it

From an extracted source folder run `python -m turnsentry pilot trial` and open trial/results.html. The expected result is 12 matches. Six tests intentionally include an incorrect action. Try changing a control as described in README.md.

## Limits

This is an offline checker for ordered, recorded actions. It cannot establish whether a logged action actually happened. The cost estimator trusts the caller's rates and counters. There is no live provider integration. Use synthetic data for public reports. No usage or adoption claims are implied.
