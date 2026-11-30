"""M4 control C2: sensitive-data redaction at the boundaries where data lands.

Free text from the time-tracking system (field notes) and from people (review
notes) can carry personal or secret data: an employee's phone number or SSN,
an email address, a bank account, or an API key pasted by mistake. BillBridge
does not need any of it to reconcile hours, so it is removed in code at three
choke points:

1. **Intake**: field notes are redacted as they are read from the source, so
   the run state, checkpoint, review items and exports never hold the value.
2. **Model input**: the full prompt is redacted again just before the call to
   the LLM provider (an external processor), whatever built it.
3. **Log**: every execution-log entry is redacted before it is written to
   SQLite or the JSON export, which also covers error messages.

Each replacement is a typed placeholder such as ``[REDACTED:SSN]``; only the
counts per type are logged, never the value. Patterns are tuned to leave the
identifiers BillBridge needs (project ids, entry ids, dates, hours, hashes,
idempotency keys) untouched.
"""

from __future__ import annotations

import re
from collections import Counter


def _luhn_ok(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


# Order matters: secrets and structured numbers first, then looser patterns.
RULES: list[tuple[str, re.Pattern]] = [
    ("API_KEY", re.compile(r"\b(sk|rk|pk)-[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("SECRET", re.compile(r"(?i)\b(password|passwd|pwd|api[_-]?key|secret|access[_-]?token|bearer)\b\s*[:=]?\s*[^\s,;]{6,}")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    ("BANK_ACCOUNT", re.compile(r"(?i)\b(account|acct|routing|iban|aba)\b\s*(no\.?|number|num|#)?\s*[:#]?\s*\d[\d -]{5,}\d")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("PHONE", re.compile(r"(?<![\w-])(?:\+?1[ .-]?)?(?:\(\d{3}\)\s?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\w-])")),
]


def redact(text: str) -> tuple[str, Counter]:
    """Return (redacted text, counts per type)."""
    counts: Counter = Counter()
    if not text:
        return text, counts
    for label, pattern in RULES:
        def sub(match, label=label):
            if label == "CARD":
                digits = re.sub(r"\D", "", match.group(0))
                if not (13 <= len(digits) <= 19 and _luhn_ok(digits)):
                    return match.group(0)
            counts[label] += 1
            return f"[REDACTED:{label}]"
        text = pattern.sub(sub, text)
    return text, counts


def redact_obj(obj, counts: Counter | None = None):
    """Redact every string inside a JSON-like value. Returns (value, counts)."""
    counts = Counter() if counts is None else counts
    if isinstance(obj, str):
        clean, c = redact(obj)
        counts.update(c)
        return clean, counts
    if isinstance(obj, dict):
        return {k: redact_obj(v, counts)[0] for k, v in obj.items()}, counts
    if isinstance(obj, (list, tuple)):
        return [redact_obj(v, counts)[0] for v in obj], counts
    return obj, counts
