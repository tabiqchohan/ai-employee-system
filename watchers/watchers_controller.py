"""
Watchers Controller for Platinum Tier
Manages LinkedIn and WhatsApp Web watchers
"""
import os
import time
import threading
from datetime import datetime
from pathlib import Path
import logging
from linkedin_watcher import LinkedInWatcher
from whatsapp_watcher import WhatsAppWatcher


class WatchersController:
    """
    Controller to manage multiple watchers
    """
    def __init__(self):
        self.linkedin_watcher = None
        self.whatsapp_watcher = None
        self.watchers = {}
        self.is_running = False
        self.thread = None

        # Setup logging
        self.logger = logging.getLogger("WatchersController")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler("Logs/watchers_controller.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        # Create necessary directories
        Path("Logs").mkdir(exist_ok=True)

    def initialize_watchers(self):
        """Initialize all watchers"""
        try:
            # Initialize LinkedIn watcher
            self.linkedin_watcher = LinkedInWatcher()
            self.watchers['linkedin'] = self.linkedin_watcher
            self.logger.info("LinkedIn watcher initialized")

            # Initialize WhatsApp watcher
            self.whatsapp_watcher = WhatsAppWatcher()
            self.watchers['whatsapp'] = self.whatsapp_watcher
            self.logger.info("WhatsApp watcher initialized")

            return True
        except Exception as e:
            self.logger.error(f"Error initializing watchers: {e}")
            return False

    def start_watchers(self):
        """Start all watchers"""
        if not self.is_running:
            if not self.initialize_watchers():
                self.logger.error("Failed to initialize watchers")
                return False

            self.is_running = True

            # Start LinkedIn watcher
            if self.linkedin_watcher:
                self.linkedin_watcher.start_monitoring()
                self.logger.info("Started LinkedIn watcher")

            # Start WhatsApp watcher
            if self.whatsapp_watcher:
                self.whatsapp_watcher.start_monitoring()
                self.logger.info("Started WhatsApp watcher")

            self.logger.info("All watchers started")
            return True

    def stop_watchers(self):
        """Stop all watchers"""
        if self.is_running:
            self.is_running = False

            # Stop LinkedIn watcher
            if self.linkedin_watcher:
                self.linkedin_watcher.stop_monitoring()
                self.logger.info("Stopped LinkedIn watcher")

            # Stop WhatsApp watcher
            if self.whatsapp_watcher:
                self.whatsapp_watcher.stop_monitoring()
                self.logger.info("Stopped WhatsApp watcher")

            self.logger.info("All watchers stopped")

    def get_watcher_status(self):
        """Get status of all watchers"""
        status = {}
        for name, watcher in self.watchers.items():
            status[name] = {
                'running': getattr(watcher, 'is_running', False),
                'name': getattr(watcher, 'name', 'Unknown')
            }
        return status

    def run_monitoring(self):
        """Run monitoring loop"""
        self.start_watchers()

        try:
            while self.is_running:
                # Check status periodically
                status = self.get_watcher_status()
                self.logger.info(f"Watcher status: {status}")

                # Wait before next status check
                time.sleep(60)  # Check every minute

        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        finally:
            self.stop_watchers()

    def run_background(self):
        """Run watchers in background thread"""
        if self.thread is None or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.run_monitoring, daemon=True)
            self.thread.start()
            self.logger.info("Watchers started in background thread")


# Global instance for easy access
watchers_controller = WatchersController()


def start_watchers():
    """Start the watchers controller"""
    global watchers_controller
    watchers_controller.run_background()


def stop_watchers():
    """Stop the watchers controller"""
    global watchers_controller
    watchers_controller.stop_watchers()


def get_watcher_status():
    """Get current status of all watchers"""
    global watchers_controller
    return watchers_controller.get_watcher_status()


if __name__ == "__main__":
    print("Starting Platinum Tier Watchers Controller...")
    print("Press Ctrl+C to stop")

    # Create sample config files if they don't exist
    configs = [
        ("linkedin_config.json", {
            "username": "your_linkedin_email",
            "password": "your_linkedin_password",
            "chrome_options": [
                "--headless",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1920,1080"
            ],
            "timeout": 10,
            "polling_interval": 30
        }),
        ("whatsapp_config.json", {
            "chrome_options": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1920,1080"
                # Note: Don't use --headless for WhatsApp Web as it requires QR code scanning
            ],
            "timeout": 10,
            "polling_interval": 30
        })
    ]

    for config_name, default_config in configs:
        config_path = Path(config_name)
        if not config_path.exists():
            with open(config_path, 'w', encoding='utf-8') as f:
                import json
                json.dump(default_config, f, indent=2)
            print(f"Sample config created: {config_path}")

    # Start the watchers controller
    controller = WatchersController()

    try:
        controller.run_monitoring()
    except KeyboardInterrupt:
        print("\nStopping watchers...")
        controller.stop_watchers()
        print("Watchers stopped.")