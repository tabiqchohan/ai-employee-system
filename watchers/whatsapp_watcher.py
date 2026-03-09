"""
WhatsApp Web Watcher for Platinum Tier
Monitors WhatsApp Web for new messages and activities for real-time monitoring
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


class WhatsAppWatcher(SeleniumWatcher):
    """
    WhatsApp Web message and activity watcher using Selenium
    """
    def __init__(self, config_file="whatsapp_config.json"):
        super().__init__("WhatsApp Watcher", config_file)

        # WhatsApp Web specific configuration
        self.whatsapp_url = "https://web.whatsapp.com/"

        # Track processed messages to avoid duplicates
        self.processed_messages = set()
        self.last_message_check = {}

    def wait_for_whatsapp_load(self):
        """Wait for WhatsApp Web to load completely"""
        try:
            # Wait for the main chat area to load
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.XPATH, "//div[@data-testid='chat-list']"))
            )
            self.logger.info("WhatsApp Web loaded successfully")
            return True
        except TimeoutException:
            self.logger.error("Timeout waiting for WhatsApp Web to load")
            # Check if QR code is still present (not logged in)
            try:
                qr_element = self.driver.find_element(By.XPATH, "//canvas[@data-ref]")
                self.logger.warning("QR code found - please scan with your phone to login")
                return False
            except NoSuchElementException:
                self.logger.error("WhatsApp Web failed to load - may need manual login")
                return False

    def get_new_messages(self):
        """Get new messages from WhatsApp Web"""
        try:
            # Wait for chat list to be available
            chat_list = self.wait_for_element((By.XPATH, "//div[@data-testid='chat-list']"), timeout=5)

            if not chat_list:
                self.logger.warning("Chat list not found")
                return []

            # Get all chat items
            chat_items = self.driver.find_elements(By.XPATH, "//div[@data-testid='conversation']")

            messages = []

            for chat_item in chat_items:
                try:
                    # Get chat information
                    chat_data = {}

                    # Try to get the chat name/sender
                    try:
                        name_elem = chat_item.find_element(By.XPATH, ".//span[@dir='auto']")
                        chat_data['sender'] = name_elem.text.strip()
                    except NoSuchElementException:
                        continue  # Skip if no name found

                    # Try to get the last message preview
                    try:
                        message_elem = chat_item.find_element(By.XPATH, ".//span[@data-testid='default-message-text']")
                        chat_data['message'] = message_elem.text.strip()
                    except NoSuchElementException:
                        # Try alternative selector for message preview
                        try:
                            message_elem = chat_item.find_element(By.XPATH, ".//span[@data-testid='message-text']")
                            chat_data['message'] = message_elem.text.strip()
                        except NoSuchElementException:
                            chat_data['message'] = "No preview available"

                    # Check for unread indicators
                    try:
                        unread_elem = chat_item.find_element(By.XPATH, ".//span[@data-testid='unread-count']")
                        chat_data['unread_count'] = int(unread_elem.text.strip())
                    except (NoSuchElementException, ValueError):
                        chat_data['unread_count'] = 0

                    # Check for new message indicator
                    try:
                        new_msg_elem = chat_item.find_element(By.XPATH, ".//div[@data-testid='new-message']")
                        chat_data['has_new_message'] = True
                    except NoSuchElementException:
                        chat_data['has_new_message'] = False

                    # Create unique identifier for this chat's current state
                    chat_id = f"{chat_data['sender']}_{chat_data['message'][:30]}"

                    if chat_id not in self.processed_messages and chat_data['unread_count'] > 0:
                        self.processed_messages.add(chat_id)
                        chat_data['timestamp'] = datetime.now().isoformat()

                        # Determine if action is required
                        if chat_data['unread_count'] > 0:
                            chat_data['action_required'] = f"Reply to {chat_data['sender']} - {chat_data['message'][:50]}..."

                        messages.append(chat_data)
                        self.logger.info(f"Found new message from {chat_data['sender']}: {chat_data['message'][:50]}...")

                except Exception as e:
                    self.logger.warning(f"Error parsing chat item: {e}")
                    continue

            self.logger.info(f"Found {len(messages)} chats with new messages")
            return messages

        except Exception as e:
            self.logger.error(f"Error getting WhatsApp messages: {e}")
            return []

    def monitor_whatsapp(self):
        """Main monitoring logic for WhatsApp Web"""
        try:
            # Navigate to WhatsApp Web
            self.driver.get(self.whatsapp_url)

            # Wait for WhatsApp to load
            if not self.wait_for_whatsapp_load():
                self.logger.warning("WhatsApp Web not loaded, waiting for user to scan QR code")
                # Wait with timeout for WhatsApp to load after QR scan
                timeout = time.time() + 60*5  # 5 minutes timeout
                while time.time() < timeout and self.is_running:
                    if self.wait_for_whatsapp_load():
                        break
                    time.sleep(5)

                if "Not logged in" in self.driver.page_source or "scan" in self.driver.page_source.lower():
                    self.logger.error("Failed to log into WhatsApp Web - QR code not scanned or login failed")
                    return False

            # Get new messages
            new_messages = self.get_new_messages()

            # Process each message that requires action
            for message in new_messages:
                # Create task for message if action is required
                if message.get('action_required'):
                    self.create_task_file(
                        task_type="whatsapp_message",
                        content=message,
                        domain="whatsapp"
                    )

            return True

        except Exception as e:
            self.logger.error(f"Error in WhatsApp monitoring: {e}")
            return False

    def _monitor_loop(self):
        """Main monitoring loop"""
        if not self.initialize_driver():
            self.logger.error("Failed to initialize WebDriver")
            return

        # Wait for potential QR code scanning
        time.sleep(5)

        while self.is_running:
            try:
                self.monitor_whatsapp()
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
    config_path = "whatsapp_config.json"
    if not os.path.exists(config_path):
        sample_config = {
            "chrome_options": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1920,1080"
                # Note: Don't use --headless for WhatsApp Web as it requires QR code scanning
            ],
            "timeout": 10,
            "polling_interval": 30
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(sample_config, f, indent=2)

        print(f"Sample config created at {config_path}")
        print("Note: For WhatsApp Web, you'll need to scan the QR code manually when running")

    # Example of how to use the watcher
    watcher = WhatsAppWatcher()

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