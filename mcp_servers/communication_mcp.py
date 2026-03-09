"""
Communication MCP Server for Platinum Tier
Handles email, WhatsApp, and other communication tasks
"""
import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from .base_server import BaseMCPServer


class CommunicationMCPRequestHandler(BaseHTTPRequestHandler):
    """Request handler for Communication MCP Server"""

    def do_POST(self):
        """Handle POST requests"""
        # Parse the request
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length).decode('utf-8')

        try:
            request = json.loads(post_data)
            method = request.get('method', '')
            params = request.get('params', {})

            # Handle the request
            result = self.server.mcp_instance.handle_request(method, params)

            # Send response
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = json.dumps(result)
            self.wfile.write(response.encode('utf-8'))

            # Log only if logger is available
            if hasattr(self.server, 'logger') and self.server.logger:
                self.server.logger.info(f"Communication MCP handled {method} request")
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = json.dumps({"error": str(e)})
            self.wfile.write(error_response.encode('utf-8'))
            # Log only if logger is available
            if hasattr(self.server, 'logger') and self.server.logger:
                self.server.logger.error(f"Communication MCP error: {str(e)}")

    def do_GET(self):
        """Handle GET requests (health check)"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        response = json.dumps({"status": "Communication MCP Server is running", "timestamp": time.time()})
        self.wfile.write(response.encode('utf-8'))


class CommunicationMCPServer(BaseMCPServer):
    """Communication MCP Server handles communication tasks like email, WhatsApp, etc."""

    def __init__(self, port=8002):
        super().__init__("CommunicationMCP", port)
        self.httpd = None

    def _run_server(self):
        """Run the HTTP server"""
        # Set the MCP instance on the HTTPServer so the handler can access it
        class HTTPServerWithMCP(HTTPServer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.mcp_instance = None
                self.logger = None

        # Create HTTP server
        self.httpd = HTTPServerWithMCP(('localhost', self.port), CommunicationMCPRequestHandler)

        # Set the actual mcp_instance (not the HTTPServerWithMCP instance)
        self.httpd.mcp_instance = self

        self.logger.info(f"Communication MCP Server running on port {self.port}")

        try:
            while self.is_running:
                self.httpd.handle_request()
        except Exception as e:
            self.logger.error(f"Communication MCP Server error: {e}")
        finally:
            if self.httpd:
                self.httpd.server_close()

    def handle_request(self, method, params):
        """Handle specific communication requests"""
        if method == "send_email":
            return self.send_email(params)
        elif method == "draft_email":
            return self.draft_email(params)
        elif method == "send_whatsapp":
            return self.send_whatsapp(params)
        elif method == "draft_whatsapp":
            return self.draft_whatsapp(params)
        elif method == "send_sms":
            return self.send_sms(params)
        elif method == "update_task_status":
            return self.update_task_status(params)
        elif method == "draft_accounting_entry":
            return self.draft_accounting_entry(params)
        elif method == "execute_accounting_entry":
            return self.execute_accounting_entry(params)
        elif method == "get_pending_tasks":
            return self.get_pending_tasks(params)
        elif method == "get_task_plan":
            return self.get_task_plan(params)
        else:
            error_msg = f"Unknown method: {method}"
            self.logger.warning(error_msg)
            return {"error": error_msg}

    def send_email(self, params):
        """Send an email - requires credentials (Local Agent only)"""
        try:
            task_id = params.get("task_id", "unknown")
            subject = params.get("subject", "No Subject")
            recipient = params.get("recipient", "No Recipient")
            body = params.get("body", "No Body")

            # This is a placeholder implementation
            # In a real implementation, this would use credentials
            result = {
                "status": "sent",
                "task_id": task_id,
                "details": f"Email sent to {recipient} with subject '{subject}'"
            }

            self._log_action(f"send_email", "completed", f"Task {task_id}: {subject}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error sending email: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def draft_email(self, params):
        """Create an email draft - available to Cloud Agent"""
        try:
            task_id = params.get("task_id", "unknown")
            subject = params.get("subject", "No Subject")
            recipient = params.get("recipient", "No Recipient")
            body = params.get("body", "No Body")

            result = {
                "status": "drafted",
                "task_id": task_id,
                "details": f"Email draft created for {recipient} with subject '{subject}'"
            }

            self._log_action(f"draft_email", "completed", f"Task {task_id}: {subject}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error drafting email: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def send_whatsapp(self, params):
        """Send a WhatsApp message - requires credentials (Local Agent only)"""
        try:
            task_id = params.get("task_id", "unknown")
            recipient = params.get("recipient", "No Recipient")
            message = params.get("message", "No Message")

            result = {
                "status": "sent",
                "task_id": task_id,
                "details": f"WhatsApp message sent to {recipient}"
            }

            self._log_action(f"send_whatsapp", "completed", f"Task {task_id}: {message[:50]}...")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error sending WhatsApp: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def draft_whatsapp(self, params):
        """Create a WhatsApp draft - available to Cloud Agent"""
        try:
            task_id = params.get("task_id", "unknown")
            recipient = params.get("recipient", "No Recipient")
            message = params.get("message", "No Message")

            result = {
                "status": "drafted",
                "task_id": task_id,
                "details": f"WhatsApp draft created for {recipient}"
            }

            self._log_action(f"draft_whatsapp", "completed", f"Task {task_id}: {message[:50]}...")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error drafting WhatsApp: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def send_sms(self, params):
        """Send an SMS message"""
        try:
            task_id = params.get("task_id", "unknown")
            recipient = params.get("recipient", "No Recipient")
            message = params.get("message", "No Message")

            result = {
                "status": "sent",
                "task_id": task_id,
                "details": f"SMS sent to {recipient}"
            }

            self._log_action(f"send_sms", "completed", f"Task {task_id}: {message[:50]}...")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error sending SMS: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def update_task_status(self, params):
        """Update task status"""
        try:
            task_id = params.get("task_id", "unknown")
            status = params.get("status", "unknown")
            details = params.get("details", {})

            result = {
                "status": "updated",
                "task_id": task_id,
                "new_status": status
            }

            self._log_action(f"update_task_status", "completed", f"Task {task_id}: {status}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error updating task status: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def draft_accounting_entry(self, params):
        """Draft an accounting entry - available to Cloud Agent"""
        try:
            task_id = params.get("task_id", "unknown")
            transaction_type = params.get("transaction_type", "unknown")
            amount = params.get("amount", "0")
            description = params.get("description", "No Description")
            account = params.get("account", "unknown")
            customer_id = params.get("customer_id", None)
            partner_id = params.get("partner_id", None)
            journal_id = params.get("journal_id", None)
            lines = params.get("lines", [])

            result = {
                "status": "drafted",
                "task_id": task_id,
                "transaction_type": transaction_type,
                "details": f"Accounting entry drafted: {transaction_type} for {amount}"
            }

            self._log_action(f"draft_accounting_entry", "completed", f"Task {task_id}: {transaction_type}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error drafting accounting entry: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def execute_accounting_entry(self, params):
        """Execute an accounting entry - requires credentials (Local Agent only)"""
        try:
            task_id = params.get("task_id", "unknown")
            transaction_type = params.get("transaction_type", "unknown")

            result = {
                "status": "executed",
                "task_id": task_id,
                "transaction_type": transaction_type,
                "details": f"Accounting entry executed: {transaction_type}"
            }

            self._log_action(f"execute_accounting_entry", "completed", f"Task {task_id}: {transaction_type}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error executing accounting entry: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_pending_tasks(self, params):
        """Get pending tasks"""
        try:
            # This is a simplified implementation - in a real system this would query a database
            result = {
                "status": "success",
                "tasks": [],
                "count": 0
            }

            self._log_action(f"get_pending_tasks", "completed", f"Retrieved {result['count']} tasks")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error getting pending tasks: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_task_plan(self, params):
        """Get task plan based on filters"""
        try:
            task_type = params.get("task_type", "unknown")
            status = params.get("status", "unknown")

            # This is a simplified implementation
            result = {
                "status": "success",
                "task_type": task_type,
                "status": status,
                "entries": []
            }

            self._log_action(f"get_task_plan", "completed", f"Task type: {task_type}, Status: {status}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error getting task plan: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}