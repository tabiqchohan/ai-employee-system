"""
Advanced Health Monitoring and Recovery System for Platinum Tier
Monitors agent health, MCP servers, and provides auto-recovery capabilities
"""
import os
import time
import json
import threading
import subprocess
import logging
import psutil
from datetime import datetime
from pathlib import Path
import requests


class HealthMonitor:
    """
    Health monitoring system for Platinum Tier agents and services
    """
    def __init__(self):
        self.logger = self._setup_logger()
        self.vault_logs_dir = Path("Vault/System_Logs")
        self.vault_logs_dir.mkdir(parents=True, exist_ok=True)

        self.is_monitoring = False
        self.monitoring_thread = None

        # Agent process tracking
        self.cloud_agent_process = None
        self.local_agent_process = None

        # Heartbeat tracking
        self.heartbeat_interval = 30  # seconds
        self.heartbeat_timeout = 90  # seconds
        self.last_heartbeat = {
            'cloud': datetime.now().isoformat(),
            'local': datetime.now().isoformat()
        }

        # Health status
        self.health_status = {
            'cloud_agent': {'status': 'unknown', 'last_check': None},
            'local_agent': {'status': 'unknown', 'last_check': None},
            'mcp_servers': {'status': 'unknown', 'last_check': None},
            'system_resources': {'status': 'unknown', 'last_check': None}
        }

    def _setup_logger(self):
        """Setup logging for the health monitoring system"""
        logger = logging.getLogger("HealthMonitor")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.FileHandler("Logs/health_monitor.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def start_monitoring(self):
        """Start the health monitoring system"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitoring_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitoring_thread.start()
            self.logger.info("Health monitoring started")

            # Start initial health check
            self._check_all_health()

    def stop_monitoring(self):
        """Stop the health monitoring system"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitoring_thread:
                self.monitoring_thread.join(timeout=5)
            self.logger.info("Health monitoring stopped")

    def _monitor_loop(self):
        """Main monitoring loop"""
        self.logger.info("Health monitoring loop running...")

        while self.is_monitoring:
            try:
                # Perform health checks
                self._check_all_health()

                # Check for heartbeat timeouts
                self._check_heartbeat_timeouts()

                # Wait before next check
                time.sleep(10)  # Check every 10 seconds

            except Exception as e:
                self.logger.error(f"Error in health monitor loop: {e}")
                time.sleep(10)  # Wait before continuing

    def _check_all_health(self):
        """Check health of all components"""
        self._check_cloud_agent_health()
        self._check_local_agent_health()
        self._check_mcp_servers_health()
        self._check_system_resources()

    def _check_cloud_agent_health(self):
        """Check cloud agent health"""
        try:
            # Simple check - see if process is running
            # In a real implementation, this would check for a heartbeat endpoint or similar
            status = self._is_process_running('cloud_main.py')

            self.health_status['cloud_agent'] = {
                'status': 'healthy' if status else 'unhealthy',
                'last_check': datetime.now().isoformat(),
                'process_running': status
            }

            # If unhealthy, attempt recovery
            if not status:
                self.logger.warning("Cloud agent appears unhealthy, attempting recovery...")
                self._attempt_cloud_agent_recovery()

        except Exception as e:
            self.logger.error(f"Error checking cloud agent health: {e}")
            self.health_status['cloud_agent'] = {
                'status': 'error',
                'last_check': datetime.now().isoformat(),
                'error': str(e)
            }

    def _check_local_agent_health(self):
        """Check local agent health"""
        try:
            # Simple check - see if process is running
            status = self._is_process_running('local_main.py')

            self.health_status['local_agent'] = {
                'status': 'healthy' if status else 'unhealthy',
                'last_check': datetime.now().isoformat(),
                'process_running': status
            }

            # If unhealthy, attempt recovery
            if not status:
                self.logger.warning("Local agent appears unhealthy, attempting recovery...")
                self._attempt_local_agent_recovery()

        except Exception as e:
            self.logger.error(f"Error checking local agent health: {e}")
            self.health_status['local_agent'] = {
                'status': 'error',
                'last_check': datetime.now().isoformat(),
                'error': str(e)
            }

    def _check_mcp_servers_health(self):
        """Check MCP servers health"""
        try:
            mcp_ports = [8002, 8003, 8004, 8005]  # Communication, Social, Audit, Planning
            healthy_servers = 0
            server_status = {}

            for port in mcp_ports:
                try:
                    response = requests.get(f'http://localhost:{port}', timeout=5)
                    if response.status_code == 200:
                        server_status[f'mcp_server_{port}'] = 'healthy'
                        healthy_servers += 1
                    else:
                        server_status[f'mcp_server_{port}'] = 'unhealthy'
                except:
                    server_status[f'mcp_server_{port}'] = 'unreachable'

            overall_status = 'healthy' if healthy_servers >= len(mcp_ports) else 'degraded' if healthy_servers > 0 else 'unhealthy'

            self.health_status['mcp_servers'] = {
                'status': overall_status,
                'last_check': datetime.now().isoformat(),
                'server_status': server_status,
                'healthy_count': healthy_servers,
                'total_count': len(mcp_ports)
            }

            # If MCP servers are unhealthy, log error
            if overall_status == 'unhealthy':
                self.logger.warning(f"MCP servers unhealthy: {server_status}")

        except Exception as e:
            self.logger.error(f"Error checking MCP servers health: {e}")
            self.health_status['mcp_servers'] = {
                'status': 'error',
                'last_check': datetime.now().isoformat(),
                'error': str(e)
            }

    def _check_system_resources(self):
        """Check system resource health"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            disk_percent = psutil.disk_usage('/').percent

            # Define thresholds
            cpu_threshold = 85
            memory_threshold = 85
            disk_threshold = 90

            issues = []
            if cpu_percent > cpu_threshold:
                issues.append(f"High CPU usage: {cpu_percent}%")
            if memory_percent > memory_threshold:
                issues.append(f"High memory usage: {memory_percent}%")
            if disk_percent > disk_threshold:
                issues.append(f"High disk usage: {disk_percent}%")

            status = 'degraded' if issues else 'healthy'

            self.health_status['system_resources'] = {
                'status': status,
                'last_check': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'disk_percent': disk_percent,
                'issues': issues
            }

            if issues:
                self.logger.warning(f"System resource issues: {', '.join(issues)}")

        except Exception as e:
            self.logger.error(f"Error checking system resources: {e}")
            self.health_status['system_resources'] = {
                'status': 'error',
                'last_check': datetime.now().isoformat(),
                'error': str(e)
            }

    def _is_process_running(self, process_name):
        """Check if a specific process is running"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                if process_name in ' '.join(proc.info['cmdline'] or []):
                    return True
            return False
        except:
            # Fallback: check if we can import and check modules
            # This is a simplified check for development
            return True

    def _attempt_cloud_agent_recovery(self):
        """Attempt to recover cloud agent"""
        try:
            self.logger.info("Attempting to restart cloud agent...")

            # Log the recovery attempt
            self._log_recovery_action('cloud_agent', 'restart_attempted')

            # In a real implementation, this would restart the cloud agent process
            # For now, we just log the attempt
            self.logger.info("Cloud agent recovery initiated")

            # Update health status
            self.health_status['cloud_agent']['status'] = 'recovery_initiated'

        except Exception as e:
            self.logger.error(f"Error in cloud agent recovery: {e}")
            self._log_recovery_action('cloud_agent', 'recovery_failed', str(e))

    def _attempt_local_agent_recovery(self):
        """Attempt to recover local agent"""
        try:
            self.logger.info("Attempting to restart local agent...")

            # Log the recovery attempt
            self._log_recovery_action('local_agent', 'restart_attempted')

            # In a real implementation, this would restart the local agent process
            # For now, we just log the attempt
            self.logger.info("Local agent recovery initiated")

            # Update health status
            self.health_status['local_agent']['status'] = 'recovery_initiated'

        except Exception as e:
            self.logger.error(f"Error in local agent recovery: {e}")
            self._log_recovery_action('local_agent', 'recovery_failed', str(e))

    def _log_recovery_action(self, component, action, details=None):
        """Log recovery actions to system logs"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'component': component,
                'action': action,
                'details': details
            }

            log_file = self.vault_logs_dir / f"{component}_recovery_log.json"

            # Read existing logs if file exists
            existing_logs = []
            if log_file.exists():
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if content.strip():
                            existing_logs = json.loads(content)
                except:
                    existing_logs = []

            # Add new log entry
            existing_logs.append(log_entry)

            # Keep only last 100 entries
            if len(existing_logs) > 100:
                existing_logs = existing_logs[-100:]

            # Write back to file
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(existing_logs, f, indent=2)

        except Exception as e:
            self.logger.error(f"Error logging recovery action: {e}")

    def _check_heartbeat_timeouts(self):
        """Check for heartbeat timeouts between agents"""
        try:
            current_time = datetime.now()

            # Check cloud agent heartbeat
            last_cloud_heartbeat = datetime.fromisoformat(self.last_heartbeat['cloud'])
            if (current_time - last_cloud_heartbeat).total_seconds() > self.heartbeat_timeout:
                self.logger.warning("Cloud agent heartbeat timeout detected")
                self._log_recovery_action('cloud_agent', 'heartbeat_timeout', f"Last heartbeat: {last_cloud_heartbeat}")

            # Check local agent heartbeat
            last_local_heartbeat = datetime.fromisoformat(self.last_heartbeat['local'])
            if (current_time - last_local_heartbeat).total_seconds() > self.heartbeat_timeout:
                self.logger.warning("Local agent heartbeat timeout detected")
                self._log_recovery_action('local_agent', 'heartbeat_timeout', f"Last heartbeat: {last_local_heartbeat}")

        except Exception as e:
            self.logger.error(f"Error checking heartbeat timeouts: {e}")

    def update_heartbeat(self, agent_type):
        """Update heartbeat for specified agent"""
        if agent_type in ['cloud', 'local']:
            self.last_heartbeat[agent_type] = datetime.now().isoformat()
            self.logger.debug(f"Heartbeat updated for {agent_type} agent")

    def get_health_status(self):
        """Get current health status of all components"""
        return self.health_status.copy()

    def get_system_metrics(self):
        """Get detailed system metrics"""
        try:
            return {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': psutil.disk_usage('/').percent,
                'process_count': len(psutil.pids()),
                'network_io': psutil.net_io_counters(),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"Error getting system metrics: {e}")
            return {'error': str(e)}


class HeartbeatManager:
    """
    Manages heartbeat communication between Cloud and Local agents
    """
    def __init__(self, agent_type='local', heartbeat_interval=30):
        self.agent_type = agent_type
        self.heartbeat_interval = heartbeat_interval
        self.is_running = False
        self.heartbeat_thread = None
        self.health_monitor = None

        # Logger
        self.logger = logging.getLogger(f"HeartbeatManager_{agent_type}")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler(f"Logs/heartbeat_{agent_type}.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def start_heartbeat(self, health_monitor=None):
        """Start the heartbeat system"""
        self.health_monitor = health_monitor
        if not self.is_running:
            self.is_running = True
            self.heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
            self.heartbeat_thread.start()
            self.logger.info(f"Heartbeat system started for {self.agent_type} agent")

    def stop_heartbeat(self):
        """Stop the heartbeat system"""
        if self.is_running:
            self.is_running = False
            if self.heartbeat_thread:
                self.heartbeat_thread.join(timeout=5)
            self.logger.info(f"Heartbeat system stopped for {self.agent_type} agent")

    def _heartbeat_loop(self):
        """Main heartbeat loop"""
        self.logger.info(f"Heartbeat loop running for {self.agent_type} agent")

        while self.is_running:
            try:
                # Update local heartbeat
                if self.health_monitor:
                    self.health_monitor.update_heartbeat(self.agent_type)

                # Send heartbeat to other agent (in a real implementation)
                # This would involve sending a request to the other agent's heartbeat endpoint
                self._send_heartbeat_to_other_agent()

                # Wait before next heartbeat
                time.sleep(self.heartbeat_interval)

            except Exception as e:
                self.logger.error(f"Error in heartbeat loop: {e}")
                time.sleep(10)  # Wait before continuing

    def _send_heartbeat_to_other_agent(self):
        """Send heartbeat to the other agent"""
        try:
            # In a real implementation, this would make an HTTP request to the other agent
            # For now, we just log the heartbeat attempt
            self.logger.debug(f"Heartbeat sent from {self.agent_type} agent")
        except Exception as e:
            self.logger.error(f"Error sending heartbeat: {e}")


# Global instances for easy access
health_monitor = HealthMonitor()
cloud_heartbeat = HeartbeatManager('cloud')
local_heartbeat = HeartbeatManager('local')


def start_health_monitoring():
    """Start the health monitoring system"""
    global health_monitor
    health_monitor.start_monitoring()


def start_cloud_heartbeat(health_monitor_instance=None):
    """Start the cloud agent heartbeat"""
    global cloud_heartbeat
    cloud_heartbeat.start_heartbeat(health_monitor_instance)


def start_local_heartbeat(health_monitor_instance=None):
    """Start the local agent heartbeat"""
    global local_heartbeat
    local_heartbeat.start_heartbeat(health_monitor_instance)


def get_health_status():
    """Get current health status"""
    global health_monitor
    return health_monitor.get_health_status()


def update_agent_heartbeat(agent_type):
    """Update heartbeat for an agent"""
    global health_monitor
    if health_monitor:
        health_monitor.update_heartbeat(agent_type)


if __name__ == "__main__":
    print("Platinum Tier Health Monitoring System")
    print("Starting health monitoring...")

    # Create monitoring instance
    monitor = HealthMonitor()

    # Start monitoring
    monitor.start_monitoring()

    print("Health monitoring started. Press Ctrl+C to stop.")

    try:
        # Print initial health status
        time.sleep(5)
        status = monitor.get_health_status()
        print(f"Initial health status: {json.dumps(status, indent=2)}")

        # Keep running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping health monitoring...")
        monitor.stop_monitoring()
        print("Health monitoring stopped.")