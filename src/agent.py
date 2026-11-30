import sys
import os
import time
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import calendar
from src import store
from src.pigeonrelay_client import PigeonRelaySimulator
from src.guardrails import validate_action, check_intent_safety
from src.parser import safe_parse_email

MAX_ROUNDS = 2

def run_agent(cycles=1):
    print("--- Jarvis Agent Starting (Watch Mode) ---")
    pr = PigeonRelaySimulator()
    
    for i in range(cycles):
        if os.path.exists("STOP_AGENT.txt"):
            print("\n[KILL SWITCH ACTIVATED] Halting immediately.")
            store.audit_log("KILL_SWITCH", "SYSTEM", "HALT", "STOP_AGENT.txt detected")
            break
            
        print(f"\n--- Cycle {i+1}/{cycles} ---")
        inbox = pr.check_inbox()
        store.audit_log("CHECK_INBOX", "SYSTEM", "SUCCESS", f"Found {len(inbox)} tasks.")
        
        if not inbox:
            print("Inbox empty. Nothing to do.")
        else:
            for task in inbox:
                task_id = task.get("task_id")
                subject = task.get("subject", "")
                raw_body = task.get("body", "")
                from_peer = task.get("from_peer", "")
                
                if store.has_message_been_sent(task_id):
                    print(f"Task {task_id} already processed. Skipping.")
                    continue
                    
                print(f"Processing task: {task_id}")
                
                # --- THE MISSING LINK: SANITIZE INPUT ---
                # Force the raw body through the safe parser to strip HTML injections
                safe_body = safe_parse_email(raw_body)
                
                # If the parser blocked it (e.g., HTML-only email), stop immediately
                if "SECURITY BLOCK" in safe_body or "ERROR parsing" in safe_body:
                    print(f"-> BLOCKED by parser: {safe_body}")
                    store.audit_log("PARSER_BLOCK", task_id, "BLOCKED", safe_body)
                    store.mark_message_as_sent(task_id)
                    continue

                # --- RISK ELIMINATION: INTENT FILTER ---
                intent_safe, intent_msg = check_intent_safety(subject, safe_body)
                if not intent_safe:
                    print(f"-> BLOCKED by intent filter: {intent_msg}")
                    store.audit_log("INTENT_BLOCK", task_id, "BLOCKED", intent_msg)
                    store.mark_message_as_sent(task_id)
                    continue

                current_state = store.get_negotiation_state(task_id)
                current_round = current_state.get("round", 0) if current_state else 0
                
                if current_round >= MAX_ROUNDS:
                    print(f"-> BLOCKED: Max negotiation rounds ({MAX_ROUNDS}) reached. Escalating.")
                    pr.fail_task(task_id, f"Max rounds reached. Escalating to human.")
                    store.log_escalation(task_id, "Max rounds reached")
                    store.audit_log("ESCALATE", task_id, "BLOCKED", "Max rounds reached")
                    store.mark_message_as_sent(task_id)
                    continue

                store.audit_log("PROCESS_START", task_id, "STARTED", subject)
                
                peer_safe, peer_msg = validate_action("SEND_REPLY", {"to": from_peer})
                if not peer_safe:
                    print(f"-> BLOCKED by guardrails: {peer_msg}")
                    store.audit_log("GUARDRAIL_BLOCK", task_id, "BLOCKED", peer_msg)
                    store.mark_message_as_sent(task_id)
                    continue

                if "accept" in safe_body.lower() and "14:00" in safe_body.lower():
                    req_start = "2026-11-30T14:00:00Z"
                    req_end = "2026-11-30T16:00:00Z"
                    is_available, _ = calendar.check_availability(req_start, req_end)
                    
                    if is_available:
                        time_safe, time_msg = validate_action("BOOK_EVENT", {"start": req_start})
                        if not time_safe:
                            print(f"-> BLOCKED by guardrails: {time_msg}")
                            store.audit_log("GUARDRAIL_BLOCK", task_id, "BLOCKED", time_msg)
                            store.mark_message_as_sent(task_id)
                            continue

                        calendar.book_event("Project Sync", req_start, req_end, [from_peer])
                        reply = f"Confirmed. Booked from {req_start} to {req_end}."
                        pr.complete_task(task_id, reply)
                        store.mark_message_as_sent(task_id)
                        store.update_negotiation_state(task_id, current_round + 1, "ACCEPTED", {"time": req_start})
                        store.audit_log("BOOK_EVENT", task_id, "SUCCESS", reply)
                        print(f"-> SUCCESS: {reply}")
                        
                elif "10:00" in safe_body.lower():
                    req_start = "2026-11-30T10:00:00Z"
                    req_end = "2026-11-30T11:00:00Z"
                    is_available, conflict = calendar.check_availability(req_start, req_end)
                    
                    if not is_available:
                        free_slot = calendar.get_suggested_free_slot()
                        reply = f"Conflict at {req_start}. How about: {free_slot}?"
                        pr.complete_task(task_id, reply)
                        store.mark_message_as_sent(task_id)
                        store.update_negotiation_state(task_id, current_round + 1, "COUNTER_PROPOSED", {"suggested": free_slot})
                        store.audit_log("COUNTER_PROPOSE", task_id, "SENT", reply)
                        print(f"-> Counter-proposed (Round {current_round + 1}): {reply}")

        if i < cycles - 1:
            print("Sleeping 3 seconds before next cycle...")
            time.sleep(3)

    print("\n--- Agent Run Finished ---")

if __name__ == "__main__":
    run_agent(cycles=5)
