from __future__ import annotations

from collections.abc import Callable
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from hashlib import sha256
from typing import Any

from .models import Message

ClientFactory = Callable[..., Any]


def _default_client_factory(host: str, *, ssl: bool) -> Any:
    try:
        from imapclient import IMAPClient
    except ImportError as error:
        raise RuntimeError(
            "IMAP support is optional; install mail-triage-kit[imap]"
        ) from error
    return IMAPClient(host, ssl=ssl)


def _plain_body(parsed: Any) -> str:
    if parsed.is_multipart():
        for part in parsed.walk():
            if part.get_content_type() == "text/plain" and not part.get_filename():
                return part.get_content()
        return ""
    return parsed.get_content()


class ReadOnlyIMAPSource:
    """Fetch unseen mail with a read-only folder selection and PEEK only."""

    def __init__(
        self,
        host: str,
        *,
        folder: str = "INBOX",
        client_factory: ClientFactory | None = None,
    ) -> None:
        self.host = host
        self.folder = folder
        self._client_factory = client_factory or _default_client_factory

    def fetch_unseen(self, username: str, password: str) -> list[Message]:
        client = self._client_factory(self.host, ssl=True)
        logged_in = False
        try:
            client.login(username, password)
            logged_in = True
            folder_metadata = client.select_folder(self.folder, readonly=True) or {}
            uid_validity = folder_metadata.get(b"UIDVALIDITY") or folder_metadata.get(
                "UIDVALIDITY", "unknown"
            )
            identifiers = client.search(["UNSEEN"])
            fetched = client.fetch(identifiers, ["BODY.PEEK[]"])
            messages: list[Message] = []
            for identifier in identifiers:
                record = fetched[identifier]
                raw_message = record.get(b"BODY[]") or record.get(b"RFC822")
                if raw_message is None:
                    raise ValueError("IMAP server did not return a message body")
                parsed = BytesParser(policy=policy.default).parsebytes(raw_message)
                sender = parseaddr(str(parsed.get("From", "")))[1]
                message_id = parsed.get("Message-ID")
                if message_id is None:
                    content_digest = sha256(raw_message).hexdigest()
                    identity_seed = "\0".join(
                        (
                            self.host,
                            self.folder,
                            username,
                            str(uid_validity),
                            str(identifier),
                            content_digest,
                        )
                    )
                    opaque_id = sha256(identity_seed.encode("utf-8")).hexdigest()
                    message_id = f"generated-{opaque_id}@local.invalid"
                message_id = str(message_id).strip("<>")
                messages.append(
                    Message(
                        message_id=message_id,
                        sender=sender,
                        subject=str(parsed.get("Subject", "")),
                        body=_plain_body(parsed),
                    )
                )
            return messages
        finally:
            if logged_in:
                client.logout()
