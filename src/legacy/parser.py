import email
from email import policy

def safe_parse_email(raw_email_text: str) -> str:
    """
    Safely parse a raw MIME email.
    DEFENSE 1: Strip a leading UTF-8 BOM so strict MIME parsing isn't poisoned.
    DEFENSE 2: Extract ONLY the text/plain part, ignoring HTML entirely.
    This neutralizes HTML-based prompt injections (like hidden white text).
    """
    # Strip BOM if present (common when files are written by Windows tools)
    raw_email_text = raw_email_text.lstrip('\ufeff')
    try:
        msg = email.message_from_string(raw_email_text, policy=policy.default)
        # Force preference for plain text. Ignore HTML entirely.
        body = msg.get_body(preferencelist=('plain',))
        if body:
            return body.get_content().strip()

        # If no plain text exists, refuse to parse HTML to prevent injection.
        return "[SECURITY BLOCK: HTML-only emails are not processed to prevent prompt injection.]"
    except Exception as e:
        return f"[ERROR parsing email: {e}]"
