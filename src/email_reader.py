from dataclasses import dataclass
from email import message_from_bytes
from email.header import decode_header
from email.message import Message
import imaplib
from typing import List


@dataclass
class RawEmail:
    msg_id: bytes
    sender_raw: str
    subject: str
    body: str


def _decode_mime(value: str | None) -> str:
    if not value:
        return ""
    decoded_parts = []
    for part, charset in decode_header(value):
        if isinstance(part, bytes):
            decoded_parts.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded_parts.append(str(part))
    return "".join(decoded_parts).strip()


def _extract_plain_text(msg: Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition") or "")
            if content_type == "text/plain" and "attachment" not in disposition:
                charset = part.get_content_charset() or "utf-8"
                payload = part.get_payload(decode=True)
                if isinstance(payload, (bytes, bytearray)):
                    return bytes(payload).decode(charset, errors="replace")
                return str(payload)
    else:
        charset = msg.get_content_charset() or "utf-8"
        payload = msg.get_payload(decode=True)
        if isinstance(payload, (bytes, bytearray)):
            return bytes(payload).decode(charset, errors="replace")
        return str(payload)
    return ""


class EmailReader:
    def __init__(self, imap_server: str, email_user: str, email_pass: str) -> None:
        self.imap_server = imap_server
        self.email_user = email_user
        self.email_pass = email_pass

    def fetch_unread(self, mark_as_seen: bool = False) -> List[RawEmail]:
        results: List[RawEmail] = []
        mail = imaplib.IMAP4_SSL(self.imap_server)
        try:
            try:
                mail.login(self.email_user, self.email_pass)
            except imaplib.IMAP4.error as exc:
                raise RuntimeError(
                    "Gmail/IMAP authentication failed. Use a Google App Password "
                    "(not your normal account password) and enable 2-Step Verification."
                ) from exc
            mail.select("INBOX")

            status, messages = mail.search(None, "UNSEEN")
            if status != "OK" or not messages[0]:
                return results

            for msg_id in messages[0].split():
                res, msg_data = mail.fetch(msg_id, "(BODY.PEEK[])")
                if res != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue

                payload = msg_data[0][1]
                if not isinstance(payload, (bytes, bytearray)):
                    continue

                raw_bytes = bytes(payload)
                msg = message_from_bytes(raw_bytes)
                body = _extract_plain_text(msg).strip()
                if not body:
                    continue

                results.append(
                    RawEmail(
                        msg_id=msg_id,
                        sender_raw=_decode_mime(msg.get("From")),
                        subject=_decode_mime(msg.get("Subject")) or "(No Subject)",
                        body=body,
                    )
                )

                if mark_as_seen:
                    mail.store(msg_id, "+FLAGS", "\\Seen")
        finally:
            try:
                mail.logout()
            except Exception:
                pass

        return results