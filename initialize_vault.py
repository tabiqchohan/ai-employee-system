#!/usr/bin/env python3
"""
Initialize the complete AI Employee Vault structure
"""
import os
from pathlib import Path

def initialize_vault_structure():
    """Create all necessary directories for the vault system"""

    # Domain types
    domains = ["email", "social", "accounting", "whatsapp", "payment"]

    # Create all necessary directories
    directories_to_create = [
        # Main workflow directories
        "Needs_Action",
        "In_Progress/cloud",
        "In_Progress/local",
        "Pending_Approval",
        "Plans",
        "Updates",
        "Done",
        "Logs",
        "Vault_Sync",
    ]

    # Add domain-specific subdirectories
    for domain in domains:
        directories_to_create.extend([
            f"Needs_Action/{domain}",
            f"Pending_Approval/{domain}",
            f"Plans/{domain}",
        ])

    # Create all directories
    for directory in directories_to_create:
        dir_path = Path(directory)
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {directory}")

    # Create initial state files
    import json
    from datetime import datetime

    cloud_state = {
        "last_sync": datetime.now().isoformat(),
        "last_task_processed": None,
        "active_tasks": [],
        "stats": {
            "tasks_processed": 0,
            "drafts_created": 0,
            "errors": 0
        }
    }

    local_state = {
        "last_sync": datetime.now().isoformat(),
        "last_task_processed": None,
        "active_tasks": [],
        "stats": {
            "tasks_approved": 0,
            "actions_executed": 0,
            "dashboard_updates": 0,
            "errors": 0
        }
    }

    # Write state files
    with open("Vault_Sync/cloud_state.json", "w") as f:
        json.dump(cloud_state, f, indent=2)

    with open("Vault_Sync/local_state.json", "w") as f:
        json.dump(local_state, f, indent=2)

    # Create sync log
    sync_log_content = f"""# Vault Sync Log
Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Format
- Timestamp
- Agent (Cloud/Local)
- Action
- Status
- Details

## Example Entry
```
[2024-01-01 12:00:00] Cloud Agent: Sync started - Pulling changes
[2024-01-01 12:00:05] Cloud Agent: Pull successful - 3 files updated
[2024-01-01 12:00:10] Cloud Agent: Processing Needs_Action/email/task1.txt
[2024-01-01 12:00:15] Cloud Agent: Claimed task - moved to In_Progress/cloud/
[2024-01-01 12:00:20] Cloud Agent: Draft created - Pending_Approval/email/draft1.txt
[2024-01-01 12:00:25] Cloud Agent: Sync completed - Pushed changes
```
"""
    with open("Vault_Sync/sync_log.md", "w") as f:
        f.write(sync_log_content)

    print("Created state files and sync log")

    # Create basic Dashboard.md if it doesn't exist
    dashboard_content = """# Platinum Tier Personal AI Employee Dashboard

## System Status
- Cloud Agent: [Status]
- Local Agent: [Status]
- Last Sync: [Timestamp]

## Task Overview
### Needs Action
- Count: [Number of tasks]

### In Progress
#### Cloud
- Count: [Number of tasks]

#### Local
- Count: [Number of tasks]

### Pending Approval
#### Email
- Count: [Number of tasks]

#### Social
- Count: [Number of tasks]

#### Accounting
- Count: [Number of tasks]

#### WhatsApp
- Count: [Number of tasks]

#### Payment
- Count: [Number of tasks]

### Completed Today
- Count: [Number of tasks]

## Recent Activity
"""

    if not Path("Dashboard.md").exists():
        with open("Dashboard.md", "w") as f:
            f.write(dashboard_content)
        print("Created initial Dashboard.md")

    print("\nAI Employee Vault structure initialized successfully!")
    print("\nDirectory Structure:")
    print("+- Needs_Action/           # Tasks needing attention")
    for domain in domains:
        print(f"    +-- {domain}/              # {domain.capitalize()} tasks")
    print("+- In_Progress/          # Claimed tasks")
    print("    +-- cloud/            # Tasks claimed by Cloud agent")
    print("    +-- local/            # Tasks claimed by Local agent")
    print("+- Pending_Approval/     # Tasks awaiting approval")
    for domain in domains:
        print(f"    +-- {domain}/              # {domain.capitalize()} drafts for approval")
    print("+- Plans/                # Planned actions")
    for domain in domains:
        print(f"    +-- {domain}/              # Planned {domain} actions")
    print("+- Updates/              # Updates from Cloud (draft-only)")
    print("+- Done/                 # Completed actions")
    print("+- Logs/                 # System logs")
    print("+- Vault_Sync/           # Sync state and logs")
    print("    +-- cloud_state.json  # Cloud agent state")
    print("    +-- local_state.json  # Local agent state")
    print("    +-- sync_log.md      # Git sync logs")
    print("+- Dashboard.md         # Single-writer: Local agent only")
    print("+- cloud_main.py        # Cloud agent (draft-only)")
    print("+- local_main.py        # Local agent (approval/execution)")


if __name__ == "__main__":
    initialize_vault_structure()