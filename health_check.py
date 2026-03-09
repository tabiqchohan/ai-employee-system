#!/usr/bin/env python3
"""
Health check script for AI Employee Cloud Agent
"""
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

def check_cloud_agent_health():
    """Check if cloud agent is running and logs are being updated"""
    log_file = Path("Logs/system_log.md")

    # Check if log file exists
    if not log_file.exists():
        print("FAIL: Log file does not exist")
        return False

    # Check if log file has been updated in the last 5 minutes
    try:
        log_time = datetime.fromtimestamp(log_file.stat().st_mtime)
        time_diff = datetime.now() - log_time

        if time_diff > timedelta(minutes=5):
            print(f"FAIL: Log file not updated in {time_diff.total_seconds() / 60:.1f} minutes")
            return False
    except Exception as e:
        print(f"FAIL: Error checking log file: {str(e)}")
        return False

    # Check if the cloud agent process is running
    # This is a simplified check - in a real implementation you would check actual process
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            # Look for recent "Cloud Agent started" or similar entries
            if "Cloud Agent" in content:
                print("PASS: Cloud Agent appears to be running")
                return True
            else:
                print("FAIL: No recent Cloud Agent entries in log")
                return False
    except Exception as e:
        print(f"FAIL: Error reading log file: {str(e)}")
        return False

if __name__ == "__main__":
    if check_cloud_agent_health():
        exit(0)  # Healthy
    else:
        exit(1)  # Unhealthy