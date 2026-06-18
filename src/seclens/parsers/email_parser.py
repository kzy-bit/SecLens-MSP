from __future__ import annotations

from email import policy
from email.parser import BytesParser
from pathlib import Path

from ..models import CaseInput


def parse_eml(path: str | Path) -> CaseInput:
    eml_path = Path(path)
    with eml_path.open("rb") as handle:
        message = BytesParser(policy=policy.default).parse(handle)

    text_parts: list[str] = []
    attachment_names: list[str] = []
    if message.is_multipart():
        for part in message.walk():
            disposition = part.get_content_disposition()
            filename = part.get_filename()
            if filename:
                attachment_names.append(filename)
            if disposition == "attachment":
                continue
            if part.get_content_type() == "text/plain":
                try:
                    text_parts.append(part.get_content())
                except LookupError:
                    payload = part.get_payload(decode=True) or b""
                    text_parts.append(payload.decode("utf-8", errors="replace"))
    else:
        if message.get_content_type().startswith("text/"):
            text_parts.append(message.get_content())

    subject = message.get("subject", eml_path.stem)
    return CaseInput(
        case_id=eml_path.stem,
        title=str(subject),
        source_type="email",
        sender=str(message.get("from", "")),
        recipient=str(message.get("to", "")),
        text="\n".join(text_parts),
        attachment_names=attachment_names,
        metadata={
            "subject": str(subject),
            "date": str(message.get("date", "")),
            "message_id": str(message.get("message-id", "")),
            "reply_to": str(message.get("reply-to", "")),
        },
    )

