from __future__ import annotations

import json

from mail_triage_kit.redaction import redact_for_log


def test_log_redaction_removes_addresses_bodies_credentials_and_message_ids() -> None:
    redacted = redact_for_log(
        {
            "sender": "person@example.com",
            "body": "private synthetic body",
            "password": "not-a-real-password",
            "api_token": "not-a-real-token",
            "api_key": "not-a-real-key",
            "authorization": "not-a-real-authorization",
            "client_secret": "not-a-real-client-secret",
            "cookie": "not-a-real-cookie",
            "message_id": "private-id@example.com",
            "message-id": "other-private-id@example.net",
            "note": "contact person@example.net",
        }
    )

    rendered = json.dumps(redacted, sort_keys=True)
    assert "person@example" not in rendered
    assert "private synthetic body" not in rendered
    assert "not-a-real" not in rendered
    assert "private-id" not in rendered
    assert rendered.count("[REDACTED]") >= 10
