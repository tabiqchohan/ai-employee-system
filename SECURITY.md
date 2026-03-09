# Security Architecture for AI Employee System

## Responsibility Separation

The AI Employee system implements a strict separation between Cloud and Local agents to ensure security:

### Cloud Agent Responsibilities (No Secrets Access)
- **Email Triage**: Analyze incoming emails and categorize them
- **Draft Creation**: Generate email replies, social media posts, and other content drafts
- **Content Generation**: Create marketing content, reports, and other materials
- **Task Processing**: Process tasks from `Needs_Action` and create drafts in `Pending_Approval`

### Local Agent Responsibilities (With Secrets Access)
- **Approvals**: Review and approve drafts from `Pending_Approval`
- **WhatsApp Sessions**: Send actual WhatsApp messages using credentials
- **Payments/Banking**: Process payments and banking operations with secure credentials
- **Final Actions**: Execute actual sending/posting/actions that require authentication

## Security Implementation

### Cloud Agent Security
- **No Secret Storage**: Cloud agent never stores or accesses sensitive credentials
- **Draft Only**: Creates only drafts in `Pending_Approval/<domain>` directories
- **No Execution**: Never sends emails, posts to social media, or processes payments directly
- **Isolated Environment**: Runs in secure, isolated environment without access to credential stores

### Local Agent Security
- **Environment Variables**: All credentials stored as environment variables
- **Secure Access Only**: Credentials only accessible when local agent is running on secure workstation
- **API Integration**: Connects to external services (email, WhatsApp, payments, accounting) using secure APIs

## Credential Management

All sensitive credentials are handled through environment variables:

### Required Environment Variables for Local Agent

```bash
# Email credentials
SENDER_EMAIL=your_email@domain.com
EMAIL_PASSWORD=your_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587

# WhatsApp Business API credentials
WHATSAPP_ACCESS_TOKEN=your_whatsapp_access_token
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id

# Payment gateway credentials
PAYMENT_API_KEY=your_payment_api_key
PAYMENT_GATEWAY_URL=https://api.yourgateway.com/payments

# Accounting software credentials
ACCOUNTING_API_KEY=your_accounting_api_key
ACCOUNTING_BASE_URL=https://api.youraccountingapp.com
```

### Setup Example for Local Agent

Create a `.env` file (never commit to version control):

```bash
# .env file (add to .gitignore)
SENDER_EMAIL=agent@company.com
EMAIL_PASSWORD=app_specific_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
WHATSAPP_ACCESS_TOKEN=your_token_here
WHATSAPP_PHONE_NUMBER_ID=your_number_id
PAYMENT_API_KEY=your_payment_key
PAYMENT_GATEWAY_URL=https://api.stripe.com/v1/charges
ACCOUNTING_API_KEY=your_accounting_key
ACCOUNTING_BASE_URL=https://api.quickbooks.com
```

Then run the local agent with:

```bash
source .env && python local_main.py
```

## File Flow Security

### Task Flow
1. **Needs_Action** → Cloud Agent processes tasks
2. **Cloud Agent** → Creates drafts in `Pending_Approval/<domain>/`
3. **Pending_Approval** → Local agent reviews and approves/rejects
4. **Local Agent** → Executes actual actions requiring credentials
5. **Done** → Completed tasks are moved to final location

### Domain Separation
- `Pending_Approval/email/` → Email drafts awaiting approval
- `Pending_Approval/social/` → Social media post drafts
- `Pending_Approval/accounting/` → Accounting update drafts
- `Pending_Approval/whatsapp/` → WhatsApp message drafts
- `Pending_Approval/payment/` → Payment instruction drafts

## Cloud Security Guarantees

- **Zero Credential Storage**: Cloud agent has no access to any secrets
- **Draft Only Operations**: Cloud agent never performs actual sends or transactions
- **Secure Transfer**: All communication via secure file system (encrypted at rest)
- **No Network Calls**: Cloud agent doesn't make calls to external APIs requiring auth

## Local Security Guarantees

- **Credential Isolation**: Credentials only accessible when local agent is active
- **API Security**: All external service connections use HTTPS and proper authentication
- **Audit Logging**: All credential usage logged in system logs
- **Session Management**: Credentials only loaded during active local agent sessions

## Monitoring and Compliance

### Cloud Agent
- Monitors log activity to ensure regular operation
- Verifies task processing without accessing content details
- Reports system health without exposing sensitive information

### Local Agent
- Logs all credential usage activities
- Monitors external API interactions
- Reports execution status to cloud system via secure channels

## Incident Response

If security is compromised:
1. Immediately rotate all credentials
2. Audit logs for unauthorized access
3. Update environment variables
4. Restart both cloud and local agents with new credentials

## Best Practices

- Regular credential rotation
- Monitor system logs for anomalies
- Keep local agent environment secure
- Use strong authentication for all external services
- Implement MFA where available