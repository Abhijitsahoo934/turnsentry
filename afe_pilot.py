"""Paired synthetic tests for new users. No network or external actions."""
from pathlib import Path
import json
from copy import deepcopy

RULES = {
    "pay": {}, "reserve": {"requires": ["pay"], "once": True},
    "approve": {}, "refund": {"requires": ["approve"], "once": True},
    "transfer": {}, "reply": {"blocked_after": ["transfer"]},
    "consent": {}, "unsubscribe": {},
    "send_offer": {"requires": ["consent"], "blocked_after": ["unsubscribe"]},
    "stock_check": {"per_ref_limit": 2},
    "pack": {}, "cancel": {},
    "ship": {"requires": ["pack"], "blocked_after": ["cancel"], "once": True},
}

# Title, violation, explanation, corrected behavior, failing and passing traces.
PAIRS = [
    ("Booking", "duplicate_success",
     "Two reservations succeeded for the same payment.",
     "Only the retry succeeded. The failed attempt created no reservation.",
     "pay reserve reserve", "pay reserve! reserve"),
    ("Refund", "missing_prerequisite",
     "The approval belongs to a different order.",
     "The approval and refund share the same order ID.",
     "approve:B refund", "approve refund"),
    ("Handoff", "blocked_after",
     "The bot replied after a human took over this ticket.",
     "The automated reply came before the transfer.",
     "transfer reply", "reply transfer"),
    ("Marketing", "blocked_after",
     "The customer opted out before the offer was sent.",
     "The offer went out before the customer opted out.",
     "consent unsubscribe send_offer", "consent send_offer unsubscribe"),
    ("Inventory", "reference_limit",
     "A third stock check exceeded the two-attempt limit for this item.",
     "The second attempt succeeded within the limit.",
     "stock_check! stock_check! stock_check", "stock_check! stock_check"),
    ("Shipping", "blocked_after",
     "The order shipped after cancellation.",
     "The cancellation applied to a different order.",
     "pack cancel ship", "pack cancel:B ship"),
]


def events(trace):
    result = []
    for token in trace.split():
        name, _, ref = token.rstrip("!").partition(":")
        result.append(dict(action=name, ref=ref or "A", ok=not token.endswith("!")))
    return result


def suite():
    cases = []
    for title, code, _, _, bad, good in PAIRS:
        for suffix, trace, expected in [("violation", bad, [code]), ("control", good, [])]:
            cases.append(dict(id=title.lower()+"-"+suffix, events=events(trace),
                              expect=expected, usage=None))
    return dict(rules=deepcopy(RULES), cases=cases, usd_per_million=dict(input="0", output="0"))


def start(folder, execute, read, evaluate, label):
    """Create a new, isolated pilot folder and run the normal batch path."""
    from argparse import Namespace
    dest = Path(folder)
    dest.mkdir()
    source = dest / "pilot.json"
    source.write_text(json.dumps(suite(), indent=2)+"\n", encoding="utf-8")
    args = Namespace(suite=source, command="batch", baseline=None, db=None,
                     max_usd=None, dashboard=dest/"results.html", json=False)
    rc = execute(args, read, evaluate, label)
    print("Open", args.dashboard)
    return rc
