"""
Process Manager for Platinum Tier AI Employee System
Handles starting, stopping, and monitoring of Cloud and Local agents
"""
import os
import sys
import time
import psutil
import subprocess
from pathlib import Path
import threading
import signal
from datetime import datetime

class ProcessManager:
    """Manages Cloud and Local agent processes"""

    def __init__(self):
        self.cloud_process = None
        self.local_process = None
        self.cloud_process_thread = None
        self.local_process_thread = None
        self.is_running = False
        self.cloud_process_running = False
        self.local_process_running = False

    def start_cloud_agent(self):
        """Start the Cloud Agent process"""
        if self.cloud_process_running:
            print("Cloud Agent is already running")
            return True

        try:
            # Start cloud agent in a subprocess
            self.cloud_process = subprocess.Popen([
                sys.executable, "cloud_main.py"
            ], cwd=os.getcwd())

            self.cloud_process_running = True
            print(f"Cloud Agent started with PID: {self.cloud_process.pid}")
            return True
        except Exception as e:
            print(f"Failed to start Cloud Agent: {str(e)}")
            return False

    def start_local_agent(self):
        """Start the Local Agent process"""
        if self.local_process_running:
            print("Local Agent is already running")
            return True

        try:
            # Start local agent in a subprocess
            self.local_process = subprocess.Popen([
                sys.executable, "local_main.py"
            ], cwd=os.getcwd())

            self.local_process_running = True
            print(f"Local Agent started with PID: {self.local_process.pid}")
            return True
        except Exception as e:
            print(f"Failed to start Local Agent: {str(e)}")
            return False

    def stop_cloud_agent(self):
        """Stop the Cloud Agent process"""
        if not self.cloud_process_running or self.cloud_process is None:
            print("Cloud Agent is not running")
            return True

        try:
            # Terminate the process
            self.cloud_process.terminate()
            try:
                # Wait for process to terminate gracefully
                self.cloud_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate gracefully
                self.cloud_process.kill()

            self.cloud_process = None
            self.cloud_process_running = False
            print("Cloud Agent stopped")
            return True
        except Exception as e:
            print(f"Failed to stop Cloud Agent: {str(e)}")
            return False

    def stop_local_agent(self):
        """Stop the Local Agent process"""
        if not self.local_process_running or self.local_process is None:
            print("Local Agent is not running")
            return True

        try:
            # Terminate the process
            self.local_process.terminate()
            try:
                # Wait for process to terminate gracefully
                self.local_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate gracefully
                self.local_process.kill()

            self.local_process = None
            self.local_process_running = False
            print("Local Agent stopped")
            return True
        except Exception as e:
            print(f"Failed to stop Local Agent: {str(e)}")
            return False

    def is_cloud_agent_running(self):
        """Check if Cloud Agent is running"""
        if not self.cloud_process_running or self.cloud_process is None:
            return False

        # Check if the process is still alive
        return self.cloud_process.poll() is None

    def is_local_agent_running(self):
        """Check if Local Agent is running"""
        if not self.local_process_running or self.local_process is None:
            return False

        # Check if the process is still alive
        return self.local_process.poll() is None

    def restart_cloud_agent(self):
        """Restart the Cloud Agent"""
        print("Restarting Cloud Agent...")
        self.stop_cloud_agent()
        time.sleep(2)  # Brief pause before restart
        return self.start_cloud_agent()

    def restart_local_agent(self):
        """Restart the Local Agent"""
        print("Restarting Local Agent...")
        self.stop_local_agent()
        time.sleep(2)  # Brief pause before restart
        return self.start_local_agent()

    def get_process_info(self):
        """Get information about running processes"""
        info = {
            "cloud_agent": {
                "running": self.is_cloud_agent_running(),
                "pid": self.cloud_process.pid if self.cloud_process else None
            },
            "local_agent": {
                "running": self.is_local_agent_running(),
                "pid": self.local_process.pid if self.local_process else None
            },
            "timestamp": datetime.now().isoformat()
        }
        return info


class TaskQueueMonitor:
    """Monitors task queues to ensure proper flow"""

    def __init__(self):
        self.metrics_logger = None  # Will be set by recovery system

    def set_metrics_logger(self, logger):
        """Set the metrics logger"""
        self.metrics_logger = logger

    def get_queue_metrics(self):
        """Get metrics about task queues"""
        metrics = {}

        # Count files in each directory
        queue_dirs = {
            "needs_action": "Needs_Action",
            "pending_approval": "Pending_Approval",
            "done": "Done",
            "in_progress_cloud": "In_Progress/cloud",
            "in_progress_local": "In_Progress/local",
            "updates": "Updates"
        }

        for key, path in queue_dirs.items():
            try:
                path_obj = Path(path)
                if path_obj.exists():
                    count = len(list(path_obj.glob("*")))
                    if path_obj.is_dir():
                        # Count files recursively in subdirectories
                        count = sum(1 for _ in path_obj.rglob("*") if _.is_file())
                    metrics[key] = count
                else:
                    metrics[key] = 0
            except Exception:
                metrics[key] = 0

        return metrics

    def log_queue_metrics(self):
        """Log queue metrics"""
        if self.metrics_logger:
            queue_metrics = self.get_queue_metrics()
            self.metrics_logger.log_system_metrics(f"queue_metrics_{int(time.time())}")
            return queue_metrics
        return {}


# Global process manager instance
process_manager = ProcessManager()
task_queue_monitor = TaskQueueMonitor()