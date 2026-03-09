"""
Recovery System Configuration for Platinum Tier AI Employee

This configuration defines the parameters for the recovery system monitoring,
failure detection, and auto-recovery processes.
"""

# Recovery System Configuration
RECOVERY_CONFIG = {
    # Watcher intervals (in seconds)
    "cloud_watcher_interval": 30,          # How often to check Cloud Agent
    "local_watcher_interval": 20,          # How often to check Local Agent
    "system_watcher_interval": 60,         # How often to check system resources
    "mcp_watcher_interval": 45,            # How often to check MCP services

    # Failure detection thresholds
    "failure_count_threshold": 3,          # Number of consecutive failures before recovery attempt
    "max_recovery_attempts": 5,            # Maximum recovery attempts before escalating
    "recovery_cooldown": 30,               # Seconds to wait between recovery attempts

    # Resource limits (if exceeded, system may be considered unhealthy)
    "cpu_limit_percent": 90,               # CPU usage limit
    "memory_limit_percent": 90,            # Memory usage limit
    "disk_limit_percent": 95,              # Disk usage limit

    # Task queue thresholds
    "max_pending_approval": 100,           # Max pending approval before alert
    "task_stuck_threshold": 3600,          # Seconds a task can stay in progress before considered stuck

    # MCP service configuration
    "mcp_cloud_url": "http://localhost:8080",
    "mcp_local_url": "http://localhost:8081",
    "mcp_odoo_cloud_url": "http://localhost:8082",
    "mcp_odoo_local_url": "http://localhost:8083",
    "mcp_timeout": 30,                     # Timeout for MCP requests

    # Recovery actions
    "auto_restart_agents": True,           # Auto-restart agents when they fail
    "auto_restart_mcp": False,             # Auto-restart MCP services (usually handled separately)
    "notify_on_recovery": True,            # Send notifications when recovery occurs
    "log_recovery_actions": True,          # Log all recovery actions

    # Domain specialization settings
    "domain_isolation": True,              # Enforce domain isolation
    "cloud_can_access_local": False,       # Cloud watcher cannot access Local services
    "local_can_access_cloud": False,       # Local watcher cannot access Cloud services
    "mcp_cross_domain_access": True,       # MCP watcher can monitor both domains
}

# Example of how to override defaults with environment variables
import os

# Override with environment variables if provided
RECOVERY_CONFIG["cloud_watcher_interval"] = int(os.getenv("CLOUD_WATCHER_INTERVAL", RECOVERY_CONFIG["cloud_watcher_interval"]))
RECOVERY_CONFIG["local_watcher_interval"] = int(os.getenv("LOCAL_WATCHER_INTERVAL", RECOVERY_CONFIG["local_watcher_interval"]))
RECOVERY_CONFIG["system_watcher_interval"] = int(os.getenv("SYSTEM_WATCHER_INTERVAL", RECOVERY_CONFIG["system_watcher_interval"]))

# MCP URLs can be overridden
RECOVERY_CONFIG["mcp_cloud_url"] = os.getenv("MCP_CLOUD_URL", RECOVERY_CONFIG["mcp_cloud_url"])
RECOVERY_CONFIG["mcp_local_url"] = os.getenv("MCP_LOCAL_URL", RECOVERY_CONFIG["mcp_local_url"])
RECOVERY_CONFIG["mcp_odoo_cloud_url"] = os.getenv("ODOO_MCP_CLOUD_URL", RECOVERY_CONFIG["mcp_odoo_cloud_url"])
RECOVERY_CONFIG["mcp_odoo_local_url"] = os.getenv("ODOO_MCP_LOCAL_URL", RECOVERY_CONFIG["mcp_odoo_local_url"])

# Security settings
RECOVERY_CONFIG["auto_restart_agents"] = os.getenv("AUTO_RESTART_AGENTS", str(RECOVERY_CONFIG["auto_restart_agents"])).lower() == "true"
RECOVERY_CONFIG["notify_on_recovery"] = os.getenv("NOTIFY_ON_RECOVERY", str(RECOVERY_CONFIG["notify_on_recovery"])).lower() == "true"

"""
Example environment variables:

# Watcher intervals
CLOUD_WATCHER_INTERVAL=45
LOCAL_WATCHER_INTERVAL=25
SYSTEM_WATCHER_INTERVAL=90

# MCP URLs
MCP_CLOUD_URL=https://cloud-mcp.example.com
MCP_LOCAL_URL=https://local-mcp.example.com
ODOO_MCP_CLOUD_URL=https://odoo-cloud-mcp.example.com
ODOO_MCP_LOCAL_URL=https://odoo-local-mcp.example.com

# Recovery settings
AUTO_RESTART_AGENTS=true
NOTIFY_ON_RECOVERY=true
"""