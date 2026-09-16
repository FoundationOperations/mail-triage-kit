from __future__ import annotations

import json

from mail_triage_kit.classify import AnthropicClassifier, classify_messages
from mail_triage_kit.models import Message, Rule


class SpyClassifier:
    provider_name = "synthetic-ai"

    def __init__(self) -> None:
        self.seen: list[Message] = []

    def classify(self, message: Message) -> str:
        self.seen.append(message)
        return "record-ai-review"


def test_rules_run_before_ai_and_ai_only_sees_unmatched_messages() -> None:
    messages = [
        Message(
            "rule@example.com", "alerts@example.com", "Receipt ready", "first body"
        ),
        Message("ai@example.com", "other@example.com", "Question", "second body"),
    ]
    rules = [Rule("receipts", "record-receipt", subject_contains="receipt")]
    classifier = SpyClassifier()

    plan = classify_messages(messages, rules, classifier)

    assert [action.action for action in plan] == ["record-receipt", "record-ai-review"]
    assert classifier.seen == [messages[1]]


def test_anthropic_adapter_transmits_only_named_fields() -> None:
    captured: dict[str, object] = {}

    def fake_sender(
        model: str, payload: dict[str, str], allowed: tuple[str, ...]
    ) -> str:
        captured.update({"model": model, "payload": payload, "allowed": allowed})
        return "record-review"

    classifier = AnthropicClassifier(
        model="synthetic-model-name",
        transmitted_fields=("subject", "sender_domain"),
        allowed_actions=("record-review", "ignore"),
        sender=fake_sender,
    )

    action = classifier.classify(
        Message(
            "provider@example.com",
            "person@example.net",
            "Synthetic question",
            "This body must not be transmitted.",
        )
    )

    assert action == "record-review"
    assert captured == {
        "model": "synthetic-model-name",
        "payload": {"sender_domain": "example.net", "subject": "Synthetic question"},
        "allowed": ("record-review", "ignore"),
    }
    assert "body" not in json.dumps(captured)
