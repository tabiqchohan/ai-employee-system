# AI Employee System - Vault Sync Architecture

## Overview
This document details the Vault Sync system for Cloud ↔ Local delegation with proper task flow and synchronization.

## Directory Structure
```
├── Needs_Action/
│   ├── email/              # Email tasks for triage
│   ├── social/             # Social media tasks
│   ├── accounting/         # Accounting tasks
│   ├── whatsapp/           # WhatsApp message tasks
│   └── payment/            # Payment tasks
├── In_Progress/
│   ├── cloud/              # Tasks claimed by Cloud agent
│   └── local/              # Tasks claimed by Local agent
├── Pending_Approval/
│   ├── email/              # Email drafts awaiting approval
│   ├── social/             # Social media drafts awaiting approval
│   ├── accounting/         # Accounting updates awaiting approval
│   ├── whatsapp/           # WhatsApp message drafts awaiting approval
│   └── payment/            # Payment instruction drafts awaiting approval
├── Plans/
│   ├── email/              # Planned email actions
│   ├── social/             # Planned social media actions
│   ├── accounting/         # Planned accounting actions
│   ├── whatsapp/           # Planned WhatsApp actions
│   └── payment/            # Planned payment actions
├── Updates/                # Updates from Cloud agent only (no secrets)
├── Done/                   # Completed actions
├── Dashboard.md            # Single-writer: Local agent only
└── Vault_Sync/
    ├── cloud_state.json    # Cloud agent state tracking
    ├── local_state.json    # Local agent state tracking
    └── sync_log.md         # Git-based sync logs
```

## Core Rules

### 1. Claim-by-Move Rule
- First agent to move a file from `Needs_Action/<domain>/` to `In_Progress/<agent>/` owns it
- This prevents race conditions where multiple agents process the same task
- Implemented with atomic file system operations

### 2. Single-Writer Rule for Dashboard.md
- Only Local agent writes to Dashboard.md
- Cloud agent creates updates in Updates/ directory
- Local agent periodically merges Updates/ into Dashboard.md
- Prevents conflicts during simultaneous cloud/local operations

### 3. Git-Based Sync
- Git repository manages synchronization between Cloud and Local
- Each agent commits and pushes/pulls for synchronization
- Conflict resolution through structured file flow rather than merge conflicts
- Automated git operations included in agent scripts

## Task Flow Process

### 1. Task Ingestion
```
External Input → Needs_Action/<domain>/ → Available for claiming
```

### 2. Task Claiming
```
Needs_Action/<domain>/task_file → Atomic move to → In_Progress/<agent>/task_file
```

### 3. Task Processing
```
In_Progress/<agent>/task_file → Process → Pending_Approval/<domain>/draft_file (if draft) OR Done/
```

### 4. Approval Process (Local Agent Only)
```
Pending_Approval/<domain>/draft_file → Review and Execute → Done/
```

### 5. Dashboard Updates
```
Updates/ → Merged periodicially by Local agent → Dashboard.md
```

## Security Considerations

### 1. No Cross-Agent Interference
- Each agent works only in their assigned directories
- Claim-by-move prevents double-processing
- File permissions enforce directory ownership

### 2. Secret Isolation
- Cloud agent never accesses credentials
- Local agent handles all secret operations
- Updates/ directory contains no secrets

### 3. Atomic Operations
- File moves are atomic to prevent race conditions
- State files track processing status
- Recovery mechanisms for interrupted operations

## Git Sync Strategy

### 1. Commit Strategy
- Each agent commits their own files
- Cloud agent commits to Updates/ and state tracking
- Local agent commits to Dashboard.md, Done/, and state tracking

### 2. Pull/Push Frequency
- Both agents sync regularly (every 30 seconds minimum)
- Conflict detection for simultaneous changes
- Automatic resolution where possible

### 3. Conflict Prevention
- Structured file flow prevents most conflicts
- Dashboard.md single-writer rule
- Directory isolation between agents

## Implementation Details

### State Management
- JSON state files track agent progress
- Prevent duplicate processing
- Enable recovery from failures

### Error Handling
- Retry mechanisms for failed operations
- Logging for debugging and monitoring
- Graceful degradation when git sync fails

### Monitoring
- Sync status tracking
- Task processing times
- Error rate monitoring
```