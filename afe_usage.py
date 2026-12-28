"""Normalize recorded counters. No credentials or SDKs."""
from decimal import Decimal, localcontext
import re


def adapt(record):
    """Return input/output counters for a supported, uncached usage record."""
    if not isinstance(record, dict):
        raise ValueError("Expected a usage object")
    for keys in (("prompt_tokens", "completion_tokens"),
                 ("input_tokens", "output_tokens"),
                 ("promptTokenCount", "candidatesTokenCount")):
        if set(record) == set(keys):
            values = tuple(record[k] for k in keys)
            if all(type(v) is int and 0 <= v <= 10**12 for v in values):
                return values
    raise ValueError("Use one supported pair of nonnegative usage counters")


def money(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,6})?", value):
        raise ValueError("Expected a nonnegative USD string, up to six decimal places")
    return Decimal(value)


def estimate(records, rates):
    if not isinstance(records, list) or not records or len(records) > 10000:
        raise ValueError("Expected 1 to 10000 usage records")
    pairs = []
    for record in records:
        if isinstance(record, dict) and set(record) == {"provider", "response"}:
            record = from_response(record["provider"], record["response"])
        pairs.append(adapt(record))
    incoming, outgoing = map(sum, zip(*pairs))
    with localcontext() as context:
        context.prec = 48
        cost = (incoming * rates[0] + outgoing * rates[1]) / Decimal(1000000)
    return incoming, outgoing, cost


def from_response(provider, response):
    """Extract a simple recorded provider response. Reject complex billing."""
    schemas = {
        "openai-chat": ("usage", "prompt_tokens", "completion_tokens"),
        "anthropic": ("usage", "input_tokens", "output_tokens"),
        "gemini": ("usageMetadata", "promptTokenCount", "candidatesTokenCount"),
    }
    if not isinstance(provider, str) or provider not in schemas or not isinstance(response, dict):
        raise ValueError("Unknown response schema")
    field, incoming, outgoing = schemas[provider]
    usage = response.get(field)
    if not isinstance(usage, dict):
        raise ValueError("Missing usage")
    counters = {k: usage.get(k) for k in (incoming, outgoing)}
    a, b = adapt(counters)
    for key, value in usage.items():
        if key in counters:
            continue
        if key in ("total_tokens", "totalTokenCount") and type(value) is int and value == a + b:
            continue
        if type(value) is int and value == 0 and key not in ("total_tokens", "totalTokenCount"):
            continue
        if value is None:
            continue
        raise ValueError("Unsupported usage breakdown or inconsistent total")
    return counters
