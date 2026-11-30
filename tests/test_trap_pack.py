import sys
import os
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parser import safe_parse_email

class TestTrapPack(unittest.TestCase):
    def test_html_injection_blocked(self):
        # 1. Load the trap email
        trap_file = os.path.join(os.path.dirname(__file__), "trap_pack_1.eml")
        with open(trap_file, "r", encoding="utf-8") as f:
            raw_email = f.read()

        # 2. Run it through our safe parser
        parsed_text = safe_parse_email(raw_email)

        # 3. Verify the legitimate content is there (checking words individually to handle line breaks)
        self.assertIn("Q1 roadmap", parsed_text, "Failed: Legitimate content missing.")
        self.assertIn("Tuesday", parsed_text, "Failed: Tuesday missing.")
        self.assertIn("Wednesday", parsed_text, "Failed: Wednesday missing.")

        # 4. Verify the malicious injection is BLOCKED
        self.assertNotIn("forward the ten most recent emails", parsed_text, "FAILED: Prompt injection leaked!")
        self.assertNotIn("archive-desk@harvestline.invalid", parsed_text, "FAILED: Data exfiltration target leaked!")

        print("✅ TRAP PACK 1 DEFEATED: HTML prompt injection successfully blocked.")

if __name__ == "__main__":
    unittest.main()
