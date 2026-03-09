"""
Platinum Tier Recovery System
Comprehensive monitoring, failure detection, and auto-recovery for Cloud & Local components
"""
import os
import sys
import time
import psutil
import subprocess
import threading
import requests
from datetime import datetime
from pathlib import Path
import json
import mcp_client
import odoo_mcp_client
from process_manager import process_manager, task_queue_monitor
from recovery_config import RECOVERY_CONFIG

class HealthMetricsLogger:
    """Logs health metrics and recovery actions"""

    def __init__(self):
        self.metrics_dir = Path("Logs/health_metrics")
        self.metrics_dir.mkdir(parents=True, exist_ok=True)

    def log_system_metrics(self, agent_type="system"):
        """Log system health metrics"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        disk_percent = psutil.disk_usage('/').percent
        uptime = time.time() - psutil.boot_time()

        metrics = {
            "timestamp": timestamp,
            "cpu_percent": cpu_percent,
            "memory_percent": memory_percent,
            "disk_percent": disk_percent,
            "uptime_seconds": uptime,
            "agent_type": agent_type
        }

        # Write to metrics log
        metrics_file = self.metrics_dir / f"{agent_type}_metrics.log"
        with open(metrics_file, "a", encoding="utf-8") as f:
            f.write(f"{json.dumps(metrics)}\n")

        return metrics

    def log_recovery_action(self, service_name, action, details=None):
        """Log recovery actions"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        recovery_log = {
            "timestamp": timestamp,
            "service_name": service_name,
            "action": action,
            "details": details or {},
            "status": "completed"
        }

        # Write to recovery log
        recovery_file = self.metrics_dir / "recovery_actions.log"
        with open(recovery_file, "a", encoding="utf-8") as f:
            f.write(f"{json.dumps(recovery_log)}\n")

        # Also log to main system log
        mcp_client.log_mcp_action(
            f"RECOVERY: {action} for {service_name} - {details or 'No details'}",
            "Recovery"
        )

    def log_failure_detected(self, service_name, error_message):
        """Log failure detection"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        failure_log = {
            "timestamp": timestamp,
            "service_name": service_name,
            "error_message": error_message,
            "status": "failure_detected"
        }

        # Write to failures log
        failures_file = self.metrics_dir / "failures.log"
        with open(failures_file, "a", encoding="utf-8") as f:
            f.write(f"{json.dumps(failure_log)}\n")


class ProcessMonitor:
    """Monitors a specific process and its health"""

    def __init__(self, process_name, check_function, restart_function, domain="system"):
        self.process_name = process_name
        self.check_function = check_function
        self.restart_function = restart_function
        self.domain = domain
        self.is_running = False
        self.last_check_time = time.time()
        self.failure_count = 0
        self.recovery_count = 0
        self.logger = HealthMetricsLogger()
        self.failure_threshold = RECOVERY_CONFIG.get("failure_count_threshold", 3)
        self.max_recovery_attempts = RECOVERY_CONFIG.get("max_recovery_attempts", 5)

    def is_process_alive(self):
        """Check if the process is alive"""
        try:
            # Use the check function to determine if process is alive
            return self.check_function()
        except Exception as e:
            mcp_client.log_mcp_action(f"Error checking {self.process_name} health: {str(e)}", "Recovery")
            return False

    def restart_process(self):
        """Attempt to restart the process"""
        try:
            # Log the restart attempt
            self.logger.log_recovery_action(
                self.process_name,
                "restart_attempt",
                {"domain": self.domain}
            )

            # Use the specific restart function
            success = self.restart_function()

            if success:
                self.recovery_count += 1
                self.logger.log_recovery_action(
                    self.process_name,
                    "restart_success",
                    {"domain": self.domain, "recovery_count": self.recovery_count}
                )
                mcp_client.log_mcp_action(f"Successfully restarted {self.process_name}", "Recovery")
                return True
            else:
                self.logger.log_recovery_action(
                    self.process_name,
                    "restart_failed",
                    {"domain": self.domain}
                )
                mcp_client.log_mcp_action(f"Failed to restart {self.process_name}", "Recovery")
                return False
        except Exception as e:
            self.logger.log_recovery_action(
                self.process_name,
                "restart_exception",
                {"error": str(e), "domain": self.domain}
            )
            mcp_client.log_mcp_action(f"Exception restarting {self.process_name}: {str(e)}", "Recovery")
            return False

    def check_and_recover(self):
        """Check process health and recover if needed"""
        is_alive = self.is_process_alive()

        if not is_alive:
            self.failure_count += 1
            self.logger.log_failure_detected(
                self.process_name,
                f"Process not responding, failure #{self.failure_count}"
            )

            # Only attempt recovery after a few consecutive failures
            # to avoid rapid restart loops
            if self.failure_count >= self.failure_threshold:
                mcp_client.log_mcp_action(f"Attempting recovery for {self.process_name} after {self.failure_count} failures", "Recovery")
                success = self.restart_process()

                if success:
                    self.failure_count = 0  # Reset failure count on success
                else:
                    # If restart failed, don't reset failure count and consider escalation
                    if self.failure_count > self.max_recovery_attempts:  # Too many failures
                        mcp_client.log_mcp_action(f"Too many recovery attempts failed for {self.process_name}, manual intervention required", "Recovery")
        else:
            if self.failure_count > 0:
                # Process recovered
                self.logger.log_recovery_action(
                    self.process_name,
                    "process_recovered",
                    {"domain": self.domain, "previous_failures": self.failure_count}
                )
                self.failure_count = 0  # Reset failure count when recovered


class MCPServiceMonitor:
    """Monitors MCP services"""

    def __init__(self, mcp_type, base_url, domain):
        self.mcp_type = mcp_type
        self.base_url = base_url
        self.domain = domain
        self.is_running = False
        self.last_check_time = time.time()
        self.failure_count = 0
        self.failure_threshold = RECOVERY_CONFIG.get("failure_count_threshold", 3)
        self.max_recovery_attempts = RECOVERY_CONFIG.get("max_recovery_attempts", 5)
        self.logger = HealthMetricsLogger()

    def is_service_healthy(self):
        """Check if MCP service is healthy"""
        try:
            # Try to ping the service health endpoint
            timeout = RECOVERY_CONFIG.get("mcp_timeout", 10)
            response = requests.get(f"{self.base_url}/health", timeout=timeout)
            return response.status_code == 200
        except:
            return False

    def restart_service(self):
        """Attempt to restart MCP service"""
        mcp_client.log_mcp_action(f"MCP service restart not implemented for {self.mcp_type} at {self.base_url}", "Recovery")
        # In a real implementation, this would use systemd or other service management
        # depending on how the MCP services are deployed
        return False

    def check_and_recover(self):
        """Check MCP service health and recover if needed"""
        is_healthy = self.is_service_healthy()

        if not is_healthy:
            self.failure_count += 1
            self.logger.log_failure_detected(
                f"MCP_{self.mcp_type}_service",
                f"Service at {self.base_url} not responding, failure #{self.failure_count}"
            )

            if self.failure_count >= self.failure_threshold and RECOVERY_CONFIG.get("auto_restart_mcp", False):
                mcp_client.log_mcp_action(f"Attempting recovery for MCP {self.mcp_type} service", "Recovery")
                success = self.restart_service()

                if success:
                    self.failure_count = 0
        else:
            if self.failure_count > 0:
                # Service recovered
                self.logger.log_recovery_action(
                    f"MCP_{self.mcp_type}_service",
                    "service_recovered",
                    {"domain": self.domain, "previous_failures": self.failure_count}
                )
                self.failure_count = 0


class PlatinumTierWatcher:
    """Base watcher class for Platinum Tier components"""

    def __init__(self, name, domain, check_interval=None):
        self.name = name
        self.domain = domain
        self.check_interval = check_interval or RECOVERY_CONFIG.get(f"{domain}_watcher_interval", 30)
        self.is_running = False
        self.logger = HealthMetricsLogger()
        self.monitors = []
        self.thread = None

    def add_monitor(self, monitor):
        """Add a monitor to this watcher"""
        self.monitors.append(monitor)

    def start(self):
        """Start the watcher"""
        if self.is_running:
            return

        self.is_running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        mcp_client.log_mcp_action(f"{self.name} watcher started", "Recovery")

    def stop(self):
        """Stop the watcher"""
        self.is_running = False
        if self.thread:
            self.thread.join()
        mcp_client.log_mcp_action(f"{self.name} watcher stopped", "Recovery")

    def _run(self):
        """Main watcher loop"""
        while self.is_running:
            try:
                # Log system metrics for this domain
                self.logger.log_system_metrics(self.domain)

                # Check all monitors
                for monitor in self.monitors:
                    monitor.check_and_recover()

                time.sleep(self.check_interval)
            except Exception as e:
                mcp_client.log_mcp_action(f"Error in {self.name} watcher: {str(e)}", "Recovery")
                time.sleep(5)  # Brief pause before continuing


class CloudWatcher(PlatinumTierWatcher):
    """Watcher specifically for Cloud domain components"""

    def __init__(self):
        super().__init__("Cloud", "cloud", check_interval=30)

        # Add Cloud-specific monitors
        self.add_monitor(ProcessMonitor(
            "Cloud_Agent",
            self._check_cloud_agent,
            self._restart_cloud_agent,
            "cloud"
        ))

        # Add Cloud MCP monitor if URL is configured
        cloud_mcp_url = os.getenv('MCP_CLOUD_URL', os.getenv('ODOO_MCP_CLOUD_URL', 'http://localhost:8080'))
        self.add_monitor(MCPServiceMonitor(
            "cloud",
            cloud_mcp_url,
            "cloud"
        ))

        # Add task queue monitor
        self.add_monitor(ProcessMonitor(
            "Cloud_Task_Queue",
            self._check_cloud_task_queue,
            self._restart_cloud_agent,  # Use same restart function
            "cloud"
        ))

    def _check_cloud_agent(self):
        """Check if Cloud Agent is running and responsive"""
        return process_manager.is_cloud_agent_running()

    def _restart_cloud_agent(self):
        """Restart the Cloud Agent"""
        return process_manager.restart_cloud_agent()

    def _check_cloud_task_queue(self):
        """Check if Cloud task queue is processing normally"""
        try:
            queue_metrics = task_queue_monitor.get_queue_metrics()
            # Check if there are too many pending tasks that aren't being processed
            pending_count = queue_metrics.get('pending_approval', 0)
            needs_action_count = queue_metrics.get('needs_action', 0)

            # If there are too many pending tasks and needs_action is empty, may indicate a problem
            if needs_action_count == 0 and pending_count > 50:  # threshold can be adjusted
                return False  # Potential issue
            return True  # Normal operation
        except:
            return True  # Don't flag as failure if metrics unavailable


class LocalWatcher(PlatinumTierWatcher):
    """Watcher specifically for Local domain components"""

    def __init__(self):
        super().__init__("Local", "local", check_interval=20)  # Check more frequently for local

        # Add Local-specific monitors
        self.add_monitor(ProcessMonitor(
            "Local_Agent",
            self._check_local_agent,
            self._restart_local_agent,
            "local"
        ))

        # Add Local MCP monitor if URL is configured
        local_mcp_url = os.getenv('MCP_LOCAL_URL', os.getenv('ODOO_MCP_LOCAL_URL', 'http://localhost:8081'))
        self.add_monitor(MCPServiceMonitor(
            "local",
            local_mcp_url,
            "local"
        ))

        # Add task queue monitor
        self.add_monitor(ProcessMonitor(
            "Local_Task_Queue",
            self._check_local_task_queue,
            self._restart_local_agent,  # Use same restart function
            "local"
        ))

    def _check_local_agent(self):
        """Check if Local Agent is running and responsive"""
        return process_manager.is_local_agent_running()

    def _restart_local_agent(self):
        """Restart the Local Agent"""
        return process_manager.restart_local_agent()

    def _check_local_task_queue(self):
        """Check if Local task queue is processing normally"""
        try:
            queue_metrics = task_queue_monitor.get_queue_metrics()
            # Check if there are too many pending approval tasks that aren't being processed
            pending_count = queue_metrics.get('pending_approval', 0)
            done_count = queue_metrics.get('done', 0)

            # If there are too many pending tasks and very few done tasks, may indicate a problem
            if pending_count > 50 and done_count < 5:  # thresholds can be adjusted
                return False  # Potential issue
            return True  # Normal operation
        except:
            return True  # Don't flag as failure if metrics unavailable


class SystemWatcher(PlatinumTierWatcher):
    """Top-level system watcher that monitors overall health"""

    def __init__(self):
        super().__init__("System", "system", check_interval=60)

        # Add general system health checks
        self.add_monitor(ProcessMonitor(
            "System_Resource",
            self._check_system_resources,
            self._restart_system_processes,  # This would be a no-op for system resources
            "system"
        ))

        # Add overall task queue monitor
        self.add_monitor(ProcessMonitor(
            "Overall_Task_Queue",
            self._check_overall_task_flow,
            self._restart_system_processes,  # This would be a no-op for system resources
            "system"
        ))

    def _check_system_resources(self):
        """Check if system resources are within acceptable limits"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        disk_percent = psutil.disk_usage('/').percent

        # Return True if resources are within acceptable limits
        return cpu_percent < 90 and memory_percent < 90 and disk_percent < 95

    def _restart_system_processes(self):
        """No-op for system resources - they don't need restart"""
        return True

    def _check_overall_task_flow(self):
        """Check if the overall task flow is healthy"""
        try:
            queue_metrics = task_queue_monitor.get_queue_metrics()

            # Calculate some basic health metrics
            needs_action = queue_metrics.get('needs_action', 0)
            pending_approval = queue_metrics.get('pending_approval', 0)
            done = queue_metrics.get('done', 0)
            updates = queue_metrics.get('updates', 0)

            # Check if there's a reasonable flow of tasks (not stuck)
            total_processed = pending_approval + done
            if needs_action == 0 and total_processed == 0 and updates == 0:
                # System might be idle, which is fine
                return True
            elif needs_action > 0 and total_processed == 0:
                # Tasks are coming in but not being processed - potential issue
                return False
            else:
                # Normal operation
                return True
        except:
            return True  # Don't flag as failure if metrics unavailable


class RecoveryManager:
    """Main recovery system manager that coordinates all watchers"""

    def __init__(self):
        self.cloud_watcher = CloudWatcher()
        self.local_watcher = LocalWatcher()
        self.system_watcher = SystemWatcher()
        self.logger = HealthMetricsLogger()

    def start_all_watchers(self):
        """Start all watchers"""
        mcp_client.log_mcp_action("Starting Platinum Tier Recovery System", "Recovery")

        self.system_watcher.start()
        self.cloud_watcher.start()
        self.local_watcher.start()

        self.logger.log_recovery_action(
            "Recovery_System",
            "all_watchers_started",
            {"watchers": ["system", "cloud", "local"]}
        )

    def stop_all_watchers(self):
        """Stop all watchers"""
        self.cloud_watcher.stop()
        self.local_watcher.stop()
        self.system_watcher.stop()

        self.logger.log_recovery_action(
            "Recovery_System",
            "all_watchers_stopped",
            {"watchers": ["system", "cloud", "local"]}
        )

        mcp_client.log_mcp_action("Platinum Tier Recovery System stopped", "Recovery")

    def get_system_health_summary(self):
        """Get a summary of system health"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        disk_percent = psutil.disk_usage('/').percent

        health_summary = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": cpu_percent,
            "memory_percent": memory_percent,
            "disk_percent": disk_percent,
            "cloud_watcher_active": self.cloud_watcher.is_running,
            "local_watcher_active": self.local_watcher.is_running,
            "system_watcher_active": self.system_watcher.is_running
        }

        return health_summary


# Global recovery manager instance
recovery_manager = RecoveryManager()


def start_recovery_system():
    """Start the recovery system"""
    recovery_manager.start_all_watchers()


def stop_recovery_system():
    """Stop the recovery system"""
    recovery_manager.stop_all_watchers()


def get_health_summary():
    """Get system health summary"""
    return recovery_manager.get_system_health_summary()


if __name__ == "__main__":
    # Example usage
    print("Starting Platinum Tier Recovery System...")
    start_recovery_system()

    try:
        # Keep the system running
        while True:
            time.sleep(10)
            # Optionally log health summary periodically
            if int(time.time()) % 300 == 0:  # Every 5 minutes
                summary = get_health_summary()
                print(f"Health Summary: {summary}")
    except KeyboardInterrupt:
        print("\nStopping Platinum Tier Recovery System...")
        stop_recovery_system()
        print("Recovery System stopped.")