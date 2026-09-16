from __future__ import annotations

from collections import Counter

from .models import PlanAction


def build_digest(plan: list[PlanAction]) -> dict[str, object]:
    """Summarize a plan without copying message references or reasons."""
    counts = Counter(action.action for action in plan)
    return {
        "action_counts": dict(sorted(counts.items())),
        "total_actions": len(plan),
    }
