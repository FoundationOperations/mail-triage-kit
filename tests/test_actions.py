from __future__ import annotations

import json

import pytest

from mail_triage_kit.actions import ActionSink, apply_plan, load_state
from mail_triage_kit.models import PlanAction


class FailingSink(ActionSink):
    def perform(self, action: PlanAction) -> None:
        raise RuntimeError("synthetic provider failure")


def test_apply_requires_confirmation_and_creates_no_state(capsys, tmp_path) -> None:
    from mail_triage_kit.cli import main

    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "plan": [
                    {
                        "message_ref": "synthetic-ref",
                        "action": "record-review",
                        "reason": "rule:review",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    state_dir = tmp_path / "state"

    exit_code = main(["apply", "--plan", str(plan_path), "--state-dir", str(state_dir)])

    assert exit_code == 64
    assert "--confirm" in capsys.readouterr().err
    assert not state_dir.exists()


def test_replay_does_not_duplicate_a_successful_action(capsys, tmp_path) -> None:
    from mail_triage_kit.cli import main

    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "plan": [
                    {
                        "message_ref": "synthetic-ref",
                        "action": "record-review",
                        "reason": "rule:review",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    state_dir = tmp_path / "state"

    assert (
        main(
            [
                "apply",
                "--confirm",
                "--plan",
                str(plan_path),
                "--state-dir",
                str(state_dir),
            ]
        )
        == 0
    )
    first = json.loads(capsys.readouterr().out)
    assert (
        main(
            [
                "apply",
                "--confirm",
                "--plan",
                str(plan_path),
                "--state-dir",
                str(state_dir),
            ]
        )
        == 0
    )
    second = json.loads(capsys.readouterr().out)

    assert first["applied"] == 1
    assert second["applied"] == 0
    assert second["skipped"] == 1
    journal = json.loads((state_dir / "actions.json").read_text(encoding="utf-8"))
    assert len(journal) == 1


def test_failed_action_does_not_advance_the_watermark(tmp_path) -> None:
    state_dir = tmp_path / "state"
    action = PlanAction("synthetic-ref", "record-review", "rule:review")

    with pytest.raises(RuntimeError, match="synthetic provider failure"):
        apply_plan([action], state_dir, FailingSink())

    state = load_state(state_dir)
    assert state.processed_refs == frozenset()
    assert state.last_successful_ref is None
