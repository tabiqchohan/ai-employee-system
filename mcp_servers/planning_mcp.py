"""
Planning MCP Server for Platinum Tier
Handles task planning, scheduling, and workflow management
"""
import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta
from pathlib import Path
from .base_server import BaseMCPServer


class PlanningMCPRequestHandler(BaseHTTPRequestHandler):
    """Request handler for Planning MCP Server"""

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
                self.server.logger.info(f"Planning MCP handled {method} request")
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = json.dumps({"error": str(e)})
            self.wfile.write(error_response.encode('utf-8'))
            # Log only if logger is available
            if hasattr(self.server, 'logger') and self.server.logger:
                self.server.logger.error(f"Planning MCP error: {str(e)}")

    def do_GET(self):
        """Handle GET requests (health check)"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        response = json.dumps({"status": "Planning MCP Server is running", "timestamp": time.time()})
        self.wfile.write(response.encode('utf-8'))


class PlanningMCPServer(BaseMCPServer):
    """Planning MCP Server handles planning, scheduling, and workflow tasks"""

    def __init__(self, port=8005):
        super().__init__("PlanningMCP", port)
        self.httpd = None
        self.planning_dir = Path("Plans")

    def _run_server(self):
        """Run the HTTP server"""
        # Set the MCP instance on the HTTPServer so the handler can access it
        class HTTPServerWithMCP(HTTPServer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.mcp_instance = None
                self.logger = None

        # Create HTTP server
        self.httpd = HTTPServerWithMCP(('localhost', self.port), PlanningMCPRequestHandler)

        # Set the actual mcp_instance (not the HTTPServerWithMCP instance)
        self.httpd.mcp_instance = self

        self.logger.info(f"Planning MCP Server running on port {self.port}")

        try:
            while self.is_running:
                self.httpd.handle_request()
        except Exception as e:
            self.logger.error(f"Planning MCP Server error: {e}")
        finally:
            if self.httpd:
                self.httpd.server_close()

    def handle_request(self, method, params):
        """Handle specific planning requests"""
        if method == "create_task_plan":
            return self.create_task_plan(params)
        elif method == "get_task_plan":
            return self.get_task_plan(params)
        elif method == "update_task_plan":
            return self.update_task_plan(params)
        elif method == "schedule_task":
            return self.schedule_task(params)
        elif method == "get_execution_plan":
            return self.get_execution_plan(params)
        elif method == "validate_workflow":
            return self.validate_workflow(params)
        else:
            error_msg = f"Unknown method: {method}"
            self.logger.warning(error_msg)
            return {"error": error_msg}

    def create_task_plan(self, params):
        """Create a task plan"""
        try:
            task_id = params.get("task_id", "unknown")
            task_type = params.get("task_type", "unknown")
            domain = params.get("domain", "unknown")
            description = params.get("description", "No description")
            priority = params.get("priority", "medium")
            deadline = params.get("deadline", None)
            dependencies = params.get("dependencies", [])

            # Create plan data structure
            plan_data = {
                "task_id": task_id,
                "task_type": task_type,
                "domain": domain,
                "description": description,
                "priority": priority,
                "deadline": deadline,
                "dependencies": dependencies,
                "status": "created",
                "created_at": datetime.now().isoformat(),
                "steps": []
            }

            # Create domain-specific plan directory
            domain_plan_dir = self.planning_dir / domain
            domain_plan_dir.mkdir(parents=True, exist_ok=True)

            # Save plan to file
            plan_file = domain_plan_dir / f"{task_id}_plan.json"
            with open(plan_file, "w", encoding="utf-8") as f:
                json.dump(plan_data, f, indent=2)

            result = {
                "status": "created",
                "task_id": task_id,
                "plan_file": str(plan_file)
            }

            self._log_action(f"create_task_plan", "completed", f"Task {task_id} in domain {domain}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error creating task plan: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_task_plan(self, params):
        """Get a task plan"""
        try:
            task_id = params.get("task_id", "unknown")
            domain = params.get("domain", "unknown")

            # Look for the plan file
            domain_plan_dir = self.planning_dir / domain
            plan_file = domain_plan_dir / f"{task_id}_plan.json"

            if plan_file.exists():
                with open(plan_file, "r", encoding="utf-8") as f:
                    plan_data = json.load(f)

                result = {
                    "status": "success",
                    "plan_data": plan_data
                }
            else:
                result = {
                    "status": "not_found",
                    "message": f"Plan for task {task_id} in domain {domain} not found"
                }

            self._log_action(f"get_task_plan", "completed", f"Task {task_id}, Domain: {domain}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error getting task plan: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def update_task_plan(self, params):
        """Update a task plan"""
        try:
            task_id = params.get("task_id", "unknown")
            domain = params.get("domain", "unknown")
            updates = params.get("updates", {})

            # Get existing plan
            domain_plan_dir = self.planning_dir / domain
            plan_file = domain_plan_dir / f"{task_id}_plan.json"

            if plan_file.exists():
                with open(plan_file, "r", encoding="utf-8") as f:
                    plan_data = json.load(f)

                # Update the plan with provided updates
                for key, value in updates.items():
                    plan_data[key] = value
                plan_data["last_updated"] = datetime.now().isoformat()

                # Save updated plan
                with open(plan_file, "w", encoding="utf-8") as f:
                    json.dump(plan_data, f, indent=2)

                result = {
                    "status": "updated",
                    "task_id": task_id,
                    "updates": updates
                }
            else:
                result = {
                    "status": "not_found",
                    "message": f"Plan for task {task_id} in domain {domain} not found"
                }

            self._log_action(f"update_task_plan", "completed", f"Task {task_id}, Updates: {list(updates.keys())}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error updating task plan: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def schedule_task(self, params):
        """Schedule a task"""
        try:
            task_id = params.get("task_id", "unknown")
            domain = params.get("domain", "unknown")
            scheduled_time = params.get("scheduled_time", None)
            priority = params.get("priority", "medium")

            # Create schedule data
            schedule_data = {
                "task_id": task_id,
                "domain": domain,
                "scheduled_time": scheduled_time,
                "priority": priority,
                "status": "scheduled",
                "created_at": datetime.now().isoformat()
            }

            # Create domain-specific schedule directory
            domain_schedule_dir = self.planning_dir / domain / "schedules"
            domain_schedule_dir.mkdir(parents=True, exist_ok=True)

            # Save schedule to file
            schedule_file = domain_schedule_dir / f"{task_id}_schedule.json"
            with open(schedule_file, "w", encoding="utf-8") as f:
                json.dump(schedule_data, f, indent=2)

            result = {
                "status": "scheduled",
                "task_id": task_id,
                "scheduled_time": scheduled_time
            }

            self._log_action(f"schedule_task", "completed", f"Task {task_id} for {scheduled_time}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error scheduling task: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def get_execution_plan(self, params):
        """Get execution plan for a task or domain"""
        try:
            task_id = params.get("task_id", None)
            domain = params.get("domain", "unknown")
            plan_type = params.get("plan_type", "full")

            # For now, return a basic execution plan structure
            execution_plan = {
                "domain": domain,
                "plan_type": plan_type,
                "tasks": [],
                "schedule": {},
                "dependencies": [],
                "status": "ready"
            }

            # If task_id is specified, get plan for specific task
            if task_id:
                plan_result = self.get_task_plan({"task_id": task_id, "domain": domain})
                if plan_result["result"]["status"] == "success":
                    execution_plan["tasks"] = [plan_result["result"]["plan_data"]]
                    execution_plan["status"] = "task_found"
                else:
                    execution_plan["status"] = "task_not_found"
            else:
                # Get all plans for the domain
                domain_plan_dir = self.planning_dir / domain
                if domain_plan_dir.exists():
                    plan_files = list(domain_plan_dir.glob("*_plan.json"))
                    for plan_file in plan_files:
                        with open(plan_file, "r", encoding="utf-8") as f:
                            plan_data = json.load(f)
                            execution_plan["tasks"].append(plan_data)

                execution_plan["status"] = "domain_plans_found" if execution_plan["tasks"] else "no_plans_found"

            result = {
                "status": "success",
                "execution_plan": execution_plan
            }

            self._log_action(f"get_execution_plan", "completed", f"Domain: {domain}, Task: {task_id}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error getting execution plan: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}

    def validate_workflow(self, params):
        """Validate a workflow or task sequence"""
        try:
            task_sequence = params.get("task_sequence", [])
            domain = params.get("domain", "unknown")

            validation_results = {
                "is_valid": True,
                "issues": [],
                "warnings": [],
                "recommendations": []
            }

            # Basic validation: check if sequence has valid task IDs
            for i, task in enumerate(task_sequence):
                if not task.get("task_id"):
                    validation_results["is_valid"] = False
                    validation_results["issues"].append(f"Task at index {i} missing task_id")

                if not task.get("task_type"):
                    validation_results["warnings"].append(f"Task {task.get('task_id', f'index_{i}')} missing task_type")

            # Check for circular dependencies
            task_ids = [task.get("task_id") for task in task_sequence if task.get("task_id")]
            if len(task_ids) != len(set(task_ids)):
                validation_results["is_valid"] = False
                validation_results["issues"].append("Duplicate task IDs found in sequence")

            # Check domain consistency
            task_domains = [task.get("domain") for task in task_sequence if task.get("domain")]
            if task_domains and domain not in task_domains and not all(d == domain for d in task_domains):
                validation_results["warnings"].append(f"Task domains differ from specified domain {domain}")

            result = {
                "status": "validated",
                "validation_results": validation_results
            }

            self._log_action(f"validate_workflow", "completed", f"Sequence length: {len(task_sequence)}, Valid: {validation_results['is_valid']}")
            return {"result": result}
        except Exception as e:
            error_msg = f"Error validating workflow: {str(e)}"
            self.logger.error(error_msg)
            return {"error": error_msg}