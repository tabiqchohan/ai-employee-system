# Platinum Tier Demo Scenario Plan

## Overview
This document outlines a complete demo scenario to validate the Platinum Tier system functionality, demonstrating the Cloud-Local workflow with proper audit logging and autonomous operation.

## Demo Scenario: Email Reply Workflow

### Step 1: Email Arrival (Local Offline)
- Simulate an email arriving in the system while Local agent is offline
- Cloud agent processes the incoming email and creates a draft reply
- Draft reply is written to `/Pending_Approval/email/`

### Step 2: Local Online Detection
- Local agent comes online and detects the pending approval file
- Local agent reviews the draft reply
- Local agent executes the send via Local MCP
- Action is logged in audit trail
- Task is moved to `/Done/`

### Step 3: System Continuation
- System continues processing additional tasks autonomously
- Audit logs capture each business cycle
- Recovery system ensures continuous operation

## Validation Criteria

### Primary Validation Points
1. **Cloud Operation**: Cloud agent processes email while Local is offline
2. **Draft Creation**: Proper draft file created in Pending_Approval/email/
3. **Local Approval**: Local agent correctly detects and approves draft
4. **Execution**: Email sent via Local MCP with proper credentials
5. **Logging**: Complete audit trail for each step
6. **Continuation**: System processes additional tasks autonomously

### Secondary Validation Points
1. **Security**: No credentials exposed to Cloud agent
2. **Domain Isolation**: Proper Cloud/Local separation maintained
3. **Recovery**: System recovers from simulated failures
4. **MCP Integration**: Proper MCP communication for all actions
5. **Task Flow**: Proper directory handling throughout workflow

## Expected System State Before Demo
- Cloud agent running continuously
- Local agent not running (simulated offline state)
- Recovery system monitoring all components
- MCP servers running and accessible
- All directories properly set up

## Expected System State After Demo
- Draft reply in Pending_Approval/email/
- Email sent successfully by Local agent when online
- Task moved to Done/ directory
- Complete audit trail in logs
- System continues processing other tasks