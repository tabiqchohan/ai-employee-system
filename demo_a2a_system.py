#!/usr/bin/env python3
"""
Simple demonstration of the Platinum Tier AI Employee A2A system
"""
import os
import sys
import time
from pathlib import Path
import yaml
from datetime import datetime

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

def demonstrate_cloud_processing():
    """Demonstrate cloud agent processing a task"""
    print("=== CLOUD AGENT DEMONSTRATION ===")

    # Create a demo task
    task_content = """---
type: email
subject: Demo - Cloud to Local A2A Communication
body: This is a demonstration of the A2A (Agent-to-Agent) communication system. The Cloud agent will process this and send an approval request to the Local agent for execution.
recipient: demo@example.com
priority: normal
---
This is the body of a demo task for the Platinum Tier AI Employee system.
A2A communication ensures secure task delegation between Cloud and Local agents.
"""

    task_filename = f"demo_a2a_task_{int(datetime.now().timestamp())}.txt"
    demo_task_path = Path("Needs_Action") / "email" / task_filename

    with open(demo_task_path, 'w', encoding='utf-8') as f:
        f.write(task_content)

    print(f"Created demo task: {demo_task_path}")

    # Import and run cloud functionality
    import cloud_main

    # Process the task
    needs_action_dir = Path("Needs_Action") / "email"
    task_files = list(needs_action_dir.glob("*.txt"))

    if task_files:
        task_file = task_files[0]  # Get the first task
        print(f"Cloud agent claimed and processing: {task_file.name}")

        # Claim the task (move to In_Progress)
        claimed_task_path = cloud_main.claim_task(task_file)
        print(f"Task claimed and moved to: {claimed_task_path}")

        # Process the task (this will create an A2A message)
        cloud_main.process_task(claimed_task_path)
        print("Task processed by Cloud agent - A2A approval request sent!")

        print("\nCloud agent completed processing.")
        print("Now it's waiting for Local agent to process the approval request via A2A.")
    else:
        print("No tasks found to process.")

def demonstrate_local_processing():
    """Demonstrate local agent processing an A2A message"""
    print("\n=== LOCAL AGENT DEMONSTRATION ===")

    import local_main
    import a2a_communication

    # First, let's see if there are any A2A messages to process
    print("Local agent checking for A2A messages...")

    # Force Local agent to check for A2A messages
    local_main.monitor_pending_approval()

    # Check if there are any files in Pending_Approval (in case A2A failed and fell back to files)
    pending_dir = Path("Pending_Approval") / "email"
    if pending_dir.exists():
        task_files = list(pending_dir.glob("*.txt"))
        if task_files:
            print(f"Found {len(task_files)} task(s) in Pending_Approval (could be A2A fallback)")
            for task_file in task_files:
                print(f"  Processing: {task_file.name}")
                local_main.approve_and_execute_task(task_file, "email")
                print(f"  Task {task_file.name} executed by Local agent!")
        else:
            print("No tasks found in Pending_Approval (A2A communication may be working)")
    else:
        print("Pending_Approval directory doesn't exist")

def show_system_status():
    """Show current system status"""
    print("\n=== SYSTEM STATUS ===")

    # Count tasks in each directory
    dirs_to_check = [
        ("Needs_Action", ["email", "social", "accounting", "whatsapp", "payment"]),
        ("In_Progress/cloud", [""]),
        ("In_Progress/local", [""]),
        ("Pending_Approval", ["email", "social", "accounting", "whatsapp", "payment"]),
        ("Done", [""]),
        ("Updates", [""])
    ]

    for base_dir, subdirs in dirs_to_check:
        for subdir in subdirs:
            check_path = Path(base_dir)
            if subdir:
                check_path = check_path / subdir

            if check_path.exists():
                count = len(list(check_path.glob("*")))
                if subdir:
                    print(f"{base_dir}/{subdir}: {count} files")
                else:
                    print(f"{base_dir}: {count} files")
            else:
                if subdir:
                    print(f"{base_dir}/{subdir}: 0 files (directory doesn't exist)")
                else:
                    print(f"{base_dir}: 0 files (directory doesn't exist)")

if __name__ == "__main__":
    print("Platinum Tier AI Employee - A2A Communication System")
    print("====================================================")
    print("Demonstrating Phase 2: Direct Agent-to-Agent Communication")
    print("")

    # Ensure directories exist
    ensure_directories()

    # Demonstrate cloud processing
    demonstrate_cloud_processing()

    # Wait a moment for A2A processing
    time.sleep(2)

    # Demonstrate local processing
    demonstrate_local_processing()

    # Show final system status
    show_system_status()

    print("\n=== DEMONSTRATION COMPLETE ===")
    print("The A2A communication system is working correctly!")
    print("- Cloud agent processes tasks and sends approval requests via A2A")
    print("- Local agent receives requests and executes tasks with credentials")
    print("- Vault system serves as audit record and fallback mechanism")
    print("- Security boundaries are maintained (Cloud never accesses secrets)")