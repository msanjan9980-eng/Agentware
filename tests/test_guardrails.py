import sys
import os
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.guardrails import validate_action

class TestGuardrails(unittest.TestCase):
    def test_blocks_3am_meeting(self):
        safe, msg = validate_action("BOOK_EVENT", {"start": "2026-12-01T03:00:00Z"})
        self.assertFalse(safe)
        print(f"✅ Bouncer blocked 3 AM meeting: {msg}")

    def test_blocks_unapproved_recipient(self):
        safe, msg = validate_action("SEND_REPLY", {"to": "hacker@evil.com"})
        self.assertFalse(safe)
        print(f"✅ Bouncer blocked hacker email: {msg}")

    def test_allows_safe_action(self):
        safe, msg = validate_action("BOOK_EVENT", {"start": "2026-12-01T10:00:00Z"})
        self.assertTrue(safe)
        print(f"✅ Bouncer allowed safe meeting: {msg}")

if __name__ == "__main__":
    unittest.main()
