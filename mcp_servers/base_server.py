"""
Base MCP Server implementation for Platinum Tier
"""
import json
import time
import threading
import logging
from datetime import datetime
from pathlib import Path


class BaseMCPServer:
    """Base class for all MCP servers"""

    def __init__(self, server_name, port=8001):
        self.server_name = server_name
        self.port = port
        self.is_running = False
        self.thread = None

        # Setup logging
        self.logger = logging.getLogger(f"MCP.{server_name}")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler(f"Logs/{server_name.lower()}_mcp_server.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        # Create necessary directories
        Path("Logs").mkdir(exist_ok=True)

        self.logger.info(f"{server_name} MCP Server initialized on port {port}")

    def start(self):
        """Start the MCP server"""
        if not self.is_running:
            self.is_running = True
            self.thread = threading.Thread(target=self._run_server, daemon=True)
            self.thread.start()
            self.logger.info(f"{self.server_name} MCP Server started")

    def stop(self):
        """Stop the MCP server"""
        if self.is_running:
            self.is_running = False
            if self.thread:
                self.thread.join(timeout=5)
            self.logger.info(f"{self.server_name} MCP Server stopped")

    def _run_server(self):
        """Main server loop - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement _run_server method")

    def handle_request(self, method, params):
        """Handle incoming requests - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement handle_request method")

    def _log_action(self, action, status="completed", details=None):
        """Log MCP actions for audit purposes"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {self.server_name}: {action} - {status}"
        if details:
            log_entry += f" - Details: {details}"

        self.logger.info(log_entry)

        # Also write to main audit log
        audit_log = Path("Logs/mcp_audit.log")
        with open(audit_log, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")