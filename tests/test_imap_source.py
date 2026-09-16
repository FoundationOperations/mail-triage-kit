from __future__ import annotations

from email.message import EmailMessage

from mail_triage_kit.imap_source import ReadOnlyIMAPSource


class FakeIMAPClient:
    def __init__(self, host: str, *, ssl: bool) -> None:
        self.calls: list[tuple[object, ...]] = [("connect", host, ssl)]
        self.include_message_id = True

    def login(self, username: str, password: str) -> None:
        self.calls.append(("login", username, password))

    def select_folder(self, folder: str, *, readonly: bool) -> None:
        self.calls.append(("select", folder, readonly))

    def search(self, criteria: list[str]) -> list[int]:
        self.calls.append(("search", tuple(criteria)))
        return [7]

    def fetch(
        self, identifiers: list[int], fields: list[str]
    ) -> dict[int, dict[bytes, bytes]]:
        self.calls.append(("fetch", tuple(identifiers), tuple(fields)))
        message = EmailMessage()
        message["From"] = "reader@example.com"
        message["Subject"] = "Synthetic IMAP message"
        if self.include_message_id:
            message["Message-ID"] = "<imap-001@example.com>"
        message.set_content("Synthetic body.")
        return {7: {b"BODY[]": message.as_bytes()}}

    def logout(self) -> None:
        self.calls.append(("logout",))


def test_imap_adapter_selects_read_only_and_fetches_without_mutation() -> None:
    clients: list[FakeIMAPClient] = []

    def factory(host: str, *, ssl: bool) -> FakeIMAPClient:
        client = FakeIMAPClient(host, ssl=ssl)
        clients.append(client)
        return client

    source = ReadOnlyIMAPSource("imap.example.com", client_factory=factory)

    messages = source.fetch_unseen("reader@example.com", "synthetic-password")

    assert len(messages) == 1
    assert messages[0].subject == "Synthetic IMAP message"
    assert ("select", "INBOX", True) in clients[0].calls
    assert ("fetch", (7,), ("BODY.PEEK[]",)) in clients[0].calls
    assert clients[0].calls[-1] == ("logout",)
    assert not any(call[0] in {"delete", "move", "store"} for call in clients[0].calls)


def test_missing_message_id_is_scoped_to_the_source_account() -> None:
    clients: list[FakeIMAPClient] = []

    def factory(host: str, *, ssl: bool) -> FakeIMAPClient:
        client = FakeIMAPClient(host, ssl=ssl)
        client.include_message_id = False
        clients.append(client)
        return client

    source = ReadOnlyIMAPSource("imap.example.com", client_factory=factory)

    first = source.fetch_unseen("first@example.com", "synthetic-password")[0]
    second = source.fetch_unseen("second@example.com", "synthetic-password")[0]

    assert first.message_id != second.message_id
    assert first.message_ref != second.message_ref
    assert "first@example.com" not in first.message_id
    assert "second@example.com" not in second.message_id
