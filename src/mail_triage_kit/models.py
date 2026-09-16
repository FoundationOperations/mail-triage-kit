from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256


@dataclass(frozen=True)
class Message:
    message_id: str
    sender: str
    subject: str
    body: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)

    @property
    def message_ref(self) -> str:
        return sha256(self.message_id.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Rule:
    name: str
    action: str
    sender_domain: str | None = None
    subject_contains: str | None = None


@dataclass(frozen=True)
class PlanAction:
    message_ref: str
    action: str
    reason: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class TriageState:
    processed_refs: frozenset[str] = frozenset()
    last_successful_ref: str | None = None
