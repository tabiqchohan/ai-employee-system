"""
MCP Server Manager for Platinum Tier
Manages multiple MCP servers and their lifecycle
"""
import threading
import time
import logging
from pathlib import Path
from .communication_mcp import CommunicationMCPServer
from .social_mcp import SocialMCPServer
from .audit_mcp import AuditMCPServer
from .planning_mcp import PlanningMCPServer


class MCPServerManager:
    """Manages all MCP servers for Platinum Tier"""

    def __init__(self):
        self.servers = {}
        self.is_running = False
        self.thread = None

        # Setup logging
        self.logger = logging.getLogger("MCP.ServerManager")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler("Logs/mcp_server_manager.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        # Create necessary directories
        Path("Logs").mkdir(exist_ok=True)

        self._initialize_servers()

    def _initialize_servers(self):
        """Initialize all MCP servers"""
        try:
            # Communication MCP Server (port 8002)
            self.servers['communication'] = CommunicationMCPServer(port=8002)

            # Social MCP Server (port 8003)
            self.servers['social'] = SocialMCPServer(port=8003)

            # Audit MCP Server (port 8004)
            self.servers['audit'] = AuditMCPServer(port=8004)

            # Planning MCP Server (port 8005)
            self.servers['planning'] = PlanningMCPServer(port=8005)

            self.logger.info("All MCP servers initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing MCP servers: {e}")
            raise

    def start_all_servers(self):
        """Start all MCP servers"""
        if not self.is_running:
            self.is_running = True

            for server_name, server in self.servers.items():
                try:
                    server.start()
                    self.logger.info(f"Started {server_name} MCP server")
                except Exception as e:
                    self.logger.error(f"Error starting {server_name} MCP server: {e}")

            self.logger.info("All MCP servers started successfully")

    def stop_all_servers(self):
        """Stop all MCP servers"""
        if self.is_running:
            self.is_running = False

            for server_name, server in self.servers.items():
                try:
                    server.stop()
                    self.logger.info(f"Stopped {server_name} MCP server")
                except Exception as e:
                    self.logger.error(f"Error stopping {server_name} MCP server: {e}")

            self.logger.info("All MCP servers stopped")

    def get_server(self, server_name):
        """Get a specific server by name"""
        return self.servers.get(server_name)

    def get_server_status(self):
        """Get status of all servers"""
        status = {}
        for server_name, server in self.servers.items():
            status[server_name] = {
                'running': server.is_running,
                'port': server.port
            }
        return status

    def run_monitoring(self):
        """Run continuous monitoring of servers"""
        self.start_all_servers()

        try:
            while self.is_running:
                # Log server status periodically
                status = self.get_server_status()
                running_count = sum(1 for s in status.values() if s['running'])
                total_count = len(status)

                self.logger.info(f"MCP Server Status: {running_count}/{total_count} servers running")

                # Wait before next status check
                time.sleep(30)  # Check every 30 seconds

        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        finally:
            self.stop_all_servers()

    def run_background(self):
        """Run servers in background thread"""
        if self.thread is None or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.run_monitoring, daemon=True)
            self.thread.start()
            self.logger.info("MCP servers started in background thread")


# Global instance for easy access
mcp_server_manager = MCPServerManager()


def start_all_mcp_servers():
    """Start all MCP servers"""
    global mcp_server_manager
    mcp_server_manager.run_background()


def stop_all_mcp_servers():
    """Stop all MCP servers"""
    global mcp_server_manager
    mcp_server_manager.stop_all_servers()


def get_mcp_server_status():
    """Get current status of all MCP servers"""
    global mcp_server_manager
    return mcp_server_manager.get_server_status()


if __name__ == "__main__":
    print("Starting Platinum Tier MCP Server Manager...")
    print("Press Ctrl+C to stop")

    manager = MCPServerManager()

    try:
        manager.run_monitoring()
    except KeyboardInterrupt:
        print("\nStopping MCP servers...")
        manager.stop_all_servers()
        print("MCP servers stopped.")