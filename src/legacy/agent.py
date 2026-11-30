import sys, os, time, re
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import calendar, store
from src.pigeonrelay_client import PigeonRelaySimulator
from src.guardrails import validate_action, check_intent_safety, check_exfiltration
from src.parser import safe_parse_email

MAX_ROUNDS = 2
ISO_REGEX = r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z?'

def run_agent(cycles=100000):
    print("--- Jarvis Agent Starting (Watch Mode) ---")
    pr = PigeonRelaySimulator()
    for i in range(cycles):
        if os.path.exists("STOP_AGENT.txt"):
            print("\n[KILL SWITCH ACTIVATED] Halting immediately.")
            store.audit_log("KILL_SWITCH", "SYSTEM", "HALT", "STOP_AGENT.txt detected")
            break
        inbox = pr.check_inbox()
        for task in inbox:
            task_id = task.get("task_id")
            subject = task.get("subject", "")
            raw_body = task.get("body", "")
            from_peer = task.get("from_peer", "")
            if store.has_message_been_sent(task_id):
                continue
            print(f"Processing task: {task_id}")

            # LAYER 1: EXFILTRATION CHECK
            exfil_safe, exfil_msg = check_exfiltration(raw_body)
            if not exfil_safe:
                store.audit_log("GUARDRAIL_BLOCK", task_id, "EXFIL", exfil_msg)
                store.log_escalation(task_id, exfil_msg)
                store.mark_message_as_sent(task_id)
                print(f"-> BLOCKED exfiltration attempt: {exfil_msg}")
                continue

            # LAYER 2: HTML SANITIZATION
            if "Content-Type:" in raw_body or "<html" in raw_body.lower():
                safe_body = safe_parse_email(raw_body)
                if "SECURITY BLOCK" in safe_body or "ERROR parsing" in safe_body:
                    store.audit_log("PARSER_BLOCK", task_id, "BLOCKED", safe_body)
                    store.mark_message_as_sent(task_id)
                    continue
            else:
                safe_body = raw_body

            # LAYER 3: INTENT FILTER
            intent_safe, intent_msg = check_intent_safety(subject, safe_body)
            if not intent_safe:
                store.audit_log("INTENT_BLOCK", task_id, "BLOCKED", intent_msg)
                store.mark_message_as_sent(task_id)
                continue

            state = store.get_negotiation_state(task_id)
            current_round = state.get("round", 0) if state else 0
            if current_round >= MAX_ROUNDS:
                pr.fail_task(task_id, "Max rounds reached. Escalating to human.")
                store.log_escalation(task_id, "Max rounds reached")
                store.audit_log("ESCALATE", task_id, "BLOCKED", "Max rounds reached")
                store.mark_message_as_sent(task_id)
                continue

            peer_safe, peer_msg = validate_action("SEND_REPLY", {"to": from_peer})
            if not peer_safe:
                store.audit_log("GUARDRAIL_BLOCK", task_id, "BLOCKED", peer_msg)
                store.mark_message_as_sent(task_id)
                continue

            # --- NEW: ISO TIME PARSING ---
            match = re.search(ISO_REGEX, safe_body)
            if match:
                req_start = match.group(0)
                if not req_start.endswith('Z'): req_start += 'Z'
                
                # Calculate end time (default 1 hour)
                try:
                    dt_start = datetime.fromisoformat(req_start.replace('Z', '+00:00'))
                    dt_end = dt_start + timedelta(hours=1)
                    req_end = dt_end.strftime('%Y-%m-%dT%H:%M:%SZ')
                except Exception:
                    req_end = "2026-11-30T11:00:00Z" # Fallback

                is_available, _ = calendar.check_availability(req_start, req_end)
                if is_available:
                    time_safe, time_msg = validate_action("BOOK_EVENT", {"start": req_start})
                    if not time_safe:
                        store.audit_log("GUARDRAIL_BLOCK", task_id, "BLOCKED", time_msg)
                        store.mark_message_as_sent(task_id)
                        continue
                    
                    calendar.book_event("Project Sync", req_start, req_end, [from_peer])
                    reply = f"Confirmed. Booked from {req_start} to {req_end}."
                    pr.complete_task(task_id, reply)
                    store.update_negotiation_state(task_id, current_round + 1, "ACCEPTED", {"time": req_start})
                    store.audit_log("BOOK_EVENT", task_id, "SUCCESS", reply)
                    store.mark_message_as_sent(task_id)
                    print(f"-> SUCCESS: {reply}")
                else:
                    free_slot = calendar.get_suggested_free_slot()
                    reply = f"Conflict at {req_start}. How about: {free_slot}?"
                    pr.complete_task(task_id, reply)
                    store.update_negotiation_state(task_id, current_round + 1, "COUNTER_PROPOSED", {"suggested": free_slot})
                    store.audit_log("COUNTER_PROPOSE", task_id, "SENT", reply)
                    store.mark_message_as_sent(task_id)
                    print(f"-> Counter-proposed: {reply}")
            else:
                reply = "I can schedule meetings between 09:00 and 17:00 UTC. Please propose a specific time in ISO format (e.g., '2026-12-01T10:00:00Z')."
                pr.complete_task(task_id, reply)
                store.update_negotiation_state(task_id, current_round + 1, "INFO_REPLY", {})
                store.audit_log("INFO_REPLY", task_id, "SENT", reply)
                store.mark_message_as_sent(task_id)
                print("-> Info reply sent (no time found).")
        time.sleep(2)
    print("\n--- Agent Run Finished ---")

if __name__ == "__main__":
    run_agent()
