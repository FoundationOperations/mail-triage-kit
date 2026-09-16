from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .models import PlanAction, TriageState


def _atomic_write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass


class ActionSink:
    """Boundary for the side effect that must succeed before state advances."""

    def perform(self, action: PlanAction) -> None:
        raise NotImplementedError


class LocalJournalSink(ActionSink):
    """Record synthetic actions locally; this never mutates a mailbox."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def perform(self, action: PlanAction) -> None:
        entries = []
        if self.path.exists():
            entries = json.loads(self.path.read_text(encoding="utf-8"))
        if any(entry["message_ref"] == action.message_ref for entry in entries):
            return
        entries.append(action.to_dict())
        _atomic_write_json(self.path, entries)


@dataclass(frozen=True)
class ApplyResult:
    applied: int
    skipped: int


def load_state(state_dir: Path) -> TriageState:
    path = state_dir / "state.json"
    if not path.exists():
        return TriageState()
    payload = json.loads(path.read_text(encoding="utf-8"))
    return TriageState(
        processed_refs=frozenset(payload["processed_refs"]),
        last_successful_ref=payload["last_successful_ref"],
    )


def _save_state(state_dir: Path, state: TriageState) -> None:
    _atomic_write_json(
        state_dir / "state.json",
        {
            "processed_refs": sorted(state.processed_refs),
            "last_successful_ref": state.last_successful_ref,
        },
    )


def apply_plan(
    plan: list[PlanAction],
    state_dir: Path,
    sink: ActionSink,
) -> ApplyResult:
    state = load_state(state_dir)
    applied = 0
    skipped = 0
    for action in plan:
        if action.message_ref in state.processed_refs:
            skipped += 1
            continue
        sink.perform(action)
        state = TriageState(
            processed_refs=state.processed_refs | {action.message_ref},
            last_successful_ref=action.message_ref,
        )
        _save_state(state_dir, state)
        applied += 1
    return ApplyResult(applied=applied, skipped=skipped)


def load_plan(path: Path) -> list[PlanAction]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [PlanAction(**action) for action in payload["plan"]]
