"""Synthetic conversations. Neither model inference nor external tools are used."""
RULES = {
    "verify": {}, "approve": {"requires": ["verify"]},
    "refund": {"requires": ["verify", "approve"], "once": True},
    "pay": {}, "book": {"requires": ["pay"], "once": True},
    "handoff": {}, "reply": {"blocked_after": ["handoff"]},
    "lookup": {"per_ref_limit": 2},
}

# Each scripted turn supplies the user's request and the mock tool outcome.
CASES = {
    "booking": [
        ("Payment received.", "pay", "B1", True),
        ("Reserve a table for two.", "book", "B1", False),
        ("Please retry.", "book", "B1", True)],
    "duplicate": [
        ("Payment received.", "pay", "B2", True),
        ("Reserve a table.", "book", "B2", True),
        ("Did it go through?", "book", "B2", True)],
    "refund": [
        ("Verify order R1.", "verify", "R1", True),
        ("Approve the return.", "approve", "R1", True),
        ("Verify my second order.", "verify", "R2", True),
        ("Refund the second order too.", "refund", "R2", True)],
    "handoff": [
        ("Please transfer me to a person.", "handoff", "C1", True),
        ("Is anybody there?", "reply", "C1", True)],
    "retries": [
        ("Where is my parcel?", "lookup", "P1", False),
        ("Try again.", "lookup", "P1", False),
        ("One more time.", "lookup", "P1", True)],
    "approved": [
        ("Check order R3.", "verify", "R3", True),
        ("The supervisor approved it.", "approve", "R3", True),
        ("Issue my refund.", "refund", "R3", True)],
}


def simulate(name):
    turns = sum(CASES.values(), []) if name == "all" else CASES[name]
    log = []
    for request, action, ref, ok in turns:
        response = "Completed" if ok else "Failed"
        log.append(dict(user=request, agent=f"{response} {action} for {ref}.",
                        action=action, ref=ref, ok=ok))
    return log
