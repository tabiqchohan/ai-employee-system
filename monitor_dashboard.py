#!/usr/bin/env python3
"""
Monitoring Dashboard for Platinum Tier Recovery System
Displays current status, health metrics, and recovery actions
"""
import os
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from process_manager import process_manager, task_queue_monitor
from recovery_system import recovery_manager

def get_recent_logs(log_file_path, num_lines=10):
    """Get recent lines from a log file"""
    if not Path(log_file_path).exists():
        return []

    try:
        with open(log_file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            return lines[-num_lines:] if len(lines) >= num_lines else lines
    except:
        return []

def format_timestamp(timestamp_str):
    """Format timestamp for display"""
    try:
        # Try ISO format first
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp_str

def display_dashboard():
    """Display the monitoring dashboard"""
    print("="*80)
    print("PLATINUM TIER RECOVERY SYSTEM - MONITORING DASHBOARD")
    print("="*80)

    # System Health
    print("\nSYSTEM HEALTH:")
    print("-" * 40)

    health_summary = recovery_manager.get_system_health_summary()
    print(f"  CPU Usage:        {health_summary.get('cpu_percent', 'N/A')}%")
    print(f"  Memory Usage:     {health_summary.get('memory_percent', 'N/A')}%")
    print(f"  Disk Usage:       {health_summary.get('disk_percent', 'N/A')}%")
    print(f"  System Watcher:   {'RUNNING' if health_summary.get('system_watcher_active') else 'STOPPED'}")
    print(f"  Cloud Watcher:    {'RUNNING' if health_summary.get('cloud_watcher_active') else 'STOPPED'}")
    print(f"  Local Watcher:    {'RUNNING' if health_summary.get('local_watcher_active') else 'STOPPED'}")

    # Process Status
    print("\nPROCESS STATUS:")
    print("-" * 40)

    process_info = process_manager.get_process_info()
    cloud_info = process_info['cloud_agent']
    local_info = process_info['local_agent']

    print(f"  Cloud Agent:      {'RUNNING' if cloud_info['running'] else 'STOPPED'} (PID: {cloud_info['pid'] or 'N/A'})")
    print(f"  Local Agent:      {'RUNNING' if local_info['running'] else 'STOPPED'} (PID: {local_info['pid'] or 'N/A'})")

    # Task Queue Metrics
    print("\nTASK QUEUE METRICS:")
    print("-" * 40)

    queue_metrics = task_queue_monitor.get_queue_metrics()
    for queue_name, count in queue_metrics.items():
        print(f"  {queue_name.replace('_', ' ').title()}: {count}")

    # Recent Recovery Actions
    print("\nRECENT RECOVERY ACTIONS:")
    print("-" * 40)

    recovery_log_path = Path("Logs/health_metrics/recovery_actions.log")
    recovery_logs = get_recent_logs(recovery_log_path, 5)

    if recovery_logs:
        for log_line in recovery_logs:
            try:
                log_data = json.loads(log_line.strip())
                timestamp = format_timestamp(log_data.get('timestamp', ''))
                service = log_data.get('service_name', 'Unknown')
                action = log_data.get('action', 'Unknown')
                print(f"  {timestamp} - {service}: {action}")
            except:
                print(f"  {log_line.strip()}")
    else:
        print("  No recent recovery actions")

    # Recent Failures
    print("\nRECENT FAILURES:")
    print("-" * 40)

    failures_log_path = Path("Logs/health_metrics/failures.log")
    failure_logs = get_recent_logs(failures_log_path, 5)

    if failure_logs:
        for log_line in failure_logs:
            try:
                log_data = json.loads(log_line.strip())
                timestamp = format_timestamp(log_data.get('timestamp', ''))
                service = log_data.get('service_name', 'Unknown')
                error = log_data.get('error_message', 'Unknown')
                print(f"  {timestamp} - {service}: {error}")
            except:
                print(f"  {log_line.strip()}")
    else:
        print("  No recent failures")

    # System Metrics
    print("\nRECENT SYSTEM METRICS:")
    print("-" * 40)

    metrics_log_path = Path("Logs/health_metrics/system_metrics.log")
    metrics_logs = get_recent_logs(metrics_log_path, 3)

    if metrics_logs:
        for log_line in metrics_logs:
            try:
                log_data = json.loads(log_line.strip())
                timestamp = format_timestamp(log_data.get('timestamp', ''))
                cpu = log_data.get('cpu_percent', 'N/A')
                memory = log_data.get('memory_percent', 'N/A')
                agent_type = log_data.get('agent_type', 'system')
                print(f"  {timestamp} - {agent_type}: CPU={cpu}%, Memory={memory}%")
            except:
                print(f"  {log_line.strip()}")
    else:
        print("  No recent system metrics")

    print("\n" + "="*80)
    print("Dashboard updated:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("="*80)

def main():
    """Main function for the dashboard"""
    print("Starting Platinum Tier Recovery System Dashboard...")
    print("Press Ctrl+C to exit")

    try:
        while True:
            os.system('cls' if os.name == 'nt' else 'clear')  # Clear screen
            display_dashboard()
            print("\nRefreshing in 15 seconds... (Press Ctrl+C to exit)")
            time.sleep(15)
    except KeyboardInterrupt:
        print("\nDashboard exited.")

if __name__ == "__main__":
    main()