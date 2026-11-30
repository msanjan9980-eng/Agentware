import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple

CALENDAR_FILE = "mock_calendar.json"

def load_calendar() -> Dict:
    """Load the mock calendar from JSON."""
    if not os.path.exists(CALENDAR_FILE):
        raise FileNotFoundError(f"Calendar file not found: {CALENDAR_FILE}")
    with open(CALENDAR_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_calendar(data: Dict) -> None:
    """Save the mock calendar to JSON."""
    with open(CALENDAR_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def parse_time(time_str: str) -> datetime:
    """Parse ISO 8601 time string to datetime object."""
    return datetime.fromisoformat(time_str.replace("Z", "+00:00"))

def check_availability(start_time: str, end_time: str) -> Tuple[bool, Optional[Dict]]:
    """
    Check if a given time slot is available.
    Returns (is_available, conflicting_event_if_any).
    """
    calendar = load_calendar()
    proposed_start = parse_time(start_time)
    proposed_end = parse_time(end_time)

    for event in calendar.get("booked_events", []):
        existing_start = parse_time(event["start"])
        existing_end = parse_time(event["end"])

        # Check for overlap
        if proposed_start < existing_end and proposed_end > existing_start:
            return False, event

    return True, None

def book_event(title: str, start_time: str, end_time: str, participants: List[str]) -> str:
    """
    Book a new event in the mock calendar.
    Returns the new event ID.
    """
    calendar = load_calendar()
    
    # Generate a simple unique ID
    event_id = f"evt_{len(calendar['booked_events']) + 1:03d}"
    
    new_event = {
        "id": event_id,
        "title": title,
        "start": start_time,
        "end": end_time,
        "participants": participants
    }
    
    calendar["booked_events"].append(new_event)
    save_calendar(calendar)
    
    return event_id

def get_suggested_free_slot() -> Optional[str]:
    """Get the next available free slot from default_free_slots."""
    calendar = load_calendar()
    free_slots = calendar.get("default_free_slots", [])
    return free_slots[0] if free_slots else None
