# AI Employee System - Platinum Tier Security Architecture

## Overview
This document details the security architecture for the Platinum Tier AI Employee system with proper separation between Cloud and Local agents. The system ensures that sensitive operations (requiring credentials) are only performed by the Local agent, while the Cloud agent handles only draft creation and triage.

## Security Architecture

### Cloud Agent (cloud_main.py)
- **Responsibilities**:
  - Email triage and analysis
  - Draft creation for emails, social media posts, accounting updates
  - Draft creation for WhatsApp messages and payment instructions
  - Task processing from `Needs_Action` directory
- **Security Restrictions**:
  - NO access to any credentials or secrets
  - NEVER performs actual sending/posting/transactions
  - Only creates drafts in `Pending_Approval/<domain>` directories
  - Cannot execute any action requiring authentication

### Local Agent (local_main.py)
- **Responsibilities**:
  - Approve drafts from `Pending_Approval` directories
  - Execute actual email sending with credentials
  - Send WhatsApp messages using secure tokens
  - Process payments and banking operations
  - Update accounting software with credentials
- **Security Features**:
  - Requires secure environment variables for all credentials
  - Handles all operations requiring authentication
  - Runs only on secure local workstation
  - Logs all credential usage activities

## Directory Structure & Security Flow

```
Needs_Action/                    # Input tasks for cloud processing
├── Cloud Agent processes tasks
├── Creates drafts in Pending_Approval/<domain>/
│   ├── Pending_Approval/email/        # Email drafts for approval
│   ├── Pending_Approval/social/       # Social media drafts
│   ├── Pending_Approval/accounting/   # Accounting update drafts
│   ├── Pending_Approval/whatsapp/     # WhatsApp message drafts
│   └── Pending_Approval/payment/      # Payment instruction drafts
└── Local Agent reviews and executes
    └── Done/                          # Completed tasks
```

## Credential Management

### Secure Storage
- All credentials stored as environment variables
- Never stored in code, configuration files, or committed to version control
- Only accessible when Local agent is running on secure workstation
- Cloud agent has no access to any credential storage mechanisms

### Supported Credential Types
1. **Email**: SMTP credentials for sending emails
2. **WhatsApp**: WhatsApp Business API access tokens
3. **Payments**: Payment gateway API keys
4. **Accounting**: Accounting software API credentials

### Environment Variables Required for Local Agent

```bash
# Email credentials
SENDER_EMAIL=your_email@domain.com
EMAIL_PASSWORD=app_specific_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587

# WhatsApp credentials
WHATSAPP_ACCESS_TOKEN=your_access_token
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id

# Payment gateway credentials
PAYMENT_API_KEY=your_payment_api_key
PAYMENT_GATEWAY_URL=https://api.gateway.com

# Accounting software credentials
ACCOUNTING_API_KEY=your_accounting_api_key
ACCOUNTING_BASE_URL=https://api.accounting.com
```

## Task Type Processing

### Cloud Agent Handles:
1. **Email** → Creates draft in `Pending_Approval/email/`
2. **Social Media** → Creates draft in `Pending_Approval/social/`
3. **Accounting** → Creates draft in `Pending_Approval/accounting/`
4. **WhatsApp** → Creates draft in `Pending_Approval/whatsapp/`
5. **Payment** → Creates draft in `Pending_Approval/payment/`

### Local Agent Handles:
1. **Email Approval** → Sends actual emails using credentials
2. **Social Media Approval** → Posts to platforms using API keys
3. **Accounting Approval** → Updates accounting software
4. **WhatsApp Approval** → Sends messages using WhatsApp tokens
5. **Payment Approval** → Processes transactions using gateway

## Security Guarantees

### Zero-Knowledge for Cloud Agent
- Cloud agent never knows credential values
- Cloud agent cannot access external services requiring authentication
- Cloud agent only performs read/write operations on local files
- Cloud agent logs never contain credential information

### Secure Execution for Local Agent
- Credentials only loaded when local agent is active
- All external API calls use HTTPS with proper authentication
- Credential usage is logged for audit purposes
- Local agent can be stopped to prevent credential access

## Monitoring and Verification

### Security Monitoring
- Regular checks verify Cloud agent only creates drafts
- Monitoring confirms no unauthorized credential usage
- Alerting for any suspicious activities
- Verification that security boundaries are maintained

### Health Checks
- Docker health checks verify system operation
- Process monitoring ensures continuous operation
- Log monitoring for security compliance
- Task flow verification for proper routing

## Deployment Security

### Cloud VM (Oracle/AWS)
- Runs only Cloud agent with no credential access
- Containerized execution with minimal permissions
- Isolated environment without credential storage
- Continuous monitoring for security compliance

### Local Workstation
- Runs Local agent with full credential access
- Secure environment required for credential storage
- Local network isolation where possible
- Credential protection through environment variables

## Incident Response

### Credential Compromise
1. Immediately stop Local agent
2. Rotate all credentials across services
3. Audit logs for unauthorized usage
4. Update environment variables with new credentials
5. Restart system with fresh credentials

### Cloud Security Issue
1. Verify Cloud agent still only creates drafts
2. Check for any credential exposure
3. Audit system logs
4. Ensure security boundaries are intact

## Best Practices

1. **Regular credential rotation**
2. **Minimal privilege principle**
3. **Environment variable security**
4. **Network isolation** where possible
5. **Audit logging** for all credential usage
6. **Separation of duties** between cloud and local agents
7. **Continuous monitoring** for security compliance
8. **Secure configuration management**

## Compliance Verification

The system implements:
- ✅ Complete separation of credential access
- ✅ Draft-only operations for cloud agent
- ✅ Secure credential handling for local agent
- ✅ Audit logging for all sensitive operations
- ✅ Continuous security monitoring
- ✅ Environment variable protection
- ✅ Proper directory isolation
- ✅ Secure API communications