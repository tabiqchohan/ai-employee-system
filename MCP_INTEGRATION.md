# MCP (Managed Control Plane) Integration for Platinum Tier

## Overview
This document details the MCP integration with the AI Employee system's Platinum Tier, implementing a two-tier architecture where Cloud MCP handles draft operations and Local MCP handles execution of final actions.

## Architecture

### Cloud MCP (Draft-Only Operations)
- **Purpose**: Handles draft creation for all task types
- **Operations**:
  - Draft emails (no sending)
  - Draft social media posts (no posting)
  - Draft Odoo accounting entries (no execution)
  - Draft WhatsApp messages (no sending)
  - Draft payment instructions (no execution)
- **Access**: No access to sensitive credentials
- **Security**: Draft-only, no execution capabilities

### Local MCP (Execution Operations)
- **Purpose**: Handles approval and execution of final actions
- **Operations**:
  - Send emails using SMTP credentials
  - Post to social media using API keys
  - Execute payments using payment gateway
  - Execute accounting entries in Odoo
  - Send WhatsApp messages using tokens
- **Access**: Full access to sensitive credentials
- **Security**: Execution-only, runs on secure local workstation

## MCP Client Implementation

### Cloud MCP Client (`mcp_client.py`)
```python
# Cloud MCP - Draft Only
cloud_mcp = MCPServerClient("cloud")
cloud_mcp.draft_email(subject, recipient, body)
cloud_mcp.draft_social_post(platform, content, hashtags)
cloud_mcp.draft_accounting_entry(transaction_type, amount, description, account)
```

### Local MCP Client (`mcp_client.py`)
```python
# Local MCP - Execution Only
local_mcp = MCPServerClient("local")
local_mcp.send_email(email_id, subject, recipient, body)
local_mcp.post_social_media(post_id, platform, content, hashtags)
local_mcp.execute_payment(payment_id, amount, recipient, description)
local_mcp.execute_accounting_entry(entry_id, transaction_type, amount, description, account)
```

## Workflow Implementation

### 1. When Cloud drafts an action:
1. **Process Task**: Cloud agent processes task from `Needs_Action/<domain>/`
2. **Create Draft**: Draft is created using Cloud MCP client
3. **Write File**: Draft file is written to `/Pending_Approval/<domain>/`
4. **MCP Integration**: Draft is also sent to Cloud MCP for additional processing/logging

### 2. When Local detects file:
1. **File Detection**: Local agent detects file in `/Pending_Approval/<domain>/`
2. **Approval**: Local agent approves the action (with human oversight if needed)
3. **Execute via MCP**: Action is executed using Local MCP client
4. **Log Completion**: Completion is logged in both system logs and MCP logs
5. **Move Task**: Task is moved to `/Done/` directory

## MCP Integration Points

### Cloud Agent (`cloud_main.py`)
- **Email Draft**: `process_email_draft()` → `cloud_mcp.draft_email()`
- **Social Draft**: `process_social_post_draft()` → `cloud_mcp.draft_social_post()`
- **Accounting Draft**: `process_accounting_update_draft()` → `cloud_mcp.draft_accounting_entry()`
- **WhatsApp Draft**: `process_whatsapp_draft()` → MCP draft endpoint
- **Payment Draft**: `process_payment_draft()` → MCP draft endpoint

### Local Agent (`local_main.py`)
- **Email Send**: `send_email()` → `local_mcp.send_email()`
- **Social Post**: `approve_and_execute_task()` → `local_mcp.post_social_media()`
- **Accounting Execute**: `process_accounting_update()` → `local_mcp.execute_accounting_entry()`
- **WhatsApp Send**: `send_whatsapp_message()` → MCP execution endpoint
- **Payment Execute**: `process_payment()` → `local_mcp.execute_payment()`

## Security Considerations

### MCP Server Security
- **Cloud MCP**: No access to credentials, draft-only operations
- **Local MCP**: Full access to credentials, execution-only operations
- **Authentication**: API keys required for all MCP operations
- **Authorization**: Role-based access control by MCP type

### Communication Security
- **HTTPS**: All MCP communications use HTTPS
- **Authentication**: Bearer token authentication
- **Encryption**: Data encrypted in transit
- **Logging**: All MCP activities logged with timestamps

## Environment Configuration

### MCP Server URLs and API Keys
```
# Cloud MCP (draft operations)
MCP_CLOUD_URL=http://cloud-mcp-server:8000
MCP_CLOUD_API_KEY=your_cloud_mcp_api_key

# Local MCP (execution operations)
MCP_LOCAL_URL=http://local-mcp-server:8000
MCP_LOCAL_API_KEY=your_local_mcp_api_key
```

## Operation Flow

### Cloud Agent Flow
```
Needs_Action/<domain>/ → Process Task → Draft via Cloud MCP → Pending_Approval/<domain>/ → Git Sync
```

### Local Agent Flow
```
Pending_Approval/<domain>/ → Detect File → Approve → Execute via Local MCP → Log Completion → Move to Done/ → Git Sync
```

## Logging

### System Logs
- All actions logged with timestamps in `Logs/` directory
- MCP-specific logs in `Logs/mcp_log.md`
- Git sync logs in `Vault_Sync/sync_log.md`

### MCP Server Logs
- All MCP operations logged on MCP servers
- Timestamped entries for audit trail
- Error tracking and monitoring

## Error Handling

### MCP Communication Errors
- Graceful degradation when MCP unavailable
- Local fallback for critical operations
- Detailed error logging
- Retry mechanisms for transient failures

### Task Processing Errors
- Error status updates to MCP
- Error entries in system logs
- Task quarantine for manual intervention
- Notification mechanisms

## Monitoring and Health Checks

### MCP Availability
- Regular health checks to MCP servers
- Failover mechanisms
- Performance monitoring
- Alerting for service degradation

### Task Flow Monitoring
- End-to-end task tracking
- Processing time metrics
- Error rate monitoring
- Throughput analysis

This MCP integration ensures a robust, secure, and scalable system where draft operations are handled by the Cloud MCP while execution operations requiring sensitive credentials are handled by the Local MCP, maintaining the security boundary between cloud and local operations.