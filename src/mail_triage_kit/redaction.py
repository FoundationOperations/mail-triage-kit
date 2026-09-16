from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
_SENSITIVE_KEY_PARTS = (
    "address",
    "api_key",
    "authorization",
    "body",
    "cookie",
    "credential",
    "message_id",
    "password",
    "secret",
    "sender",
    "token",
)


def redact_for_log(value: Any) -> Any:
    """Return a recursively redacted value suitable for diagnostic logs."""
    if isinstance(value, Mapping):
        redacted: dict[str, Any] = {}
        for raw_key, item in value.items():
            key = str(raw_key)
            normalized_key = key.casefold().replace("-", "_")
            if any(part in normalized_key for part in _SENSITIVE_KEY_PARTS):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = redact_for_log(item)
        return redacted
    if isinstance(value, list):
        return [redact_for_log(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_for_log(item) for item in value)
    if isinstance(value, str):
        return _EMAIL.sub("[REDACTED]", value)
    return value
