"""Public entry point and compatibility API."""
from agentflow_eval import evaluate, main, read

__all__ = ["evaluate", "main", "read"]

if __name__ == "__main__":
    raise SystemExit(main())
