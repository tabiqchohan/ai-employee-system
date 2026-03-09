# Odoo Community Deployment for Platinum Tier AI Employee System

## Overview
This document details the deployment of Odoo Community Edition on a Cloud VM integrated with the Platinum Tier AI Employee system via MCP (Managed Control Plane) servers.

## Deployment Architecture

### 1. Odoo Community Server Components
- **Odoo Application Server**: Handles business logic and UI
- **PostgreSQL Database**: Stores all Odoo data
- **Nginx Reverse Proxy**: Handles HTTPS termination
- **Backup System**: Automated daily backups
- **Health Monitoring**: Continuous monitoring and alerting
- **SSL/TLS**: HTTPS enabled with Let's Encrypt certificates

### 2. Integration with AI Employee System
- **Cloud Agent**: Creates draft invoices/payments via Cloud MCP
- **Local Agent**: Reviews and approves via Local MCP
- **File-based Sync**: Markdown/state files via git
- **Security**: No secrets on Cloud VM

## Deployment Components

### Odoo Server Setup
- **OS**: Ubuntu 20.04 LTS or later
- **Database**: PostgreSQL 13+
- **Web Server**: Nginx with SSL termination
- **SSL**: Let's Encrypt certificates
- **Firewall**: UFW with restricted access
- **Backup Strategy**: Daily automated backups to cloud storage

### MCP Integration
- **Cloud MCP**: Interfaces with Odoo to create draft accounting entries
- **Local MCP**: Interfaces with Odoo to post approved entries
- **Security**: Cloud MCP cannot post; Local MCP handles all authentication

## Security Architecture
- **Secret Isolation**: Odoo database credentials only on Local VM
- **Draft Only**: Cloud MCP can only create draft entries
- **Approval Flow**: All entries require Local agent approval
- **File Sync**: Only state/markdown files synced via git

## File Flow
```
Cloud Agent → Draft via Cloud MCP → Odoo Draft → /Pending_Approval/accounting/ → Local Agent → Approve via Local MCP → Post to Odoo → /Done/
```