# Platinum Tier Recovery System Guide

## Overview
The Platinum Tier Recovery System provides comprehensive monitoring, failure detection, and auto-recovery for Cloud & Local components of the AI Employee system. The system ensures high availability and reliability through always-on watchers, domain-specialized monitoring, and automated recovery processes.

## System Architecture

### Core Components
- **Health Watchers**: Always-on monitors for Cloud, Local, and System components
- **Process Manager**: Handles starting, stopping, and managing agent processes
- **Metrics Logger**: Logs health metrics, failures, and recovery actions
- **Task Queue Monitor**: Monitors task flow and detects stuck processes
- **Recovery Manager**: Coordinates all recovery activities

### Domain Specialization
- **Cloud Watcher**: Monitors Cloud Agent and Cloud MCP services only
- **Local Watcher**: Monitors Local Agent and Local MCP services only
- **System Watcher**: Monitors overall system health
- **MCP Watcher**: Cross-domain MCP service monitoring

## Key Features

### 1. Always-On Monitoring
- Continuous monitoring of agent processes
- Health checks for MCP services
- Resource utilization tracking
- Task queue flow monitoring

### 2. Automatic Failure Detection
- Process crash detection
- Service unresponsiveness detection
- Resource limit breaches
- Task processing stagnation

### 3. Auto-Recovery System
- Automatic process restarts
- Recovery action logging
- Failure escalation protocols
- Cooldown periods to prevent thrashing

### 4. Comprehensive Logging
- Health metrics with timestamps
- Recovery actions with details
- Failure detection logs
- Resource utilization trends

## Configuration

### Environment Variables
```bash
# Watcher intervals (seconds)
CLOUD_WATCHER_INTERVAL=30
LOCAL_WATCHER_INTERVAL=20
SYSTEM_WATCHER_INTERVAL=60

# MCP service URLs
MCP_CLOUD_URL=https://cloud-mcp.yourdomain.com
MCP_LOCAL_URL=https://local-mcp.yourdomain.com
ODOO_MCP_CLOUD_URL=https://odoo-cloud-mcp.yourdomain.com
ODOO_MCP_LOCAL_URL=https://odoo-local-mcp.yourdomain.com

# Recovery settings
AUTO_RESTART_AGENTS=true
NOTIFY_ON_RECOVERY=true
FAILURE_COUNT_THRESHOLD=3
MAX_RECOVERY_ATTEMPTS=5
```

### Default Configuration
The system uses sensible defaults that can be overridden via environment variables or the `recovery_config.py` file.

## Usage

### Starting the Recovery System
```bash
# Direct execution
python start_recovery_system.py

# Or as a systemd service
sudo systemctl start ai-employee-recovery
sudo systemctl enable ai-employee-recovery
```

### Monitoring the System
```bash
# Interactive dashboard
python monitor_dashboard.py

# Check service status
sudo systemctl status ai-employee-recovery

# View logs
sudo journalctl -u ai-employee-recovery -f
```

## Recovery Actions

### Process Recovery
1. **Detection**: Watcher detects process failure
2. **Counting**: Failure count increments on consecutive failures
3. **Recovery**: Auto-restart after threshold is reached
4. **Logging**: Recovery action logged with timestamp
5. **Verification**: System verifies recovery success

### Resource Recovery
- CPU, memory, or disk limits exceeded
- System logs the breach
- No automatic recovery (requires manual intervention)

### Task Queue Recovery
- Detects stuck or backing up task queues
- Logs potential bottlenecks
- May restart agents if queue stuck

## Security Considerations

### Domain Isolation
- Cloud watchers cannot access Local services
- Local watchers respect domain boundaries
- MCP services maintain separate security contexts
- Recovery actions respect domain specialization

### Credential Protection
- No credentials stored in recovery system
- Process restarts use existing configurations
- MCP service authentication handled separately

## Monitoring Dashboard

The monitoring dashboard provides real-time visibility into system health:

- **System Health**: CPU, memory, disk usage
- **Process Status**: Cloud/Local agent running status
- **Task Queues**: Current queue lengths and flow
- **Recovery Actions**: Recent recovery operations
- **Failures**: Recent detected failures
- **System Metrics**: Trending resource usage

## Log Files

### Health Metrics
- `Logs/health_metrics/system_metrics.log` - System resource metrics
- `Logs/health_metrics/recovery_actions.log` - Recovery actions taken
- `Logs/health_metrics/failures.log` - Detected failures
- `Logs/mcp_log.md` - MCP communication logs

### Service Logs
- SystemD service logs via `journalctl -u ai-employee-recovery`

## Troubleshooting

### Common Issues
1. **High failure counts**: Check underlying service health
2. **Recovery loops**: May indicate deeper system issues
3. **Task queue backups**: Verify agent processing capabilities
4. **Resource exhaustion**: Scale system resources

### Diagnostic Steps
1. Check monitoring dashboard
2. Review health metrics logs
3. Examine recovery actions log
4. Verify process manager status
5. Test MCP service connectivity

## Performance Impact

The recovery system is designed to have minimal performance impact:
- Low-frequency checks (20-60 seconds)
- Efficient process monitoring
- Asynchronous operations
- Configurable intervals

## Maintenance

### Regular Tasks
- Monitor recovery action frequency
- Review failure patterns
- Check log file sizes
- Verify system resource availability

### Scaling Considerations
- Adjust watcher intervals based on system load
- Monitor resource usage under load
- Configure appropriate failure thresholds
- Plan for capacity increases

This recovery system ensures the Platinum Tier AI Employee system maintains high availability and reliability while respecting domain specialization and security boundaries.