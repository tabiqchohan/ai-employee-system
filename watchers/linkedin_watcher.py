"""
LinkedIn Watcher for Platinum Tier
Monitors LinkedIn notifications and activities for real-time monitoring
"""
import os
import time
import json
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium_watcher import SeleniumWatcher


class LinkedInWatcher(SeleniumWatcher):
    """
    LinkedIn notification and activity watcher using Selenium
    """
    def __init__(self, config_file="linkedin_config.json"):
        super().__init__("LinkedIn Watcher", config_file)

        # LinkedIn specific configuration
        self.login_url = "https://www.linkedin.com/login"
        self.home_url = "https://www.linkedin.com/feed/"
        self.notifications_url = "https://www.linkedin.com/notifications/"

        # Track processed notifications to avoid duplicates
        self.processed_notifications = set()
        self.last_notification_check = {}

    def login(self):
        """Login to LinkedIn with credentials from environment or config"""
        try:
            # Get credentials from environment variables
            username = self.config.get("username") or self.config.get("linkedin_username") or os.getenv("LINKEDIN_USERNAME")
            password = self.config.get("password") or self.config.get("linkedin_password") or os.getenv("LINKEDIN_PASSWORD")

            if not username or not password:
                self.logger.error("LinkedIn credentials not found in config or environment variables")
                self.logger.error("Please set LINKEDIN_USERNAME and LINKEDIN_PASSWORD environment variables")
                return False

            # Navigate to login page
            self.driver.get(self.login_url)

            # Find and fill login fields
            email_field = self.wait_for_element((By.ID, "username"))
            password_field = self.wait_for_element((By.ID, "password"))

            if email_field and password_field:
                email_field.send_keys(username)
                password_field.send_keys(password)

                # Find and click login button
                login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                login_button.click()

                # Wait for login to complete by checking for feed elements
                time.sleep(3)

                # Check if login was successful by looking for feed elements
                try:
                    # Wait for the feed to load
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CLASS_NAME, "feed-shared-update-v2"))
                    )
                    self.logger.info("Successfully logged into LinkedIn")
                    return True
                except TimeoutException:
                    # Check if there's an error message
                    try:
                        error_element = self.driver.find_element(By.CLASS_NAME, "error")
                        self.logger.error(f"Login failed: {error_element.text}")
                        return False
                    except NoSuchElementException:
                        # Check for security check or captcha
                        if "security" in self.driver.current_url.lower() or "challenge" in self.driver.current_url.lower():
                            self.logger.error("LinkedIn security check required - manual intervention needed")
                            return False
                        else:
                            self.logger.info("Assuming login successful based on page state")
                            return True
            else:
                self.logger.error("Could not find login fields")
                return False

        except Exception as e:
            self.logger.error(f"Error during LinkedIn login: {e}")
            return False

    def get_notifications(self):
        """Get recent LinkedIn notifications"""
        try:
            # Navigate to notifications page
            self.driver.get(self.notifications_url)
            time.sleep(2)  # Wait for page to load

            # Look for notification elements
            notification_elements = self.driver.find_elements(By.CSS_SELECTOR, ".notifications-card")

            if not notification_elements:
                # If notifications-card is not found, try other selectors
                notification_elements = self.driver.find_elements(By.CSS_SELECTOR, ".notification-card") or \
                                      self.driver.find_elements(By.CSS_SELECTOR, "li.notifications-list-item") or \
                                      self.driver.find_elements(By.CSS_SELECTOR, "div.feed-shared-control-menu")

            notifications = []

            for element in notification_elements:
                try:
                    notification_data = {}

                    # Try to get notification message
                    try:
                        message_elem = element.find_element(By.CSS_SELECTOR, "p, .notification-text, div[tabindex='0']")
                        notification_data['message'] = message_elem.text.strip()
                    except NoSuchElementException:
                        continue  # Skip if no message found

                    # Try to get profile information
                    try:
                        profile_elem = element.find_element(By.CSS_SELECTOR, ".actor-name, .notification-actor")
                        notification_data['profile'] = profile_elem.text.strip()
                    except NoSuchElementException:
                        notification_data['profile'] = "Unknown"

                    # Try to get timestamp
                    try:
                        time_elem = element.find_element(By.CSS_SELECTOR, "time, .notification-time")
                        notification_data['timestamp'] = time_elem.get_attribute("datetime") or time_elem.text
                    except NoSuchElementException:
                        notification_data['timestamp'] = datetime.now().isoformat()

                    # Check if this notification was already processed
                    notification_id = f"{notification_data.get('message', '')[:50]}_{notification_data.get('timestamp', '')}"

                    if notification_id not in self.processed_notifications:
                        self.processed_notifications.add(notification_id)
                        notifications.append(notification_data)
                        self.logger.info(f"Found new notification: {notification_data['message'][:100]}...")

                except Exception as e:
                    self.logger.warning(f"Error parsing notification element: {e}")
                    continue

            self.logger.info(f"Found {len(notifications)} new notifications")
            return notifications

        except Exception as e:
            self.logger.error(f"Error getting LinkedIn notifications: {e}")
            return []

    def monitor_linkedin(self):
        """Main monitoring logic for LinkedIn"""
        try:
            # Login if not already logged in
            if "feed" not in self.driver.current_url and "notifications" not in self.driver.current_url:
                if not self.login():
                    return False

            # Get new notifications
            notifications = self.get_notifications()

            # Process each notification that requires action
            for notification in notifications:
                message = notification.get('message', '').lower()

                # Determine if action is required based on notification content
                action_required = False
                if any(keyword in message for keyword in ['message', 'connection', 'endorsement', 'comment', 'mention', 'invitation']):
                    action_required = True
                    notification['action_required'] = f"Review and respond to: {message[:50]}..."

                # Create task for notification if action is required
                if action_required:
                    self.create_task_file(
                        task_type="linkedin_notification",
                        content=notification,
                        domain="linkedin"
                    )

            return True

        except Exception as e:
            self.logger.error(f"Error in LinkedIn monitoring: {e}")
            return False

    def _monitor_loop(self):
        """Main monitoring loop"""
        if not self.initialize_driver():
            self.logger.error("Failed to initialize WebDriver")
            return

        # Wait a bit for potential login requirements
        time.sleep(2)

        while self.is_running:
            try:
                self.monitor_linkedin()
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")

            # Wait before next check
            polling_interval = self.config.get("polling_interval", 30)
            time.sleep(polling_interval)

        # Cleanup when stopping
        self.deinitialize_driver()


# Example usage and testing
if __name__ == "__main__":
    import os

    # Create a sample config file if it doesn't exist
    config_path = "linkedin_config.json"
    if not os.path.exists(config_path):
        sample_config = {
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
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(sample_config, f, indent=2)

        print(f"Sample config created at {config_path}")
        print("Please update the credentials before running the watcher")

    # Example of how to use the watcher
    watcher = LinkedInWatcher()

    # Set your credentials as environment variables or in the config file
    # os.environ["LINKEDIN_USERNAME"] = "your_email@example.com"
    # os.environ["LINKEDIN_PASSWORD"] = "your_password"

    # Start monitoring
    # watcher.start_monitoring()
    #
    # # Keep running for a while to test
    # try:
    #     time.sleep(60)  # Run for 1 minute
    # except KeyboardInterrupt:
    #     print("Stopping...")
    # finally:
    #     watcher.stop_monitoring()