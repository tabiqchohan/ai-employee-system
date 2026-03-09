"""
A2A (Agent-to-Agent) Communication Module
Direct communication between Cloud and Local agents with fallback to Vault system
"""
import os
import json
import time
import threading
import requests
from datetime import datetime
from pathlib import Path
import hashlib
import hmac
import mcp_client

class A2AMessage:
    """A2A Message structure for agent communication"""

    def __init__(self, msg_type, task_id, domain, content, timestamp=None):
        self.type = msg_type
        self.task_id = task_id
        self.domain = domain
        self.content = content
        self.timestamp = timestamp or datetime.now().isoformat()
        self.signature = None

    def sign(self, secret_key):
        """Sign the message with HMAC"""
        message_str = f"{self.type}|{self.task_id}|{self.domain}|{json.dumps(self.content)}|{self.timestamp}"
        self.signature = hmac.new(
            secret_key.encode('utf-8'),
            message_str.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def verify(self, secret_key):
        """Verify the message signature"""
        if not self.signature:
            return False

        message_str = f"{self.type}|{self.task_id}|{self.domain}|{json.dumps(self.content)}|{self.timestamp}"
        expected_signature = hmac.new(
            secret_key.encode('utf-8'),
            message_str.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(self.signature, expected_signature)

    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "type": self.type,
            "task_id": self.task_id,
            "domain": self.domain,
            "content": self.content,
            "timestamp": self.timestamp,
            "signature": self.signature
        }

    @classmethod
    def from_dict(cls, data):
        """Create from dictionary"""
        msg = cls(data['type'], data['task_id'], data['domain'], data['content'], data['timestamp'])
        msg.signature = data.get('signature')
        return msg


class A2ACommunication:
    """A2A communication system between Cloud and Local agents"""

    def __init__(self, agent_type="cloud", use_vault_fallback=True):
        """
        Initialize A2A communication
        :param agent_type: "cloud" or "local"
        :param use_vault_fallback: Whether to use Vault as fallback
        """
        self.agent_type = agent_type
        self.use_vault_fallback = use_vault_fallback
        self.a2a_enabled = True  # Enable A2A by default
        self.fallback_active = False
        self.secret_key = os.getenv(f"A2A_SECRET_KEY", "default_secret_key_for_demo")

        # A2A endpoints
        self.a2a_endpoint = os.getenv(
            f"A2A_{agent_type.upper()}_ENDPOINT",
            f"http://localhost:8001/a2a/{agent_type}"
        )

        # For the other agent
        self.target_endpoint = os.getenv(
            f"A2A_{'LOCAL' if agent_type == 'cloud' else 'CLOUD'}_ENDPOINT",
            f"http://localhost:8001/a2a/{'local' if agent_type == 'cloud' else 'cloud'}"
        )

        # Message queues
        self.sent_messages = []
        self.received_messages = []

        # Vault fallback directories
        self.vault_approval_dir = Path("Pending_Approval")
        self.vault_updates_dir = Path("Updates")

        # Audit logging
        self.audit_log = Path("Logs/a2a_audit.log")
        self.audit_log.parent.mkdir(parents=True, exist_ok=True)

    def send_message(self, msg_type, task_id, domain, content):
        """Send A2A message with fallback to Vault if A2A fails"""
        message = A2AMessage(msg_type, task_id, domain, content)
        message.sign(self.secret_key)

        # Log the message attempt
        self._log_audit(f"Attempting to send {msg_type} message for task {task_id} via A2A")

        if self.a2a_enabled and not self.fallback_active:
            success = self._send_via_a2a(message)
            if not success:
                self._log_audit(f"A2A failed for task {task_id}, falling back to Vault")
                self.fallback_active = True
                # Use vault fallback
                return self._send_via_vault_fallback(message)
            else:
                self._log_audit(f"A2A successful for task {task_id}")
                return True
        else:
            # Use Vault fallback
            return self._send_via_vault_fallback(message)

    def _send_via_a2a(self, message):
        """Send message via A2A communication"""
        try:
            response = requests.post(
                self.target_endpoint,
                json=message.to_dict(),
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            success = response.status_code == 200
            if success:
                self.sent_messages.append(message.to_dict())
            return success
        except Exception as e:
            self._log_audit(f"A2A communication error: {str(e)}")
            return False

    def _send_via_vault_fallback(self, message):
        """Send message via Vault fallback mechanism"""
        try:
            if message.type == "approval_request":
                # Write to pending approval (original Vault method)
                domain_dir = self.vault_approval_dir / message.domain
                domain_dir.mkdir(parents=True, exist_ok=True)

                file_name = f"{message.task_id}_a2a_fallback.txt"
                file_path = domain_dir / file_name

                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"---\ntype: a2a_fallback\n---\n")
                    f.write(f"task_id: {message.task_id}\n")
                    f.write(f"message_type: {message.type}\n")
                    f.write(f"domain: {message.domain}\n")
                    f.write(f"content: {json.dumps(message.content)}\n")
                    f.write(f"timestamp: {message.timestamp}\n")
                    f.write(f"---\n")

                self._log_audit(f"Vault fallback: Wrote approval request to {file_path}")
                return True

            elif message.type == "approval_response":
                # Write to updates directory
                file_name = f"{message.task_id}_response_a2a_fallback.txt"
                file_path = self.vault_updates_dir / file_name

                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"---\ntype: a2a_response_fallback\n---\n")
                    f.write(f"task_id: {message.task_id}\n")
                    f.write(f"status: {message.content.get('status', 'unknown')}\n")
                    f.write(f"approver: {message.content.get('approver', 'local')}\n")
                    f.write(f"timestamp: {message.timestamp}\n")
                    f.write(f"---\n")

                self._log_audit(f"Vault fallback: Wrote approval response to {file_path}")
                return True

            else:
                # For other message types, write to updates
                file_name = f"{message.task_id}_{message.type}_a2a_fallback.txt"
                file_path = self.vault_updates_dir / file_name

                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"---\ntype: {message.type}_fallback\n---\n")
                    f.write(f"task_id: {message.task_id}\n")
                    f.write(f"content: {json.dumps(message.content)}\n")
                    f.write(f"timestamp: {message.timestamp}\n")
                    f.write(f"---\n")

                self._log_audit(f"Vault fallback: Wrote {message.type} to {file_path}")
                return True

        except Exception as e:
            self._log_audit(f"Vault fallback error: {str(e)}")
            return False

    def receive_message(self, message_data=None):
        """Receive message via A2A with Vault fallback"""
        # First, try to receive via A2A
        if not self.fallback_active:
            a2a_message = self._receive_via_a2a()
            if a2a_message:
                self._log_audit(f"Received A2A message: {a2a_message.type} for task {a2a_message.task_id}")
                self.received_messages.append(a2a_message.to_dict())
                return a2a_message
            else:
                # A2A failed, switch to fallback
                self._log_audit("A2A receive failed, activating Vault fallback")
                self.fallback_active = True

        # Use Vault fallback
        vault_message = self._receive_via_vault_fallback()
        if vault_message:
            self._log_audit(f"Received via Vault fallback: {vault_message.type} for task {vault_message.task_id}")
            self.received_messages.append(vault_message.to_dict())
            return vault_message

        return None

    def _receive_via_a2a(self):
        """Receive message via A2A communication (stub implementation)"""
        # In a real implementation, this would poll the A2A endpoint
        # For demo purposes, we'll return None to trigger fallback testing
        return None

    def _receive_via_vault_fallback(self):
        """Receive message via Vault fallback mechanism"""
        # Check appropriate directories based on agent type
        if self.agent_type == "local":
            # Local agent looks for approval requests in Pending_Approval
            for domain in ["email", "social", "accounting", "whatsapp", "payment"]:
                domain_dir = self.vault_approval_dir / domain
                if domain_dir.exists():
                    for file_path in domain_dir.glob("*a2a_fallback.txt"):
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()

                            # Parse the fallback message
                            task_id = None
                            msg_type = None
                            domain_found = None
                            content_dict = {}

                            lines = content.split('\n')
                            for line in lines:
                                if line.startswith('task_id:'):
                                    task_id = line.split(':', 1)[1].strip()
                                elif line.startswith('message_type:'):
                                    msg_type = line.split(':', 1)[1].strip()
                                elif line.startswith('domain:'):
                                    domain_found = line.split(':', 1)[1].strip()
                                elif line.startswith('content:'):
                                    content_str = line.split(':', 1)[1].strip()
                                    try:
                                        content_dict = json.loads(content_str)
                                    except:
                                        content_dict = {"raw": content_str}

                            if task_id and msg_type and domain_found:
                                message = A2AMessage(msg_type, task_id, domain_found, content_dict)
                                # Remove the file after processing
                                file_path.unlink()
                                return message
                        except Exception as e:
                            self._log_audit(f"Error processing Vault fallback file {file_path}: {str(e)}")

        elif self.agent_type == "cloud":
            # Cloud agent looks for responses in Updates
            for file_path in self.vault_updates_dir.glob("*_a2a_fallback.txt"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()

                    # Parse the response
                    task_id = None
                    status = None
                    content_dict = {}

                    lines = content.split('\n')
                    for line in lines:
                        if line.startswith('task_id:'):
                            task_id = line.split(':', 1)[1].strip()
                        elif line.startswith('status:'):
                            status = line.split(':', 1)[1].strip()
                        elif line.startswith('content:'):
                            content_str = line.split(':', 1)[1].strip()
                            try:
                                content_dict = json.loads(content_str)
                            except:
                                content_dict = {"raw": content_str}

                    if task_id and status:
                        message = A2AMessage("approval_response", task_id, "response", {
                            "status": status,
                            "content": content_dict
                        })
                        # Remove the file after processing
                        file_path.unlink()
                        return message
                except Exception as e:
                    self._log_audit(f"Error processing Vault fallback file {file_path}: {str(e)}")

        return None

    def check_a2a_health(self):
        """Check if A2A communication is healthy"""
        if not self.a2a_enabled:
            return False

        try:
            # Try a simple health check to the target endpoint
            response = requests.get(
                self.target_endpoint.replace('/a2a/', '/health/'),
                timeout=5
            )
            is_healthy = response.status_code == 200

            if is_healthy and self.fallback_active:
                # A2A is recovered, switch back
                self._log_audit("A2A recovered, switching back from Vault fallback")
                self.fallback_active = False

            return is_healthy
        except:
            return False

    def _log_audit(self, message):
        """Log audit information"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] A2A-{self.agent_type.upper()}: {message}\n"

        with open(self.audit_log, 'a', encoding='utf-8') as f:
            f.write(log_entry)

        # Also log to main MCP log
        mcp_client.log_mcp_action(f"A2A-{self.agent_type.upper()}: {message}", "A2A")


# Global instances
cloud_a2a = None
local_a2a = None

def get_a2a_instance(agent_type):
    """Get A2A instance for specified agent type"""
    global cloud_a2a, local_a2a

    if agent_type.lower() == "cloud":
        if cloud_a2a is None:
            cloud_a2a = A2ACommunication("cloud")
        return cloud_a2a
    elif agent_type.lower() == "local":
        if local_a2a is None:
            local_a2a = A2ACommunication("local")
        return local_a2a
    else:
        raise ValueError(f"Invalid agent type: {agent_type}")