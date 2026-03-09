# A2A (Agent-to-Agent) Communication Architecture Plan

## Overview
This document outlines the architecture for replacing Vault-based delegation with direct Agent-to-Agent (A2A) communication between Cloud and Local agents, while maintaining audit records in Vault and ensuring security rules are preserved.

## A2A Communication System

### Core Components
- **A2A Message Broker**: Direct communication channel between Cloud and Local agents
- **Message Format**: Standardized format for A2A communication
- **Fallback System**: Reverts to Vault-based communication if A2A fails
- **Audit Layer**: Maintains Vault as audit record only

### Message Types
- **Approval Requests**: Cloud → Local (request for approval)
- **Approval Responses**: Local → Cloud (approval decision)
- **Status Updates**: Bidirectional (task status updates)
- **Heartbeat**: Bidirectional (health monitoring)

### Security Architecture
- **Cloud Agent**: Draft-only operations, no secret access
- **Local Agent**: Approval and execution, full credential access
- **A2A Channel**: Encrypted communication
- **Fallback Mechanism**: Maintains Vault-based communication as backup

## Migration Strategy

### Phase 1: A2A Implementation
- Implement A2A messaging system
- Maintain Vault logging for audit
- Preserve security rules

### Phase 2: Fallback Testing
- Test A2A failure scenarios
- Verify fallback to Vault functionality
- Ensure audit continuity

### Phase 3: Gradual Migration
- Switch primary communication to A2A
- Keep Vault for audit purposes only
- Monitor performance and reliability

## A2A Message Format

### Approval Request (Cloud → Local)
```
{
  "type": "approval_request",
  "task_id": "unique_task_id",
  "domain": "email|social|accounting|whatsapp|payment",
  "action_type": "draft_created|update_needed",
  "content": { ... draft_content ... },
  "timestamp": "ISO8601_timestamp",
  "signature": "digital_signature"
}
```

### Approval Response (Local → Cloud)
```
{
  "type": "approval_response",
  "task_id": "unique_task_id",
  "status": "approved|rejected|needs_changes",
  "approver": "local_agent_id",
  "timestamp": "ISO8601_timestamp",
  "execution_result": { ... execution_details ... }
}
```

## Security Rules Preservation

### Cloud Agent Restrictions
- Draft-only operations
- No access to credentials/secrets
- Cannot execute final actions
- Can only send approval requests

### Local Agent Permissions
- Approval decisions
- Execution with credentials
- Can respond to approval requests
- Handles all secret operations

## Fallback Mechanism

### A2A Failure Detection
- Connection timeouts
- Message delivery failures
- Health check failures
- Agent unresponsiveness

### Fallback Process
1. A2A failure detected → Switch to Vault-based communication
2. Messages written to appropriate Vault directories
3. Agents continue operation using Vault sync
4. Monitor A2A recovery
5. Switch back to A2A when stable

## Audit Requirements

### Vault as Audit Record
- All A2A communications logged in Vault
- Timestamps and signatures preserved
- Fallback communications also logged
- Compliance and tracking maintained