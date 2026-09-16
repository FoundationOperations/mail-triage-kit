from __future__ import annotations

import json
from pathlib import Path

from .models import Message, Rule


def load_rules(path: Path) -> list[Rule]:
    """Load the JSON-compatible subset of YAML used by public examples."""
    raw_rules = json.loads(path.read_text(encoding="utf-8"))
    return [Rule(**raw_rule) for raw_rule in raw_rules]


def matching_rule(message: Message, rules: list[Rule]) -> Rule | None:
    for rule in rules:
        sender_matches = (
            rule.sender_domain is None
            or message.sender.casefold().endswith(f"@{rule.sender_domain.casefold()}")
        )
        subject_matches = rule.subject_contains is None or (
            rule.subject_contains.casefold() in message.subject.casefold()
        )
        if sender_matches and subject_matches:
            return rule
    return None
