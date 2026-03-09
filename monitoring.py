#!/usr/bin/env python3
"""
Advanced Health Monitoring Script for AI Employee Cloud Agent
"""
import os
import sys
import time
import psutil
import requests
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
import json

def log_message(message):
    """Log message with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")

def check_process_running(process_name):
    """Check if a process is running by name"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if process_name.lower() in ' '.join(proc.info['cmdline']).lower():
                return proc.info['pid']
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None

def check_log_activity():
    """Check if log files are being updated regularly"""
    log_dir = Path("Logs")
    if not log_dir.exists():
        log_message("ERROR: Logs directory does not exist")
        return False

    log_file = log_dir / "system_log.md"
    if not log_file.exists():
        log_message("ERROR: system_log.md does not exist")
        return False

    try:
        # Check if log file has been modified in the last 10 minutes
        log_time = datetime.fromtimestamp(log_file.stat().st_mtime)
        time_diff = datetime.now() - log_time

        if time_diff > timedelta(minutes=10):
            log_message(f"WARNING: Log file not updated in {time_diff.total_seconds() / 60:.1f} minutes")
            return False
        else:
            log_message("OK: Log file updated recently")
            return True
    except Exception as e:
        log_message(f"ERROR: Could not check log file: {str(e)}")
        return False

def check_directory_activity():
    """Check if key directories have recent activity"""
    directories = ["Needs_Action", "Updates", "Pending_Approval"]
    for dirname in directories:
        dir_path = Path(dirname)
        if dir_path.exists():
            # Check if directory has any files or subdirectories
            if any(dir_path.iterdir()):
                log_message(f"OK: {dirname} has recent activity")
            else:
                log_message(f"INFO: {dirname} is empty")
        else:
            log_message(f"WARNING: {dirname} directory does not exist")

def check_system_resources():
    """Check system resource usage"""
    cpu_percent = psutil.cpu_percent(interval=1)
    memory_percent = psutil.virtual_memory().percent
    disk_percent = psutil.disk_usage('/').percent

    log_message(f"System Status - CPU: {cpu_percent}%, Memory: {memory_percent}%, Disk: {disk_percent}%")

    # Check if resources are within acceptable limits
    if cpu_percent > 90 or memory_percent > 90 or disk_percent > 95:
        log_message("WARNING: High system resource usage")
        return False
    return True

def restart_service():
    """Restart the AI Employee Cloud service"""
    try:
        log_message("Restarting AI Employee Cloud service...")
        # Using systemctl to restart the service
        result = subprocess.run(['sudo', 'systemctl', 'restart', 'ai-employee-cloud'],
                                capture_output=True, text=True)
        if result.returncode == 0:
            log_message("Service restarted successfully")
            return True
        else:
            log_message(f"Failed to restart service: {result.stderr}")
            return False
    except Exception as e:
        log_message(f"Error restarting service: {str(e)}")
        return False

def check_task_flow_security():
    """Check that security separation is maintained"""
    log_message("Checking task flow security...")

    # Check that there are no task execution logs from cloud agent
    # that indicate actual sending of emails, payments, or WhatsApp messages
    log_file = Path("Logs/system_log.md")
    if log_file.exists():
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read().lower()

        # Look for any suspicious activity from the cloud agent
        cloud_executions = []
        if "sent successfully for task" in content:
            cloud_executions.append("task execution")
        if "payment processed successfully" in content:
            cloud_executions.append("payment processing")
        if "whatsapp message sent successfully" in content:
            cloud_executions.append("whatsapp messages")
        if "email sent successfully" in content:
            cloud_executions.append("email sending")

        if cloud_executions:
            log_message(f"WARNING: Cloud agent may have executed restricted actions: {', '.join(cloud_executions)}")
            return False
        else:
            log_message("OK: Cloud agent appears to only create drafts as expected")
            return True
    else:
        log_message("INFO: No system log file to check")
        return True


def check_mcp_servers():
    """Check status of MCP servers if they exist"""
    # Placeholder for MCP server monitoring
    # In a real implementation, this would check actual MCP server status
    mcp_ports = [8080, 8000, 5000]  # Common ports for web services
    mcp_ok = True

    for port in mcp_ports:
        try:
            # Try to connect to potential MCP server
            response = requests.get(f"http://localhost:{port}/health", timeout=5)
            if response.status_code == 200:
                log_message(f"MCP server on port {port} is responsive")
            else:
                log_message(f"MCP server on port {port} returned status {response.status_code}")
        except requests.exceptions.RequestException:
            # MCP server might not be running on this port
            continue

    return mcp_ok

def main():
    """Main monitoring function"""
    log_message("Starting AI Employee Cloud Agent Health Monitoring")

    # Check if cloud agent process is running
    cloud_agent_pid = check_process_running("cloud_main.py")
    if cloud_agent_pid:
        log_message(f"OK: Cloud agent is running with PID {cloud_agent_pid}")
    else:
        log_message("CRITICAL: Cloud agent is NOT running")
        # Attempt to restart the service
        if restart_service():
            log_message("Service restart initiated")
        else:
            log_message("Failed to restart service")
            return 1

    # Check log activity
    log_ok = check_log_activity()

    # Check directory activity
    check_directory_activity()

    # Check system resources
    resources_ok = check_system_resources()

    # Check task flow security
    security_ok = check_task_flow_security()

    # Check MCP servers
    mcp_ok = check_mcp_servers()

    # Overall status
    if log_ok and resources_ok and security_ok:
        log_message("OVERALL STATUS: OK")
        return 0
    else:
        log_message("OVERALL STATUS: ISSUES DETECTED")

        # If log is not active but process is running, restart service
        if not log_ok and cloud_agent_pid:
            log_message("Log not active but process running - restarting service")
            restart_service()

        return 1

if __name__ == "__main__":
    exit(main())