"""
Example MCP Configuration
This file demonstrates how MCP servers would be configured for the AI Employee system.
Note: This is for illustrative purposes. In production, use environment variables or secure configuration management.
"""

# MCP Server Configuration
MCP_SERVERS = {
    "cloud": {
        "url": "https://cloud-mcp.example.com",  # Cloud MCP server for draft operations
        "api_key": "your_cloud_mcp_api_key_here",  # Should be set via environment variable
        "timeout": 30,
        "retries": 3
    },
    "local": {
        "url": "https://local-mcp.example.com",  # Local MCP server for execution operations
        "api_key": "your_local_mcp_api_key_here",  # Should be set via environment variable
        "timeout": 30,
        "retries": 3
    }
}

# Environment variable names for MCP configuration
MCP_ENV_VARS = {
    "cloud": {
        "url": "MCP_CLOUD_URL",
        "api_key": "MCP_CLOUD_API_KEY"
    },
    "local": {
        "url": "MCP_LOCAL_URL",
        "api_key": "MCP_LOCAL_API_KEY"
    }
}

# Example MCP API endpoints
MCP_ENDPOINTS = {
    "cloud": {
        "email_draft": "/email/draft",
        "social_draft": "/social/draft",
        "accounting_draft": "/accounting/draft",
        "whatsapp_draft": "/whatsapp/draft",
        "payment_draft": "/payment/draft",
        "tasks_pending": "/tasks/pending",
        "task_update": "/tasks/update"
    },
    "local": {
        "email_send": "/email/send",
        "social_post": "/social/post",
        "accounting_execute": "/accounting/execute",
        "payment_execute": "/payment/execute",
        "tasks_pending": "/tasks/pending",
        "task_update": "/tasks/update"
    }
}

# Example task status values
TASK_STATUSES = [
    "pending",      # Task is pending approval
    "in_progress",  # Task is being processed
    "completed",    # Task completed successfully
    "failed",       # Task failed to complete
    "cancelled"     # Task was cancelled
]

# Example MCP response format
EXAMPLE_MCP_RESPONSE = {
    "success": True,
    "task_id": "task_12345",
    "action": "draft_email",
    "result": {
        "draft_id": "draft_67890",
        "status": "created",
        "timestamp": "2024-01-01T12:00:00Z"
    },
    "execution_log": [
        {"timestamp": "2024-01-01T12:00:00Z", "status": "received"},
        {"timestamp": "2024-01-01T12:00:01Z", "status": "processed"},
        {"timestamp": "2024-01-01T12:00:02Z", "status": "completed"}
    ]
}

"""
Example usage:

# To get MCP configuration from environment variables
import os

cloud_mcp_url = os.getenv('MCP_CLOUD_URL', 'http://localhost:8000')
cloud_mcp_api_key = os.getenv('MCP_CLOUD_API_KEY', '')

local_mcp_url = os.getenv('MCP_LOCAL_URL', 'http://localhost:8000')
local_mcp_api_key = os.getenv('MCP_LOCAL_API_KEY', '')
"""