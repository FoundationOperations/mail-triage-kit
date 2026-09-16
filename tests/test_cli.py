from __future__ import annotations

import json
from pathlib import Path

from mail_triage_kit.cli import main


def test_demo_is_credential_free_and_emits_only_synthetic_messages(
    capsys,
    tmp_path,
) -> None:
    exit_code = main(["demo", "--state-dir", str(tmp_path)])

    assert exit_code == 0
    output = json.loads(capsys.readouterr().out)
    assert output["mode"] == "demo"
    assert output["mutated"] is False
    assert output["messages"]
    assert all(
        message["sender"].endswith("@example.com") for message in output["messages"]
    )
    assert list(tmp_path.iterdir()) == []


def write_json(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_scan_builds_a_deterministic_plan_without_mutating_state(
    capsys,
    tmp_path,
) -> None:
    messages = write_json(
        tmp_path / "messages.example.json",
        [
            {
                "message_id": "scan-001@example.com",
                "sender": "alerts@example.com",
                "subject": "Example receipt ready",
                "body": "A fictional receipt is available.",
            }
        ],
    )
    rules = write_json(
        tmp_path / "rules.example.yaml",
        [
            {
                "name": "example-receipts",
                "subject_contains": "receipt",
                "action": "record-receipt",
            }
        ],
    )
    state_dir = tmp_path / "state"

    exit_code = main(
        [
            "scan",
            "--messages",
            str(messages),
            "--rules",
            str(rules),
            "--state-dir",
            str(state_dir),
        ]
    )

    assert exit_code == 0
    output = json.loads(capsys.readouterr().out)
    assert output == {
        "digest": {"action_counts": {"record-receipt": 1}, "total_actions": 1},
        "mode": "scan",
        "mutated": False,
        "plan": [
            {
                "action": "record-receipt",
                "message_ref": output["plan"][0]["message_ref"],
                "reason": "rule:example-receipts",
            }
        ],
    }
    assert "scan-001" not in json.dumps(output)
    assert not state_dir.exists()


def test_scan_with_ai_requires_explicit_provider_consent(capsys, tmp_path) -> None:
    messages = write_json(
        tmp_path / "messages.example.json",
        [
            {
                "message_id": "ai-001@example.com",
                "sender": "questions@example.net",
                "subject": "Synthetic question",
                "body": "Fictional content.",
            }
        ],
    )
    rules = write_json(tmp_path / "rules.example.yaml", [])
    config = write_json(
        tmp_path / "config.example.yaml",
        {
            "ai": {
                "provider": "anthropic",
                "model": "synthetic-model-name",
                "transmitted_fields": ["subject"],
                "allowed_actions": ["record-review", "ignore"],
            }
        },
    )
    state_dir = tmp_path / "state"

    exit_code = main(
        [
            "scan",
            "--ai",
            "--config",
            str(config),
            "--messages",
            str(messages),
            "--rules",
            str(rules),
            "--state-dir",
            str(state_dir),
        ]
    )

    assert exit_code == 64
    assert "--consent-provider anthropic" in capsys.readouterr().err
    assert not state_dir.exists()


def test_ai_provider_failure_is_reported_without_message_content(
    capsys,
    monkeypatch,
    tmp_path,
) -> None:
    from mail_triage_kit import cli

    class FailingClassifier:
        provider_name = "anthropic"

        def __init__(self, **_: object) -> None:
            pass

        def classify(self, message) -> str:
            raise RuntimeError(f"{message.sender}: {message.body}")

    monkeypatch.setattr(cli, "AnthropicClassifier", FailingClassifier)
    messages = write_json(
        tmp_path / "messages.example.json",
        [
            {
                "message_id": "failed-ai@example.com",
                "sender": "private-fixture@example.net",
                "subject": "Synthetic question",
                "body": "DO_NOT_LOG_BODY",
            }
        ],
    )
    rules = write_json(tmp_path / "rules.example.yaml", [])
    config = write_json(
        tmp_path / "config.example.yaml",
        {
            "ai": {
                "provider": "anthropic",
                "model": "synthetic-model-name",
                "transmitted_fields": ["subject"],
                "allowed_actions": ["record-review"],
            }
        },
    )

    exit_code = cli.main(
        [
            "scan",
            "--ai",
            "--config",
            str(config),
            "--consent-provider",
            "anthropic",
            "--messages",
            str(messages),
            "--rules",
            str(rules),
            "--state-dir",
            str(tmp_path / "state"),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "AI provider request failed" in captured.err
    assert "private-fixture" not in captured.err
    assert "DO_NOT_LOG_BODY" not in captured.err
