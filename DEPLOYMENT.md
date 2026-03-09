# AI Employee System - Platinum Tier Deployment

## Overview
This repository contains the Platinum Tier AI Employee system that runs continuously on a cloud VM. The system consists of cloud and local agents that work together to process tasks in various categories (email, social media, accounting).

## Architecture
- **Cloud Agent** (`cloud_main.py`): Runs continuously on cloud VM, processes tasks from `Needs_Action`, creates DRAFTS only in `Pending_Approval/<domain>`. NEVER executes actions requiring secrets (no email sending, WhatsApp, payments, banking).
- **Local Agent** (`local_main.py`): Runs on secure local workstation with credential access, approves and executes tasks from `Pending_Approval`, merges updates to dashboard. Handles all actions requiring authentication.
- **File-based Communication**: Tasks flow between directories: `Needs_Action` → Cloud creates drafts in `Pending_Approval/<domain>` → Local approves/execute → `Done`
- **Dashboard**: `Dashboard.md` provides system status and activity overview
- **Security Separation**: Cloud agent has NO access to any credentials; all secrets handled by local agent only

## Deployment for 24/7 Cloud Operation

### Prerequisites
- Cloud VM (Oracle Cloud Free Tier or AWS EC2)
- Python 3.11+
- SystemD (for service management)

### Deployment Steps

1. **Prepare the Cloud VM**
   - Provision an Oracle Cloud Free VM or AWS EC2 instance
   - Ensure inbound ports 22 (SSH), 80 (HTTP), 443 (HTTPS) are open
   - Connect to the VM via SSH

2. **Download the AI Employee System**
   ```bash
   git clone <repository-url>
   cd platinum-tier
   ```

3. **Run the Deployment Script**
   ```bash
   sudo bash deploy_cloud_vm.sh
   ```

### What the Deployment Script Does

1. **Detects Cloud Provider**: Identifies if running on Oracle Cloud or AWS EC2 for optimized configuration
2. **Installs Dependencies**: Python, pip, and required packages from requirements.txt
3. **Creates Application User**: Security best practice with dedicated `aiuser`
4. **Sets Up Application**: Copies files to `/opt/ai-employee` with proper permissions
5. **Configures Service**: Sets up systemd service for `ai-employee-cloud` with auto-restart
6. **Enables Monitoring**: Implements health checks running every 5 minutes
7. **Optional HTTPS**: Configures Let's Encrypt certificate if domain is provided

### Service Management

After deployment, you can manage the service using:
```bash
# Check service status
sudo systemctl status ai-employee-cloud

# Restart service
sudo systemctl restart ai-employee-cloud

# View service logs
sudo journalctl -u ai-employee-cloud -f

# Check monitoring status
sudo systemctl status ai-employee-monitor.timer
```

### Health Monitoring

The system includes comprehensive monitoring:
- Process health (ensures cloud agent is running)
- Log activity (verifies logs are updated regularly)
- System resources (CPU, memory, disk usage)
- Directory activity (monitors key directories for activity)
- Automatic restart on failure

### Directory Structure
```
/opt/ai-employee/
├── cloud_main.py          # Cloud agent (runs continuously)
├── local_main.py          # Local agent (for local use)
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container configuration
├── ai-employee-cloud.service  # SystemD service file
├── monitoring.py          # Health monitoring script
├── health_check.py        # Docker health check
├── deploy_cloud_vm.sh     # Deployment script
├── Logs/                  # System logs
├── Updates/               # Updates from cloud to merge into dashboard
├── Needs_Action/          # Tasks for cloud agent to process
├── In_Progress/           # Tasks currently being processed
├── Pending_Approval/      # Drafts awaiting local approval
│   ├── email/
│   ├── social/
│   └── accounting/
└── Done/                  # Completed tasks
```

### Persistent Logs and Data
- All logs are stored in the `Logs/` directory and persist across reboots
- Task data is stored in the various directories and persists across reboots
- The system automatically recovers from failures and continues processing tasks

### Continuous Operation
- The cloud agent runs continuously as a systemd service
- Automatic restart on failure ensures 24/7 operation
- Health monitoring detects and responds to issues
- Task queue (`Needs_Action`) is processed continuously
- Local workstation can be offline without affecting cloud operation

### Docker Alternative Deployment

If you prefer containerized deployment:

1. Build the Docker image:
   ```bash
   docker build -t ai-employee-cloud .
   ```

2. Run the container:
   ```bash
   docker run -d --name ai-employee \
     --restart unless-stopped \
     -v ai-employee-logs:/app/Logs \
     -v ai-employee-data:/app/Needs_Action \
     -v ai-employee-updates:/app/Updates \
     ai-employee-cloud
   ```

### Security Considerations
- Runs as non-root user (`aiuser`)
- Limited system permissions
- Regular health monitoring
- Process isolation

### Troubleshooting

1. **Service not starting**:
   ```bash
   sudo systemctl status ai-employee-cloud
   sudo journalctl -u ai-employee-cloud -f
   ```

2. **Check if process is running**:
   ```bash
   ps aux | grep cloud_main.py
   ```

3. **View application logs**:
   ```bash
   tail -f /opt/ai-employee/Logs/system_log.md
   ```

4. **Manual monitoring check**:
   ```bash
   sudo python3 /usr/local/bin/ai-employee-monitor
   ```

## Local Integration

When your local workstation is online, you can run the local agent to approve and execute tasks:

```bash
python local_main.py
```

The local agent will:
- Process approved tasks from `Pending_Approval`
- Merge updates from cloud into the dashboard
- Move completed tasks to `Done`