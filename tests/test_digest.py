from __future__ import annotations

from mail_triage_kit.digest import build_digest
from mail_triage_kit.models import PlanAction


def test_digest_counts_actions_without_message_references() -> None:
    plan = [
        PlanAction("first-private-ref", "record-review", "rule:first"),
        PlanAction("second-private-ref", "record-review", "rule:second"),
        PlanAction("third-private-ref", "ignore", "rule:third"),
    ]

    digest = build_digest(plan)

    assert digest == {
        "action_counts": {"ignore": 1, "record-review": 2},
        "total_actions": 3,
    }
    assert "private-ref" not in str(digest)
