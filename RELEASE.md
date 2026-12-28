# TurnSentry 0.7.1

See [CHANGELOG.md](CHANGELOG.md) for features and [the verification guide](docs/LAUNCH.md) for local checks. Use a clean environment to avoid conflicts with older agentflow-eval installations sharing the compatibility command.

## Build from source

Install build and twine in an isolated development environment. Start from a fresh checkout.

    python -m unittest -v
    python -m build
    python -m twine check --strict dist/*
    python -m tools.release verify dist
    python -m pip install --no-index dist/turnsentry-0.7.1-py3-none-any.whl

From outside the checkout run turnsentry pilot trial. Confirm the 12 expectations and review LICENSE in both archives. The manual rehearsal workflow performs no registry uploads.
