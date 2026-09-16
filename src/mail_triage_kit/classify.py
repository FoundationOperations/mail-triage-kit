from __future__ import annotations

import json
from collections.abc import Callable
from typing import Protocol

from .models import Message, PlanAction, Rule
from .rules import matching_rule


class OptionalClassifier(Protocol):
    provider_name: str

    def classify(self, message: Message) -> str: ...


Sender = Callable[[str, dict[str, str], tuple[str, ...]], str]
_SUPPORTED_FIELDS = {"subject", "sender_domain", "body_excerpt"}


class AnthropicClassifier:
    provider_name = "anthropic"

    def __init__(
        self,
        *,
        model: str,
        transmitted_fields: tuple[str, ...],
        allowed_actions: tuple[str, ...],
        sender: Sender | None = None,
    ) -> None:
        unknown = set(transmitted_fields) - _SUPPORTED_FIELDS
        if unknown:
            raise ValueError(f"unsupported transmitted fields: {sorted(unknown)}")
        if not transmitted_fields:
            raise ValueError("at least one transmitted field is required")
        if not allowed_actions:
            raise ValueError("at least one allowed action is required")
        self.model = model
        self.transmitted_fields = transmitted_fields
        self.allowed_actions = allowed_actions
        self._sender = sender or self._send_with_sdk

    def _payload(self, message: Message) -> dict[str, str]:
        values = {
            "subject": message.subject,
            "sender_domain": message.sender.rsplit("@", 1)[-1].casefold(),
            "body_excerpt": message.body[:500],
        }
        return {field: values[field] for field in sorted(self.transmitted_fields)}

    def classify(self, message: Message) -> str:
        action = self._sender(self.model, self._payload(message), self.allowed_actions)
        if action not in self.allowed_actions:
            raise ValueError(
                "AI provider returned an action outside the configured allowlist"
            )
        return action

    @staticmethod
    def _send_with_sdk(
        model: str,
        payload: dict[str, str],
        allowed_actions: tuple[str, ...],
    ) -> str:
        try:
            from anthropic import Anthropic
        except ImportError as error:
            raise RuntimeError(
                "Anthropic support is optional; install mail-triage-kit[ai-anthropic]"
            ) from error
        client = Anthropic()
        response = client.messages.create(
            model=model,
            max_tokens=32,
            system=(
                "Choose exactly one configured action. Return only the action name: "
                + ", ".join(allowed_actions)
            ),
            messages=[{"role": "user", "content": json.dumps(payload, sort_keys=True)}],
        )
        return response.content[0].text.strip()


def classify_messages(
    messages: list[Message],
    rules: list[Rule],
    optional_classifier: OptionalClassifier | None = None,
) -> list[PlanAction]:
    plan: list[PlanAction] = []
    for message in messages:
        rule = matching_rule(message, rules)
        if rule is not None:
            plan.append(
                PlanAction(message.message_ref, rule.action, f"rule:{rule.name}")
            )
            continue
        if optional_classifier is not None:
            plan.append(
                PlanAction(
                    message.message_ref,
                    optional_classifier.classify(message),
                    f"ai:{optional_classifier.provider_name}",
                )
            )
    return plan
