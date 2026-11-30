import json
import os
from datetime import datetime
from typing import Dict, List, Optional

INBOX_FILE = "mock_pigeonrelay_inbox.json"
OUTBOX_FILE = "mock_pigeonrelay_outbox.json"

class PigeonRelaySimulator:
    """
    Simulates PigeonRelay MCP tools for local testing and demo.
    Mimics the schema: check_inbox, complete_task, fail_task.
    """

    def __init__(self):
        self._ensure_files_exist()

    def _ensure_files_exist(self):
        if not os.path.exists(INBOX_FILE):
            self._create_sample_inbox()
        if not os.path.exists(OUTBOX_FILE):
            with open(OUTBOX_FILE, "w", encoding="utf-8") as f:
                json.dump([], f, indent=2)

    def _create_sample_inbox(self):
        """Creates a sample inbox with a meeting request to trigger the agent."""
        sample_message = {
            "task_id": "task_001",
            "from_peer": "alice_agent_02",
            "subject": "Meeting Request: Project Sync",
            "body": "Hi, can we meet on 2026-11-30 from 10:00 to 11:00 UTC to discuss the project?",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        with open(INBOX_FILE, "w", encoding="utf-8") as f:
            json.dump([sample_message], f, indent=2)

    def check_inbox(self) -> List[Dict]:
        """Simulates MCP tool: check_inbox. Returns pending messages."""
        with open(INBOX_FILE, "r", encoding="utf-8") as f:
            messages = json.load(f)
        
        # In a real scenario, we'd mark them as read. Here we just return them.
        return messages

    def complete_task(self, task_id: str, response_text: str) -> Dict:
        """Simulates MCP tool: complete_task. Sends a reply."""
        with open(OUTBOX_FILE, "r", encoding="utf-8") as f:
            outbox = json.load(f)
        
        reply = {
            "task_id": task_id,
            "status": "completed",
            "response": response_text,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        outbox.append(reply)
        
        with open(OUTBOX_FILE, "w", encoding="utf-8") as f:
            json.dump(outbox, f, indent=2)
        
        return {"success": True, "message": f"Reply sent for task {task_id}"}

    def fail_task(self, task_id: str, reason: str) -> Dict:
        """Simulates MCP tool: fail_task. Escalates or rejects a task."""
        with open(OUTBOX_FILE, "r", encoding="utf-8") as f:
            outbox = json.load(f)
        
        failure = {
            "task_id": task_id,
            "status": "failed",
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        outbox.append(failure)
        
        with open(OUTBOX_FILE, "w", encoding="utf-8") as f:
            json.dump(outbox, f, indent=2)
        
        return {"success": True, "message": f"Task {task_id} failed: {reason}"}
