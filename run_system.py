#!/usr/bin/env python3
"""
Script to run the Platinum Tier AI Employee system with both Cloud and Local agents
"""
import os
import sys
import threading
import time
from pathlib import Path

def ensure_directories():
    """Ensure all necessary directories exist"""
    # Domain-specific Needs_Action directories
    needs_action_domains = ["email", "social", "accounting", "whatsapp", "payment"]
    for domain in needs_action_domains:
        (Path("Needs_Action") / domain).mkdir(parents=True, exist_ok=True)

    # In_Progress directories
    (Path("In_Progress") / "cloud").mkdir(parents=True, exist_ok=True)
    (Path("In_Progress") / "local").mkdir(parents=True, exist_ok=True)

    # Pending_Approval directories
    for domain in needs_action_domains:
        (Path("Pending_Approval") / domain).mkdir(parents=True, exist_ok=True)

    # Plans directories
    for domain in needs_action_domains:
        (Path("Plans") / domain).mkdir(parents=True, exist_ok=True)

    # Other necessary directories
    Path("Updates").mkdir(parents=True, exist_ok=True)
    Path("Done").mkdir(parents=True, exist_ok=True)
    Path("Logs").mkdir(parents=True, exist_ok=True)
    Path("Vault_Sync").mkdir(parents=True, exist_ok=True)

def run_cloud_agent():
    """Run the cloud agent in a separate thread"""
    try:
        import cloud_main
        print("Starting Cloud Agent...")
        cloud_main.main()
    except KeyboardInterrupt:
        print("Cloud Agent stopped by user")
    except Exception as e:
        print(f"Cloud Agent error: {e}")

def run_local_agent():
    """Run the local agent in a separate thread"""
    try:
        import local_main
        print("Starting Local Agent...")
        local_main.main()
    except KeyboardInterrupt:
        print("Local Agent stopped by user")
    except Exception as e:
        print(f"Local Agent error: {e}")

def create_demo_task():
    """Create a demo task to test the system"""
    import yaml
    from datetime import datetime

    # Create a demo email task
    task_content = """---
type: email
subject: Demo Task - A2A Communication Test
body: This is a demonstration of the A2A (Agent-to-Agent) communication system between Cloud and Local agents. Cloud agent should process this and send an approval request to Local agent.
recipient: demo@example.com
priority: normal
---
This is the body of a demo task for the Platinum Tier AI Employee system.
"""

    task_filename = f"demo_task_{int(datetime.now().timestamp())}.txt"
    demo_task_path = Path("Needs_Action") / "email" / task_filename

    with open(demo_task_path, 'w', encoding='utf-8') as f:
        f.write(task_content)

    print(f"Demo task created: {demo_task_path}")

if __name__ == "__main__":
    print("Starting Platinum Tier AI Employee System")
    print("==========================================")
    print("Cloud Agent: Processes tasks and sends approval requests via A2A")
    print("Local Agent: Receives approval requests and executes tasks with credentials")
    print("A2A Communication: Direct messaging between agents with Vault fallback")
    print("")

    # Ensure directories exist
    ensure_directories()

    # Create a demo task to see the system in action
    create_demo_task()

    print("Starting Cloud and Local agents...")
    print("Press Ctrl+C to stop the system")
    print("")

    # Create threads for both agents
    cloud_thread = threading.Thread(target=run_cloud_agent, daemon=True)
    local_thread = threading.Thread(target=run_local_agent, daemon=True)

    # Start both threads
    cloud_thread.start()
    local_thread.start()

    try:
        # Keep the main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Platinum Tier AI Employee System...")
        sys.exit(0)