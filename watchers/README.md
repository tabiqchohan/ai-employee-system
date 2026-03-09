# Platinum Tier Watchers Module

This module provides real-time monitoring capabilities for LinkedIn and WhatsApp Web using Selenium-based watchers.

## Features

- **LinkedIn Watcher**: Monitors LinkedIn notifications and activities
- **WhatsApp Web Watcher**: Monitors WhatsApp Web for new messages
- **Task Generation**: Automatically creates tasks in `Needs_Action/{domain}/` directories
- **Integration**: Seamlessly integrates with the existing Platinum Tier A2A architecture

## Setup

### 1. Install Dependencies

```bash
pip install -r watchers/requirements.txt
```

Or run the installation script:

```bash
python install_watchers_deps.py
```

### 2. Configure LinkedIn (Optional)

Create `linkedin_config.json` with your credentials:

```json
{
  "username": "your_linkedin_email@example.com",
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
```

**Note**: For production use, set credentials as environment variables:
- `LINKEDIN_USERNAME`
- `LINKEDIN_PASSWORD`

### 3. Configure WhatsApp Web

Create `whatsapp_config.json`:

```json
{
  "chrome_options": [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--window-size=1920,1080"
  ],
  "timeout": 10,
  "polling_interval": 30
}
```

**Important**: WhatsApp Web requires initial QR code scanning. For the first use:
1. Don't use `--headless` option
2. Manually scan the QR code with your phone
3. After initial authentication, you can use headless mode (cookies will be saved)

## Usage

### Automatic Integration

The watchers are automatically started when you run the Cloud Agent (`cloud_main.py`). They will monitor for new activities and create tasks in the appropriate `Needs_Action` directories.

### Manual Usage

To run watchers manually:

```python
from watchers.watchers_controller import WatchersController

controller = WatchersController()
controller.run_monitoring()
```

## Architecture

- **LinkedIn Watcher**: Monitors LinkedIn notifications and creates LinkedIn tasks
- **WhatsApp Watcher**: Monitors WhatsApp Web for new messages and creates WhatsApp tasks
- **Watchers Controller**: Manages both watchers and their lifecycle

## Task Flow

1. Watchers detect new activities (LinkedIn notifications, WhatsApp messages)
2. Task files are created in `Needs_Action/{domain}/` directories
3. Cloud agent processes these tasks and creates drafts
4. Tasks are sent via A2A communication to the local agent
5. Local agent executes the tasks with credentials
6. Completion is reported back via A2A communication

## Security

- Credential storage via environment variables
- All monitoring respects Platinum Tier security model
- Tasks are processed through the standard A2A approval workflow
- No credentials stored in code or committed files

## Troubleshooting

### WhatsApp Web Not Loading

- Ensure Chrome/Chromium is installed
- For first-time use, disable headless mode to scan QR code
- Check that your phone has internet connectivity

### LinkedIn Login Issues

- Verify credentials are correct
- LinkedIn may require additional security verification
- Use environment variables instead of config files for credentials

### Tasks Not Being Generated

- Check log files in the `Logs/` directory
- Verify that watchers are running
- Ensure proper permissions for writing to `Needs_Action/` directories