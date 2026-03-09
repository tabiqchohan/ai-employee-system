#!/usr/bin/env python3
"""
Cloud Agent Startup Script for AI Employee System
This script ensures the cloud agent runs continuously with proper error handling
"""

import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

def log_startup():
    """Log the startup event"""
    log_dir = Path("Logs")
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "system_startup.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] Cloud Agent started\n"

    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)

def main():
    """Main function that imports and runs cloud_main"""
    try:
        # Log startup
        log_startup()

        # Import and run the main cloud module
        import cloud_main
        cloud_main.main()

    except KeyboardInterrupt:
        print("\nCloud Agent stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error in Cloud Agent: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")

        # Log the error
        log_dir = Path("Logs")
        log_dir.mkdir(exist_ok=True)

        log_file = log_dir / "system_errors.md"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        error_entry = f"[{timestamp}] Cloud Agent Error: {str(e)}\n{traceback.format_exc()}\n\n"

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(error_entry)

        # Exit with error code to trigger restart if running as service
        sys.exit(1)

if __name__ == "__main__":
    main()