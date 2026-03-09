"""
MCP (Managed Control Plane) Client Module
Handles communication with multiple specialized MCP servers
"""
import os
import json
import requests
from datetime import datetime
from pathlib import Path


class MCPServerClient:
    """
    MCP Server Client for handling communication with specialized MCP servers
    """
    def __init__(self, mcp_type="local"):
        """
        Initialize MCP client
        :param mcp_type: "cloud" for draft-only operations, "local" for execution
        """
        self.mcp_type = mcp_type

        # Set server URLs based on server type
        self.communication_url = os.getenv('MCP_COMMUNICATION_URL', 'http://localhost:8002')
        self.social_url = os.getenv('MCP_SOCIAL_URL', 'http://localhost:8003')
        self.audit_url = os.getenv('MCP_AUDIT_URL', 'http://localhost:8004')
        self.planning_url = os.getenv('MCP_PLANNING_URL', 'http://localhost:8005')

        self.api_key = os.getenv(f'MCP_{mcp_type.upper()}_API_KEY', '')
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}' if self.api_key else ''
        }

    def _make_request(self, base_url, endpoint, method='POST', data=None):
        """
        Make HTTP request to specified MCP server
        """
        url = f"{base_url}{endpoint}"
        try:
            if method == 'POST':
                response = requests.post(url, headers=self.headers, json=data, timeout=30)
            elif method == 'GET':
                response = requests.get(url, headers=self.headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, headers=self.headers, json=data, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=self.headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"MCP {self.mcp_type} request failed: {e}")
            return None

    # Communication MCP methods
    def draft_email(self, subject, recipient, body):
        """
        Cloud MCP: Draft an email (draft only, no sending)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "draft_email",
            "params": {
                "task_id": f"email_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "subject": subject,
                "recipient": recipient,
                "body": body,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    def send_email(self, email_id, subject, recipient, body):
        """
        Local MCP: Send an email using credentials
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        payload = {
            "method": "send_email",
            "params": {
                "task_id": email_id,
                "subject": subject,
                "recipient": recipient,
                "body": body,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    def draft_whatsapp(self, recipient, message):
        """
        Cloud MCP: Draft a WhatsApp message (draft only, no sending)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "draft_whatsapp",
            "params": {
                "task_id": f"whatsapp_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "recipient": recipient,
                "message": message,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    def send_whatsapp(self, whatsapp_id, recipient, message):
        """
        Local MCP: Send a WhatsApp message using credentials
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        payload = {
            "method": "send_whatsapp",
            "params": {
                "task_id": whatsapp_id,
                "recipient": recipient,
                "message": message,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    # Social MCP methods
    def draft_social_post(self, platform, content, hashtags=None):
        """
        Cloud MCP: Draft a social media post (draft only, no posting)
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "draft_social_post",
            "params": {
                "task_id": f"social_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "platform": platform,
                "content": content,
                "hashtags": hashtags or [],
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.social_url, '', 'POST', payload)

    def post_social_media(self, post_id, platform, content, hashtags=None):
        """
        Local MCP: Post to social media using credentials
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        payload = {
            "method": "post_social_media",
            "params": {
                "task_id": post_id,
                "platform": platform,
                "content": content,
                "hashtags": hashtags or [],
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.social_url, '', 'POST', payload)

    # Planning MCP methods
    def create_task_plan(self, task_id, task_type, domain, description, priority="medium"):
        """
        Cloud MCP: Create a task plan and schedule
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "create_task_plan",
            "params": {
                "task_id": task_id,
                "task_type": task_type,
                "domain": domain,
                "description": description,
                "priority": priority,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.planning_url, '', 'POST', payload)

    def get_execution_plan(self, task_id, domain):
        """
        Cloud MCP: Get execution plan for a task
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "get_execution_plan",
            "params": {
                "task_id": task_id,
                "domain": domain
            }
        }
        return self._make_request(self.planning_url, '', 'POST', payload)

    # Audit MCP methods
    def log_audit_event(self, event_type, user, action, details=None):
        """
        Both Cloud and Local MCP: Log an audit event
        """
        payload = {
            "method": "log_audit_event",
            "params": {
                "event_type": event_type,
                "user": user,
                "action": action,
                "details": details or {},
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.audit_url, '', 'POST', payload)

    def get_system_health(self):
        """
        Both Cloud and Local MCP: Get system health metrics
        """
        payload = {
            "method": "get_system_health",
            "params": {}
        }
        return self._make_request(self.audit_url, '', 'POST', payload)

    # Draft accounting entry methods - route to communication server
    def draft_accounting_entry(self, transaction_type, amount, description, account, odoo_data=None):
        """
        Cloud MCP: Draft an accounting entry for Odoo or other accounting systems
        """
        if self.mcp_type != "cloud":
            raise ValueError("This method is only available for Cloud MCP")

        payload = {
            "method": "draft_accounting_entry",
            "params": {
                "task_id": f"accounting_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "transaction_type": transaction_type,
                "amount": amount,
                "description": description,
                "account": account,
                "timestamp": datetime.now().isoformat(),
                "odoo_data": odoo_data or {}  # Additional Odoo-specific data
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    # Execute accounting entry methods - route to communication server
    def execute_accounting_entry(self, entry_id, transaction_type, amount, description, account):
        """
        Local MCP: Execute an accounting entry in Odoo
        """
        if self.mcp_type != "local":
            raise ValueError("This method is only available for Local MCP")

        payload = {
            "method": "execute_accounting_entry",
            "params": {
                "task_id": entry_id,
                "transaction_type": transaction_type,
                "amount": amount,
                "description": description,
                "account": account,
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    # Update task status - route to communication server
    def update_task_status(self, task_id, status, details=None):
        """
        Update task status in MCP server
        """
        payload = {
            "method": "update_task_status",
            "params": {
                "task_id": task_id,
                "status": status,
                "details": details or {},
                "timestamp": datetime.now().isoformat()
            }
        }
        return self._make_request(self.communication_url, '', 'POST', payload)

    # Get pending tasks - route to communication server
    def get_pending_tasks(self):
        """
        Get pending tasks from MCP server
        """
        payload = {
            "method": "get_pending_tasks",
            "params": {}
        }
        return self._make_request(self.communication_url, '', 'POST', payload)


# Utility functions
def log_mcp_action(message, agent_type="unknown"):
    """
    Log MCP-related actions with timestamp
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {agent_type} MCP: {message}\n"

    log_dir = Path("Logs")
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "mcp_log.md"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)


def create_cloud_mcp_client():
    """
    Create and return a Cloud MCP client (draft-only operations)
    Cloud agent can call Planning and Communication MCP
    """
    return MCPServerClient("cloud")


def create_local_mcp_client():
    """
    Create and return a Local MCP client (execution operations)
    Local agent can call Social and Audit MCP
    """
    return MCPServerClient("local")