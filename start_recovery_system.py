#!/usr/bin/env python3
"""
Start the Platinum Tier Recovery System
This script initializes the recovery system and starts monitoring
"""
import sys
import time
import signal
import os
from recovery_system import recovery_manager, task_queue_monitor
from process_manager import process_manager
import mcp_client

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully"""
    print("\nShutting down Platinum Tier Recovery System...")
    recovery_manager.stop_all_watchers()
    print("Recovery System stopped.")
    sys.exit(0)

def main():
    """Main function to start the recovery system"""
    print("Starting Platinum Tier Recovery System...")

    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Initialize task queue monitor with metrics logger
    from recovery_system import HealthMetricsLogger
    logger = HealthMetricsLogger()
    task_queue_monitor.set_metrics_logger(logger)

    # Start the recovery system
    recovery_manager.start_all_watchers()

    print("Platinum Tier Recovery System is now running!")
    print("Monitoring Cloud and Local agents, MCP services, and system health...")

    try:
        # Main loop - keep the system running
        while True:
            time.sleep(10)  # Sleep briefly to allow for signal handling

            # Optionally log health summary periodically
            if int(time.time()) % 300 == 0:  # Every 5 minutes
                health_summary = recovery_manager.get_system_health_summary()
                mcp_client.log_mcp_action(f"System health check: {health_summary}", "Recovery")

                # Log task queue metrics
                queue_metrics = task_queue_monitor.get_queue_metrics()
                mcp_client.log_mcp_action(f"Task queue metrics: {queue_metrics}", "Recovery")

    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == "__main__":
    main()