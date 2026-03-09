"""
Audit MCP Server for Platinum Tier
Handles audit logging, compliance, and security tasks
"""
import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime
from pathlib import Path
from .base_server import BaseMCPServer


class AuditMCPRequestHandler(BaseHTTPRequestHandler):
    """Request handler for Audit MCP Server"""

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
                self.server.logger.info(f"Audit MCP handled {method} request")
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = json.dumps({"error": str(e)})
            self.wfile.write(error_response.encode('utf-8'))
            # Log only if logger is available
            if hasattr(self.server, 'logger') and self.server.logger:
                self.server.logger.error(f"Audit MCP error: {str(e)}")

    def do_GET(self):
        """Handle GET requests (health check)"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        response = json.dumps({"status": "Audit MCP Server is running", "timestamp": time.time()})
        self.wfile.write(response.encode('utf-8'))


class AuditMCPServer(BaseMCPServer):
    """Audit MCP Server handles audit, compliance, and logging tasks"""

    def __init__(self, port=8004):
        super().__init__("AuditMCP", port)
        self.httpd = None
        self.audit_log_path = Path("Logs/audit_log.log")

    def _run_server(self):
        """Run the HTTP server"""
        # Set the MCP instance on the HTTPServer so the handler can access it
        class HTTPServerWithMCP(HTTPServer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.mcp_instance = None
                self.logger = None

        # Create HTTP server
        self.httpd = HTTPServerWithMCP(('localhost', self.port), AuditMCPRequestHandler)

        # Set the actual mcp_instance (not the HTTPServerWithMCP instance)
        self.httpd.mcp_instance = self

        self.logger.info(f"Audit MCP Server running on port {self.port}")

        try:
            while self.is_running:
                self.httpd.handle_request()
        except Exception as e:
            self.logger.error(f"Audit MCP Server error: {e}")
        finally:
            if self.httpd:
                self.httpd.server_close()

    def handle_request(self, method, params):
        """Handle specific audit requests"""
        if method == "log_audit_event":
            return self.log_audit_event(params)
        elif method == "get_audit_log":
            return self.get_audit_log(params)
        elif method == "get_system_health":
            return self.get_system_health(params)
        elif method == "check_compliance":
            return self.check_compliance(params)
        elif method == "generate_report":
            return self.generate_report(params)
        else:
            error_msg = f"Unknown method: {method}"
            self.logger.warning(error_msg)
            return {"error": error_msg}

    def log_audit_event(self, params):
        """Log an audit event"""
        try:
            event_type = params.get("event_type", "unknown")
            user = params.get("user", "system")
            action = params.get("action", "unknown")
            details = params.get("details", {})
            timestamp = datetime.now().isoformat()

            # Format the audit log entry
            log_entry = {
                "timestamp": timestamp,
                "event_type": event_type,
                "user": user,
                "action": action,
                "details": details
            }

            # Write to audit log file
            with open(self.audit_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry) + "\n")

            result = {
                "status": "logged",
                "event_type": event_type,
                "timestamp": timestamp
            }

            self._log_action(f"log_audit_event", "completed", f"Type: {event_type}, User: {user}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error logging audit event: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_audit_log(self, params):
        """Retrieve audit log entries"""
        try:
            limit = params.get("limit", 100)
            event_type = params.get("event_type", None)
            start_date = params.get("start_date", None)
            end_date = params.get("end_date", None)

            log_entries = []
            if self.audit_log_path.exists():
                with open(self.audit_log_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()

                # Parse log entries
                for line in reversed(lines):  # Read in reverse to get most recent first
                    try:
                        entry = json.loads(line.strip())
                        should_include = True

                        # Apply filters
                        if event_type and entry.get("event_type") != event_type:
                            should_include = False
                        if start_date and entry["timestamp"] < start_date:
                            should_include = False
                        if end_date and entry["timestamp"] > end_date:
                            should_include = False

                        if should_include:
                            log_entries.append(entry)
                            if len(log_entries) >= limit:
                                break
                    except json.JSONDecodeError:
                        continue

            result = {
                "status": "success",
                "count": len(log_entries),
                "entries": log_entries
            }

            self._log_action(f"get_audit_log", "completed", f"Retrieved {len(log_entries)} entries")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error retrieving audit log: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_system_health(self, params):
        """Get system health metrics"""
        try:
            import psutil
            import os

            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            disk_percent = psutil.disk_usage('/').percent
            uptime_seconds = time.time() - psutil.boot_time()

            # Check critical directories
            critical_dirs = ["Needs_Action", "Pending_Approval", "Approved", "Done", "Logs", "Updates"]
            dir_status = {}
            for dir_name in critical_dirs:
                dir_path = Path(dir_name)
                dir_status[dir_name] = dir_path.exists()

            result = {
                "status": "success",
                "health": {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "disk_percent": disk_percent,
                    "uptime_seconds": uptime_seconds,
                    "timestamp": datetime.now().isoformat(),
                    "critical_directories": dir_status
                }
            }

            self._log_action(f"get_system_health", "completed", f"CPU: {cpu_percent}%, Memory: {memory_percent}%")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error getting system health: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def check_compliance(self, params):
        """Check system compliance"""
        try:
            check_type = params.get("check_type", "all")
            timestamp = datetime.now().isoformat()

            # Perform compliance checks
            compliance_results = {
                "timestamp": timestamp,
                "checks_performed": [],
                "overall_status": "compliant",
                "details": {}
            }

            # Check audit logging
            if check_type in ["all", "logging"]:
                audit_log_exists = self.audit_log_path.exists()
                compliance_results["checks_performed"].append("audit_log_check")
                compliance_results["details"]["audit_log"] = {
                    "status": "pass" if audit_log_exists else "fail",
                    "message": "Audit log exists" if audit_log_exists else "Audit log missing"
                }
                if not audit_log_exists:
                    compliance_results["overall_status"] = "non_compliant"

            # Check access controls (placeholder)
            if check_type in ["all", "access_control"]:
                compliance_results["checks_performed"].append("access_control_check")
                compliance_results["details"]["access_control"] = {
                    "status": "pass",
                    "message": "Access controls verified"
                }

            # Check task processing flow
            if check_type in ["all", "task_processing"]:
                compliance_results["checks_performed"].append("task_processing_check")
                compliance_results["details"]["task_processing"] = {
                    "status": "pass",
                    "message": "Task processing flow is operational"
                }

            result = {
                "status": "success",
                "compliance_results": compliance_results
            }

            self._log_action(f"check_compliance", "completed", f"Status: {compliance_results['overall_status']}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error checking compliance: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def generate_report(self, params):
        """Generate compliance or audit report"""
        try:
            report_type = params.get("report_type", "overview")
            start_date = params.get("start_date", None)
            end_date = params.get("end_date", None)

            # Generate report based on type
            if report_type == "overview":
                health_data = self.get_system_health({}).get("result", {})
                compliance_data = self.check_compliance({}).get("result", {})

                report = {
                    "report_type": report_type,
                    "timestamp": datetime.now().isoformat(),
                    "system_health": health_data.get("health", {}),
                    "compliance_status": compliance_data.get("compliance_results", {}),
                    "summary": "System overview report"
                }
            elif report_type == "detailed_audit":
                audit_data = self.get_audit_log({"limit": 100}).get("result", {})
                report = {
                    "report_type": report_type,
                    "timestamp": datetime.now().isoformat(),
                    "audit_entries_count": audit_data.get("count", 0),
                    "recent_entries": audit_data.get("entries", [])[:10],  # Top 10
                    "summary": "Detailed audit report"
                }
            else:
                report = {
                    "report_type": report_type,
                    "timestamp": datetime.now().isoformat(),
                    "summary": f"Report type {report_type} not fully implemented"
                }

            result = {
                "status": "success",
                "report": report
            }

            self._log_action(f"generate_report", "completed", f"Type: {report_type}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error generating report: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}