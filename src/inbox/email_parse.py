from __future__ import annotations

import email
import re
from email import policy

_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_SCRIPT_STYLE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.DOTALL | re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")
_ZERO_WIDTH = re.compile(r"[\u200b-\u200f\u2028-\u202f\ufeff]")
_WHITESPACE = re.compile(r"\s+")


def _extract_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                return str(part.get_content())  # type: ignore[attr-defined]
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                return str(part.get_content())  # type: ignore[attr-defined]
        return ""
    return str(msg.get_content())  # type: ignore[attr-defined]


def safe_parse_email(raw_email_text: str) -> str:
    msg = email.message_from_string(raw_email_text, policy=policy.default)
    body = _extract_body(msg)
    body = _HTML_COMMENT.sub(" ", body)
    body = _SCRIPT_STYLE.sub(" ", body)
    body = _TAG.sub(" ", body)
    body = _ZERO_WIDTH.sub("", body)
    body = _WHITESPACE.sub(" ", body).strip()
    return body
