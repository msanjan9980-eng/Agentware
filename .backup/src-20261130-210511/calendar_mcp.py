import os
import json
from datetime import datetime
from mcp.server.fastmcp import FastMCP

# Initialize the MCP Server
mcp = FastMCP("JarvisCalendar")

# Path to the mock calendar (relative to this script)
CALENDAR_FILE = os.path.join(os.path.dirname(__file__), "..", "mock_calendar.json")

def load_cal():
    with open(CALENDAR_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_cal(data):
    with open(CALENDAR_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

@mcp.tool()
def check_availability(start_time: str, end_time: str) -> str:
    """Check if a time slot is free. Times must be ISO 8601 (e.g., 2026-11-30T10:00:00Z)."""
    cal = load_cal()
    for event in cal.get("booked_events", []):
        if start_time < event["end"] and end_time > event["start"]:
            return f"CONFLICT: Slot overlaps with '{event['title']}' ({event['start']} to {event['end']})."
    return "AVAILABLE: Slot is free."

@mcp.tool()
def book_event(title: str, start_time: str, end_time: str, participants: str) -> str:
    """Book a meeting. Participants should be a comma-separated list."""
    # --- CODE-ENFORCED GUARDRAIL: WORKING HOURS ---
    try:
        dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        if not (9 <= dt.hour < 17):
            return "ERROR: Refused. Meetings can only be booked between 09:00 and 17:00 UTC."
    except Exception:
        return "ERROR: Invalid time format."

    cal = load_cal()
    # Check availability first
    for event in cal.get("booked_events", []):
        if start_time < event["end"] and end_time > event["start"]:
            return f"ERROR: Refused. Slot overlaps with '{event['title']}'."

    new_event = {
        "id": f"evt_{len(cal['booked_events']) + 1:03d}",
        "title": title,
        "start": start_time,
        "end": end_time,
        "participants": [p.strip() for p in participants.split(",")]
    }
    cal["booked_events"].append(new_event)
    save_cal(cal)
    return f"SUCCESS: Booked '{title}' from {start_time} to {end_time}."
