from __future__ import annotations

import json
from pathlib import Path

from .models import Message

_RESERVED_DOMAINS = ("example.com", "example.net", "example.org")


def _is_reserved_identity(value: str) -> bool:
    return any(value.casefold().endswith(f"@{domain}") for domain in _RESERVED_DOMAINS)


def load_messages(path: Path) -> list[Message]:
    if ".example." not in path.name:
        raise ValueError("fixture filename must contain '.example.'")
    raw_messages = json.loads(path.read_text(encoding="utf-8"))
    messages = [Message(**raw_message) for raw_message in raw_messages]
    for message in messages:
        if not _is_reserved_identity(message.sender):
            raise ValueError("fixture senders must use reserved example domains")
        if not _is_reserved_identity(message.message_id):
            raise ValueError("fixture message IDs must use reserved example domains")
    return messages


def demo_messages() -> list[Message]:
    return [
        Message(
            message_id="demo-001@example.com",
            sender="updates@example.com",
            subject="Example account update",
            body="This fictional message is safe for a local demo.",
        )
    ]
